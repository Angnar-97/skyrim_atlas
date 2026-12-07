"""Extrae fichas y citas; nunca infiere hechos a partir de los párrafos narrativos."""
import collections
import csv
import hashlib
import json
import re
import sqlite3
from urllib.parse import quote
import mwparserfromhell as mw
from descargar import ROOT, SOURCES
from conciliar import construir_correspondencias
from modelo import (key, norm, template_name, plain, categories, classify, game_contexts,
                    infobox_type, canonical_field, MEDIA_FIELD, links, numeric)

SCHEMA = '''
PRAGMA foreign_keys=ON;
CREATE TABLE fuentes (fuente_id TEXT PRIMARY KEY, nombre TEXT, idioma TEXT, url TEXT, licencia_original TEXT, url_licencia TEXT, recuperacion_inicio_utc TEXT, recuperacion_fin_utc TEXT);
CREATE TABLE entidades (entidad_id TEXT PRIMARY KEY, fuente_id TEXT REFERENCES fuentes, pagina_id INTEGER, titulo TEXT, nombre TEXT, idioma TEXT, ambito TEXT, tipo_principal TEXT, criterio_seleccion TEXT, revision_id INTEGER, fecha_revision_utc TEXT, recuperado_utc TEXT, sha256_wikitext TEXT, url TEXT, url_revision TEXT, url_historial TEXT, lote_original TEXT, UNIQUE(fuente_id,pagina_id));
CREATE TABLE conceptos (entidad_id TEXT REFERENCES entidades, concepto TEXT, evidencia TEXT, PRIMARY KEY(entidad_id,concepto,evidencia));
CREATE TABLE contextos (entidad_id TEXT REFERENCES entidades, juego_o_expansion TEXT, evidencia TEXT, PRIMARY KEY(entidad_id,juego_o_expansion));
CREATE TABLE categorias (entidad_id TEXT REFERENCES entidades, categoria TEXT, PRIMARY KEY(entidad_id,categoria));
CREATE TABLE fichas (ficha_id TEXT PRIMARY KEY, entidad_id TEXT REFERENCES entidades, plantilla TEXT, posicion INTEGER, concepto TEXT);
CREATE TABLE atributos (atributo_id TEXT PRIMARY KEY, ficha_id TEXT REFERENCES fichas, entidad_id TEXT REFERENCES entidades, orden INTEGER, campo_original TEXT, campo_normalizado TEXT, contexto_campo TEXT, valor_wikitext TEXT, valor_texto TEXT, valor_numerico REAL, contiene_plantilla INTEGER);
CREATE TABLE referencias (referencia_id TEXT PRIMARY KEY, entidad_id TEXT REFERENCES entidades, nombre TEXT, grupo TEXT, forma TEXT, texto_wikitext TEXT, texto_legible TEXT, estado TEXT);
CREATE TABLE atributos_referencias (atributo_id TEXT REFERENCES atributos, referencia_id TEXT REFERENCES referencias, PRIMARY KEY(atributo_id,referencia_id));
CREATE TABLE menciones (mencion_id TEXT PRIMARY KEY, entidad_id TEXT REFERENCES entidades, seccion TEXT, orden INTEGER, texto_wikitext TEXT, texto_legible TEXT, solo_mencion INTEGER, plantilla_no_resuelta INTEGER);
CREATE TABLE enlaces (enlace_id TEXT PRIMARY KEY, entidad_origen_id TEXT REFERENCES entidades, contexto TEXT, registro_origen_id TEXT, campo TEXT, destino_original TEXT, destino_normalizado TEXT, fragmento TEXT, entidad_destino_id TEXT REFERENCES entidades, etiqueta TEXT, metodo TEXT, estado TEXT);
CREATE TABLE redirecciones (fuente_id TEXT REFERENCES fuentes, pagina_id INTEGER, titulo TEXT, destino_original TEXT, entidad_destino_id TEXT REFERENCES entidades, estado TEXT, PRIMARY KEY(fuente_id,pagina_id));
CREATE TABLE incidencias (incidencia_id INTEGER PRIMARY KEY, entidad_id TEXT REFERENCES entidades, tipo TEXT, detalle TEXT);
CREATE INDEX atributos_entidad ON atributos(entidad_id,campo_normalizado);
CREATE INDEX enlaces_origen ON enlaces(entidad_origen_id,contexto);
CREATE INDEX enlaces_destino ON enlaces(entidad_destino_id);
CREATE INDEX conceptos_tipo ON conceptos(concepto);
'''

