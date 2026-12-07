import hashlib
import json
import re
import sqlite3
from urllib.parse import quote
import mwparserfromhell as mw
from descargar import ROOT,SOURCES
from fuentes_ampliacion import RAW
from modelo import norm,key,plain,template_name
from construir import make_resolver,ref_nodes as base_ref_nodes

def ref_nodes(code):
    for token,name,group,body,form in base_ref_nodes(code):
        if form=='plantilla_ref':
            t=mw.parse(token).filter_templates()[0]
            group=param(t,'group')
        yield token,name,group,body,form

def sha(text):return hashlib.sha256(str(text).encode()).hexdigest()

def param(t,name,default=''):
    for p in t.params:
        if key(p.name)==key(name):return str(p.value).strip()
    return default

def load_pages():
    inv=sqlite3.connect(ROOT/'data/trabajo/inventario.sqlite');inv.row_factory=sqlite3.Row
    pages={(r['fuente'],r['titulo']):dict(r) for r in inv.execute('SELECT * FROM paginas')};inv.close()
    for path in sorted(RAW.rglob('*.json')):
        obj=json.loads(path.read_text(encoding='utf-8'));source=path.parent.name
        if 'respuesta' not in obj:continue
        assert sha(json.dumps(obj['respuesta'],ensure_ascii=False,sort_keys=True))==obj['sha256_respuesta']
        for p in obj['respuesta'].get('query',{}).get('pages',{}).values():
            if 'missing' in p or not p.get('revisions'):continue
            if (source,p['title']) in pages:continue
            rev=p['revisions'][0];text=rev['slots']['main'].get('*','')
            pages[source,p['title']]={'fuente':source,'id':p['pageid'],'titulo':p['title'],'ns':p['ns'],
                'revision':rev['revid'],'fecha':rev['timestamp'],'recuperado':obj['recuperado_utc'],
                'lote':str(path.relative_to(ROOT)).replace('\\','/'),'sha256':sha(text),'redireccion':'','texto':text}
    return pages