def page_url(source, title): return SOURCES[source]['web'] + quote(title.replace(' ', '_'), safe=':()/')

def template_catalog(inv):
    known = set()
    for title, text in inv.execute("SELECT titulo,texto FROM paginas WHERE fuente='fandom_es' AND ns=10"):
        if '<infobox' in text or re.search(r'class\s*=\s*[\"\'][^\"\']*infobox', text, re.I):
            known.add(key(title.split(':',1)[1]))
    # También se admiten fichas históricas si tienen parámetros nombrados, nunca plantillas de navegación sin ellos.
    return known

def source_pages(inv):
    return inv.execute('SELECT * FROM paginas WHERE ns IN (0,134,146) ORDER BY fuente,id')

def make_resolver(all_pages, selected, aliases):
    def resolve(source, target, origin_title):
        target = norm(target)
        fragment = target.split('#',1)[1] if '#' in target else ''
        title = target.split('#',1)[0]
        if not title: title = origin_title
        if source == 'uesp':
            if ':' in title:
                prefix, rest = title.split(':',1)
                title = aliases.get(key(prefix),prefix) + ':' + norm(rest)
            # MediaWiki: un enlace sin prefijo apunta al espacio principal, no al de la página.
        seen = set()
        while (source,title) in all_pages and all_pages[source,title]['redireccion']:
            if title in seen: return title,fragment,None,'ciclo_redireccion'
            seen.add(title)
            red = all_pages[source,title]['redireccion']
            newfrag = red.split('#',1)[1] if '#' in red else ''
            if not fragment: fragment = newfrag
            title = red.split('#',1)[0]
            if source == 'uesp' and ':' in title:
                prefix, rest = title.split(':',1)
                title = aliases.get(key(prefix),prefix) + ':' + norm(rest)
        eid = selected.get((source,title))
        if eid: return title,fragment,eid,'resuelto_redireccion' if seen else 'resuelto'
        if (source,title) in all_pages: return title,fragment,None,'fuera_seleccion'
        if re.match(r'^[a-z]{2,3}:',title): return title,fragment,None,'interwiki'
        return title,fragment,None,'destino_no_recuperado'
    return resolve

def fallback_concepts(cats):
    concepts = set()
    for cat in cats:
        c = key(cat)
        for pattern, concept in [(r'(?:personajes|npcs)', 'personaje'),(r'(?:criaturas|creatures)', 'criatura'),
             (r'(?:lugares|places|ciudades|comarcas|provincias)', 'lugar'),(r'(?:misiones|quests)', 'mision'),
             (r'(?:libros|books)', 'libro'),(r'(?:facciones|factions)', 'faccion'),
             (r'(?:deidades|panteones)', 'deidad'),(r'(?:razas|races)', 'raza'),
             (r'(?:conflictos|sucesos|acontecimientos|batallas)', 'acontecimiento'),
             (r'(?:linea temporal|eras)', 'cronologia'),(r'(?:armas|weapons)', 'arma'),
             (r'(?:armaduras|armor)', 'armadura'),(r'(?:ingredientes|ingredients)', 'ingrediente'),
             (r'(?:hechizos|spells|magia|magic)', 'magia'),(r'(?:gritos|shouts)', 'grito'),
             (r'(?:artefactos|objetos|items)', 'objeto')]:
            # Solo categorías de pertenencia, sin clasificar personas por categorías como «NPCs giving quests».
            if re.search(r'^(?:(?:lore|skyrim|dawnguard|dragonborn|hearthfire)[:\-] ?)?' + pattern + r'(?:$|[:\-])',c):
                concepts.add((concept,'categoria:' + cat))
    return concepts

def ref_nodes(code):
    for tag in code.filter_tags():
        if key(tag.tag) == 'ref':
            attrs = {key(a.name):str(a.value).strip('"\'') if a.value is not None else '' for a in tag.attributes}
            yield str(tag), attrs.get('name',''), attrs.get('group',''), str(tag.contents or '').strip(), 'etiqueta_ref'
    for t in code.filter_templates():
        if template_name(t) == 'ref':
            name = str(t.get('name').value).strip() if t.has('name') else ''
            content = str(t.get(1).value).strip() if t.has(1) else ''
            yield str(t),name,'',content,'plantilla_ref'

def main():
    inv = sqlite3.connect(ROOT/'data/trabajo/inventario.sqlite'); inv.row_factory = sqlite3.Row
    out = ROOT/'data/candidato_kaggle'; out.mkdir(parents=True, exist_ok=True)
    target = out/'atlas_skyrim.sqlite'
    if target.exists(): target.unlink()
    db = sqlite3.connect(target); db.executescript(SCHEMA)
    known_es = template_catalog(inv)
    all_pages = {(p['fuente'],norm(p['titulo'])):dict(p) for p in inv.execute('SELECT fuente,id,titulo,ns,redireccion FROM paginas')}
    selected, decisions, parsed = {}, [], {}
    for source, conf in SOURCES.items():
        cache = ROOT/'data/raw'/source
        times = [json.loads(p.read_text(encoding='utf-8'))['recuperado_utc'] for p in cache.glob('ns*.json')]
        db.execute('INSERT INTO fuentes VALUES (?,?,?,?,?,?,?,?)', (source,'Elder Scrolls Wiki en español' if source=='fandom_es' else 'UESP Wiki',conf['idioma'],conf['web'],conf['licencia'], 'https://creativecommons.org/licenses/by-sa/' + ('3.0/' if source=='fandom_es' else '2.5/'),min(times),max(times)))
    aliases = {}
    for item in json.loads((ROOT/'data/raw/uesp/siteinfo_namespacealiases.json').read_text(encoding='utf-8'))['respuesta']['query']['namespacealiases']:
        nsmap = json.loads((ROOT/'data/raw/uesp/siteinfo_namespaces.json').read_text(encoding='utf-8'))['respuesta']['query']['namespaces']
        aliases[key(item['*'])] = nsmap[str(item['id'])]['*']
    for p in source_pages(inv):
        text = p['texto']; code = mw.parse(text); templates = code.filter_templates(); cats = categories(text)
        scope, reason = classify(p['titulo'],text,p['fuente'],templates,cats)
        decisions.append((p['fuente'],p['id'],p['titulo'],scope,reason))
        if scope not in ('juego','lore'): continue
        eid = p['fuente'] + ':' + str(p['id'])
        selected[p['fuente'],norm(p['titulo'])] = eid
        # No retener árboles de todas las páginas en memoria.
        concepts = set()
        for t in templates:
            name = template_name(t)
            concept = infobox_type(name,p['fuente'])
            if p['fuente']=='fandom_es' and name in known_es and not concept: concept='sin_clasificar'
            if concept and any(p.showkey and str(p.value).strip() for p in t.params): concepts.add((concept,'ficha:' + str(t.name).strip()))
        concepts |= fallback_concepts(cats)
        specific = sorted({c for c,e in concepts if c != 'sin_clasificar'})
        primary = specific[0] if len(specific)==1 else 'multiple' if specific else 'sin_clasificar'
        url = page_url(p['fuente'],p['titulo'])
        db.execute('INSERT INTO entidades VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
            (eid,p['fuente'],p['id'],p['titulo'],p['titulo'].split(':',1)[1] if p['fuente']=='uesp' else p['titulo'],
             SOURCES[p['fuente']]['idioma'],scope,primary,reason,p['revision'],p['fecha'],p['recuperado'],p['sha256'],url,url+'?oldid='+str(p['revision']),url+'?action=history',p['lote']))
        db.executemany('INSERT INTO conceptos VALUES (?,?,?)',[(eid,c,e) for c,e in sorted(concepts)])
        db.executemany('INSERT INTO categorias VALUES (?,?)',[(eid,c) for c in cats])
        contexts = game_contexts(p['titulo'],text,p['fuente'],templates,cats)
        db.executemany('INSERT INTO contextos VALUES (?,?,?)',[(eid,g,e) for g,e in sorted(contexts.items())])
        if not specific: db.execute('INSERT INTO incidencias(entidad_id,tipo,detalle) VALUES (?,?,?)',(eid,'sin_clasificacion','Entrada seleccionada sin concepto específico; puede ser índice, mecánica o ficha no reconocida.'))
    db.commit()
    resolve = make_resolver(all_pages, selected, aliases)
    seq = 0
    def add_links(eid, source, title, context, record, field, value, forced_method=None):
        nonlocal seq
        items = list(links(value))
        if source == 'uesp':
            for t in mw.parse(value).filter_templates():
                tn = template_name(t)
                if tn in {'quest link','place link','effect link','faction'} and t.has(1):
                    raw = str(t.get(1).value).strip()
                    ns = title.split(':',1)[0]
                    for nsfield in ('namespace','ns_base'):
                        if t.has(nsfield): ns = str(t.get(nsfield).value).strip()
                    target = raw if ':' in raw else ns + ':' + raw
                    items.append((target,raw,'plantilla:' + tn))
        for original,label,method in items:
            dest, frag, dest_id, status = resolve(source,original,title)
            seq += 1
            db.execute('INSERT INTO enlaces VALUES (?,?,?,?,?,?,?,?,?,?,?,?)', (f'L{seq:08}',eid,context,record,field,original,dest,frag,dest_id,label,forced_method or method,status))
    for idx,p in enumerate(source_pages(inv)):
        eid = selected.get((p['fuente'],norm(p['titulo'])))
        if not eid: continue
        text = p['texto']; code = mw.parse(text); source = p['fuente']; title = p['titulo']
        reference_map = {}; named = collections.defaultdict(list)
        all_refs = list(ref_nodes(code))
        for token,name,group,content,form in all_refs:
            if content and name: named[group,name].append(content)
        for token,name,group,content,form in all_refs:
            status = 'definida'
            if not content:
                definitions = list(dict.fromkeys(named.get((group,name),[])))
                if len(definitions)==1: content,status=definitions[0],'resuelta_por_nombre'
                else: status='nombre_ambiguo' if len(definitions)>1 else 'sin_definicion'
            signature = (name,group,content)
            if signature not in reference_map:
                rid=eid+':r'+str(len(reference_map)+1); reference_map[signature]=rid
                db.execute('INSERT INTO referencias VALUES (?,?,?,?,?,?,?,?)',(rid,eid,name,group,form,content,plain(content),status))
                add_links(eid,source,title,'referencia',rid,'cita',content)
            reference_map[token] = reference_map[signature]
        for position,t in enumerate(code.filter_templates(),1):
            tn = template_name(t); concept=infobox_type(tn,source)
            if source=='fandom_es' and tn in known_es and not concept: concept='sin_clasificar'
            if not concept or not any(p.showkey and str(p.value).strip() for p in t.params): continue
            fid=eid+':f'+str(position)
            db.execute('INSERT INTO fichas VALUES (?,?,?,?,?)',(fid,eid,str(t.name).strip(),position,concept))
            for order,param in enumerate(t.params,1):
                value = str(param.value).strip(); field=str(param.name).strip()
                if not value or MEDIA_FIELD.match(field): continue
                # No distribuir textos de libros o diálogos alojados dentro de una ficha.
                if key(field) in {'texto','text','contenido','content','dialogue','dialogo','quote','cita'}:
                    db.execute('INSERT INTO incidencias(entidad_id,tipo,detalle) VALUES (?,?,?)',(eid,'campo_textual_excluido',field)); continue
                context = ''
                normal_field = field
                if '/' in field and key(field.split('/')[0]) in {'skyrim','dragonborn','dawnguard','hearthfire','oblivion','morrowind','online','arena','daggerfall','bloodmoon','tribunal'}:
                    context,normal_field=field.split('/',1)
                canonical=canonical_field(normal_field)
                aid=fid+':a'+str(order)
                number = numeric(value) if canonical in {'peso','valor','dano','armadura','nivel','salud','magia','aguante','coste','cargas'} else None
                db.execute('INSERT INTO atributos VALUES (?,?,?,?,?,?,?,?,?,?,?)',(aid,fid,eid,order,field,canonical,context,value,plain(value),number,int(bool(mw.parse(value).filter_templates()))))
                for token,*rest in ref_nodes(mw.parse(value)):
                    if token in reference_map: db.execute('INSERT OR IGNORE INTO atributos_referencias VALUES (?,?)',(aid,reference_map[token]))
                add_links(eid,source,title,'atributo',aid,canonical,value)
                # Los efectos en UESP se guardan como texto en la ficha, cuyo contrato enlaza al espacio Skyrim.
                if source=='uesp' and canonical in {'efecto_1','efecto_2','efecto_3','efecto_4'} and not list(links(value)) and '{{' not in value:
                    add_links(eid,source,title,'atributo',aid,canonical,'[[Skyrim:'+value+']]','campo_Ingredient_Summary')
        section=''; count=0
        for line in text.splitlines():
            heading=re.match(r'^\s*(={2,6})\s*(.*?)\s*\1\s*$',line)
            if heading: section=plain(heading[2]); continue
            if key(section) not in {'apariciones','aparicion','por juego','fuentes','referencias','misiones relacionadas','related quests','see also'}: continue
            if not re.match(r'^\s*[*#]',line) or len(line)>4000: continue
            count+=1; mid=eid+':m'+str(count)
            unexpanded=int(bool(mw.parse(line).filter_templates()))
            db.execute('INSERT INTO menciones VALUES (?,?,?,?,?,?,?,?)',(mid,eid,section,count,line,plain(line),int(bool(re.search(r's[oó]lo mencionad|mentioned only|mention only',line,re.I))),unexpanded))
            add_links(eid,source,title,'mencion',mid,section,line)
        if idx%1000==0: db.commit(); print(f'Extracción: página {idx:,}; {seq:,} enlaces',flush=True)
    for (source,title),p in sorted(all_pages.items()):
        if not p['redireccion'] or p['ns'] not in (0,134,146): continue
        dest,fragment,dest_id,status=resolve(source,title,title)
        db.execute('INSERT INTO redirecciones VALUES (?,?,?,?,?,?)',(source,p['id'],title,p['redireccion'],dest_id,status))
    construir_correspondencias(db)
    db.commit()
    with (ROOT/'data/trabajo/seleccion.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f);w.writerow(['fuente_id','pagina_id','titulo','seleccion','criterio']);w.writerows(decisions)
    concepts = {'personajes':'personaje','criaturas':'criatura','lugares':'lugar','misiones':'mision','libros':'libro','ingredientes':'ingrediente','armas':'arma','armaduras':'armadura','objetos':'objeto','facciones':'faccion','deidades':'deidad','razas':'raza','magia':'magia','gritos':'grito','acontecimientos':'acontecimiento','cronologia':'cronologia','habilidades':'habilidad'}
    for view,concept in concepts.items():
        db.execute(f"CREATE VIEW {view} AS SELECT e.* FROM entidades e WHERE EXISTS (SELECT 1 FROM conceptos c WHERE c.entidad_id=e.entidad_id AND c.concepto='{concept}')")
    db.execute('CREATE VIEW lore AS SELECT * FROM entidades WHERE ambito="lore"')
    db.execute('CREATE VIEW juego AS SELECT * FROM entidades WHERE ambito="juego"')
    db.execute('CREATE VIEW relaciones AS SELECT * FROM enlaces WHERE contexto="atributo" AND entidad_destino_id IS NOT NULL')
    db.commit(); db.close(); inv.close()
    print('Construido',target,flush=True)

if __name__=='__main__': main()