class Context:
    def __init__(self,db,pages):
        self.db=db;self.pages=pages;self.documents={};self.ref_cache={};self.issues=0
        self.selected={(s,norm(t)):eid for eid,s,t in db.execute('SELECT entidad_id,fuente_id,titulo FROM entidades')}
        nss=json.loads((ROOT/'data/raw/uesp/siteinfo_namespaces.json').read_text(encoding='utf-8'))['respuesta']['query']['namespaces']
        aliases={key(a['*']):nss[str(a['id'])]['*'] for a in json.loads((ROOT/'data/raw/uesp/siteinfo_namespacealiases.json').read_text(encoding='utf-8'))['respuesta']['query']['namespacealiases']}
        self.resolve=make_resolver({(s,norm(t)):p for (s,t),p in pages.items()},self.selected,aliases)

    def document(self,p):
        did=f"{p['fuente']}:{p['id']}:r{p['revision']}"
        if did not in self.documents:
            url=SOURCES[p['fuente']]['web']+quote(p['titulo'].replace(' ','_'),safe=':()/')
            self.db.execute('INSERT INTO documentos_editoriales VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (did,self.selected.get((p['fuente'],norm(p['titulo']))),p['fuente'],p['id'],p['titulo'],p['revision'],p['fecha'],p['recuperado'],p['sha256'],p['lote'],url+'?oldid='+str(p['revision']),url+'?action=history',SOURCES[p['fuente']]['idioma']))
            self.documents[did]=p
        return did

    def issue(self,area,p,kind,detail,location='',status='pendiente'):
        did=self.document(p) if p else None
        ident=sha('|'.join(map(str,[area,did,kind,location,detail])))[:24]
        self.db.execute('INSERT OR IGNORE INTO revision_editorial VALUES (?,?,?,?,?,?,?)',(ident,area,did,kind,location,detail,status))

    def coverage(self,area,p,unit,expected,extracted,detail=''):
        self.db.execute('INSERT INTO cobertura_editorial VALUES (?,?,?,?,?,?,?)',
            (area,self.document(p),unit,expected,extracted,'completo_en_fuente' if expected==extracted else 'parcial',detail))

    def reference_rows(self,p,value):
        did=self.document(p)
        if did not in self.ref_cache:
            definitions={}
            for token,name,group,body,form in ref_nodes(mw.parse(p['texto'])):
                if body and name:definitions.setdefault((group,name),set()).add(body)
            self.ref_cache[did]=definitions
        result=[]
        for token,name,group,body,form in ref_nodes(mw.parse(value)):
            status='definida'
            if not body:
                defs=self.ref_cache[did].get((group,name),set())
                if len(defs)==1:body=next(iter(defs));status='resuelta_por_nombre'
                else:status='sin_definicion' if not defs else 'definicion_ambigua'
            rid=did+':ref:'+sha(group+'|'+name+'|'+body)[:16]
            self.db.execute('INSERT OR IGNORE INTO referencias_editoriales VALUES (?,?,?,?,?,?,?,?)',
                (rid,did,name,group,body,plain(body),status,form))
            result.append(rid)
        return sorted(set(result))

SCHEMA='''
CREATE TABLE documentos_editoriales(documento_id TEXT PRIMARY KEY,entidad_id TEXT REFERENCES entidades,fuente_id TEXT REFERENCES fuentes,pagina_id INTEGER,titulo TEXT,revision_id INTEGER,fecha_revision_utc TEXT,recuperado_utc TEXT,sha256_wikitext TEXT,lote_original TEXT,url_revision TEXT,url_historial TEXT,idioma TEXT);
CREATE TABLE revision_editorial(hallazgo_id TEXT PRIMARY KEY,area TEXT,documento_id TEXT REFERENCES documentos_editoriales,tipo TEXT,localizador TEXT,detalle TEXT,estado TEXT);
CREATE TABLE cobertura_editorial(area TEXT,documento_id TEXT REFERENCES documentos_editoriales,unidad TEXT,registros_fuente INTEGER,registros_extraidos INTEGER,estado TEXT,detalle TEXT,PRIMARY KEY(area,documento_id,unidad));
CREATE TABLE referencias_editoriales(referencia_id TEXT PRIMARY KEY,documento_id TEXT REFERENCES documentos_editoriales,nombre TEXT,grupo TEXT,texto_wikitext TEXT,texto_legible TEXT,estado TEXT,forma TEXT);
CREATE TABLE eras(era_id TEXT PRIMARY KEY,nombre_es TEXT,orden INTEGER,direccion_anios INTEGER,tipo_tiempo TEXT);
CREATE TABLE cronologia_entradas(entrada_id TEXT PRIMARY KEY,documento_id TEXT REFERENCES documentos_editoriales,era_id TEXT REFERENCES eras,orden INTEGER,seccion TEXT,fecha_original TEXT,anio_inicial INTEGER,anio_final INTEGER,precision_fecha TEXT,limite_abierto TEXT,dia_original TEXT,titulo_evento TEXT,descripcion_sha256 TEXT,descripcion_caracteres INTEGER,unidad TEXT,fuente_no_oficial INTEGER,estado_revision TEXT);
CREATE TABLE cronologia_referencias(entrada_id TEXT REFERENCES cronologia_entradas,referencia_id TEXT REFERENCES referencias_editoriales,PRIMARY KEY(entrada_id,referencia_id));
CREATE TABLE cronologia_vinculos(entrada_id TEXT REFERENCES cronologia_entradas,destino_original TEXT,entidad_destino_id TEXT REFERENCES entidades,estado TEXT,PRIMARY KEY(entrada_id,destino_original));
CREATE TABLE misiones_tecnicas(mision_tecnica_id TEXT PRIMARY KEY,documento_id TEXT REFERENCES documentos_editoriales,entidad_id TEXT REFERENCES entidades,codigo_mision TEXT,nombre TEXT,bloque INTEGER,plantilla_posicion INTEGER,origen TEXT);
CREATE TABLE etapas_mision(etapa_id TEXT PRIMARY KEY,mision_tecnica_id TEXT REFERENCES misiones_tecnicas,orden INTEGER,numero_etapa INTEGER,marca_original TEXT,variante INTEGER,grupo_variantes TEXT,estado_entrada TEXT,finaliza INTEGER,falla INTEGER,reinicia INTEGER,diario_sha256 TEXT,diario_caracteres INTEGER,localizador TEXT);
CREATE TABLE objetivos_mision(objetivo_id TEXT PRIMARY KEY,etapa_id TEXT REFERENCES etapas_mision,codigo_objetivo TEXT,grupo_alternativas INTEGER,alternativa INTEGER,texto_original TEXT,texto_legible TEXT,alias_dinamicos TEXT);
CREATE INDEX etapas_por_mision ON etapas_mision(mision_tecnica_id,numero_etapa);
CREATE INDEX objetivos_por_etapa ON objetivos_mision(etapa_id);
'''
