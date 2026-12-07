"""Recetas documentadas, conservando alternativas, lotes y coordenadas de tabla.

No equipara una fila de requisitos generales con una receta cuantificada.
"""
import collections
import json
import re
import mwparserfromhell as mw
from editorial_comun import sha
from modelo import key,norm
from tablas_wiki import tables,table_rows,texto,targets,form_ids

SCHEMA='''
CREATE TABLE recetas(receta_id TEXT PRIMARY KEY,documento_id TEXT REFERENCES documentos_editoriales,sistema TEXT,tabla INTEGER,fila INTEGER,seccion TEXT,resultado TEXT,destino_resultado TEXT,entidad_resultado_id TEXT REFERENCES entidades,form_id TEXT,cantidad_resultado REAL,regla_cantidad TEXT,prioridad INTEGER,estado TEXT,materiales_originales TEXT,notas TEXT);
CREATE TABLE receta_resultados(resultado_id TEXT PRIMARY KEY,receta_id TEXT REFERENCES recetas,alternativa INTEGER,nombre TEXT,destino_original TEXT,entidad_destino_id TEXT REFERENCES entidades,texto_original TEXT,cantidad REAL,regla_cantidad TEXT);
CREATE TABLE receta_componentes(componente_id TEXT PRIMARY KEY,receta_id TEXT REFERENCES recetas,grupo_requerido INTEGER,alternativa INTEGER,funcion TEXT,nombre TEXT,destino_original TEXT,entidad_destino_id TEXT REFERENCES entidades,cantidad REAL,regla_cantidad TEXT,texto_original TEXT,estado_resolucion TEXT);
CREATE TABLE receta_condiciones(condicion_id TEXT PRIMARY KEY,receta_id TEXT REFERENCES recetas,tipo TEXT,valor TEXT,localizador TEXT);
CREATE TABLE tablas_fabricacion(documento_id TEXT REFERENCES documentos_editoriales,tabla INTEGER,sistema TEXT,filas_candidatas INTEGER,recetas INTEGER,filas_excluidas INTEGER,estado TEXT,PRIMARY KEY(documento_id,tabla));
CREATE TABLE filas_fabricacion(documento_id TEXT REFERENCES documentos_editoriales,tabla INTEGER,fila INTEGER,receta_id TEXT REFERENCES recetas,tratamiento TEXT,motivo TEXT,PRIMARY KEY(documento_id,tabla,fila));
CREATE TABLE tablas_candidatas_recetas(documento_id TEXT REFERENCES documentos_editoriales,tabla INTEGER,cabeceras TEXT,tratamiento TEXT,PRIMARY KEY(documento_id,tabla));
CREATE INDEX componentes_por_receta ON receta_componentes(receta_id,grupo_requerido,alternativa);
CREATE INDEX recetas_por_sistema ON recetas(sistema,resultado);
'''

def firstline(raw):
    return re.split(r'\n\s*\*|<br\s*/?>',raw,maxsplit=1,flags=re.I)[0].strip()

def clean_name(raw):
    s=texto(raw).strip(' ;\n')
    s=re.sub(r'\s*×\s*\d+(?:\.\d+)?','',s)
    s=re.sub(r'\(\s*\)','',s)
    return s.strip(' ;')

def amount(raw,default=None):
    s=texto(raw).strip(' ;*')
    m=re.search(r'×\s*(\d+(?:\.\d+)?)',s) or re.match(r'^(\d+(?:\.\d+)?)\s+',s) or re.search(r'\((\d+)\)',s)
    return (float(m[1]),'explicita') if m else (default,'unidad_implicita_en_lista' if default==1 else 'no_declarada')

def split_materials(raw):
    """Separadores a nivel de texto, nunca comas dentro de enlaces o plantillas."""
    code=mw.parse(raw);parts=['']
    for node in code.nodes:
        if isinstance(node,mw.nodes.Text):
            chunks=re.split(r'\s*(?:\n\s*\*+|\s+\+\s+|,\s*)',str(node))
            parts[-1]+=chunks[0]
            for chunk in chunks[1:]:parts.append(chunk)
        elif isinstance(node,mw.nodes.Tag) and str(node.tag).lower()=='br':parts.append('')
        else:parts[-1]+=str(node)
    return [p.strip(' *\n') for p in parts if texto(p).strip(' *;\n')]

def alternatives(raw):
    # Divide sólo nodos de texto, sin romper títulos/enlaces o rutas HTML.
    parts=['']
    for node in mw.parse(raw).nodes:
        if isinstance(node,mw.nodes.Tag) and str(node.tag) in {'i','b'} and texto(node.contents).strip().lower()=='or':
            parts.append('')
        elif isinstance(node,mw.nodes.Text):
            chunks=re.split(r"\s*(?:''or''|\bor\b|/)\s*",str(node),flags=re.I)
            parts[-1]+=chunks[0]
            for chunk in chunks[1:]:parts.append(chunk)
        else:parts[-1]+=str(node)
    return [re.sub(r'^\s*<br\s*/?>\s*','',p.strip(' ;\n'),flags=re.I) for p in parts if texto(p).strip(' ;\n')]

def section_for(text,table):
    pos=text.find(str(table));head=[]
    for m in re.finditer(r'^(={2,6})\s*(.*?)\s*\1\s*$',text[:pos],re.M):
        level=len(m[1]);head=[h for h in head if h[0]<level]+[(level,texto(m[2]))]
    return ' / '.join(h[1] for h in head)

class Writer:
    def __init__(self,ctx,p,ti,system,section):
        self.ctx=ctx;self.p=p;self.did=ctx.document(p);self.ti=ti;self.system=system;self.section=section;self.count=0

    def recipe(self,r,output,materials,qty=None,rule='no_declarada',notes='',status='documentada',priority=None,ids=''):
        rid=f'{self.did}:recipe{self.ti}.{r.number}'
        tt=targets(firstline(output));name=clean_name(firstline(output))
        target=tt[0][0] if len(tt)==1 else ''
        dest=None
        if target:_,_,dest,_=self.ctx.resolve(self.p['fuente'],target,self.p['titulo'])
        self.ctx.db.execute('INSERT INTO recetas VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
            (rid,self.did,self.system,self.ti,r.number,self.section,name,target,dest,ids or ' | '.join(form_ids(output)),qty,rule,priority,status,json.dumps(materials,ensure_ascii=False),texto(notes)))
        for ai,opt in enumerate(alternatives(re.split(r'\n\s*\*',output,maxsplit=1)[0]),1):
            links=targets(opt);link=links[0][0] if len(links)==1 else '';dest=None
            if link:_,_,dest,_=self.ctx.resolve(self.p['fuente'],link,self.p['titulo'])
            self.ctx.db.execute('INSERT INTO receta_resultados VALUES (?,?,?,?,?,?,?,?,?)',
                (rid+':out'+str(ai),rid,ai,clean_name(firstline(opt)),link,dest,opt,qty,rule))
        self.count+=1
        return rid

    def component(self,rid,group,raw,quantity=None,rule=None,role='consumido',alt=1):
        tt=targets(raw);target=tt[0][0] if len(tt)==1 else ''
        if not texto(raw).strip(' ;*') and not tt:return
        label=tt[0][1] if len(tt)==1 else clean_name(raw)
        if not tt:label=re.sub(r'^\d+(?:\.\d+)?\s+','',label)
        q,qr=amount(raw,quantity)
        if quantity is not None:q=quantity;qr=rule or 'columna_numerica'
        elif rule:qr=rule
        dest=None;state='sin_enlace'
        if target:_,_,dest,state=self.ctx.resolve(self.p['fuente'],target,self.p['titulo'])
        self.ctx.db.execute('INSERT INTO receta_componentes VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',
            (rid+f':g{group}a{alt}',rid,group,alt,role,label,target,dest,q,qr,raw,state))

    def material_list(self,rid,raw,default=1,group_start=0):
        for g,part in enumerate(split_materials(raw),group_start+1):
            for a,option in enumerate(alternatives(part),1):
                q,rule=amount(option,default)
                self.component(rid,g,option,q,rule,alt=a)

    def condition(self,rid,typ,value):
        if value:self.ctx.db.execute('INSERT INTO receta_condiciones VALUES (?,?,?,?,?)',(rid+':c'+sha(typ+value)[:12],rid,typ,value,f'tabla {self.ti}, fila '+rid.rsplit('.',1)[-1]))

def cell(r,j):return r.cells[j].raw if j<len(r.cells) and r.cells[j] else ''

def build_table(ctx,p,ti,t):
    rows=table_rows(t)
    if not rows:return
    # Sólo cabeceras iniciales: las celdas ! también se usan como datos.
    head=next((r.headers for r in reversed(rows) if r.is_header),[])
    lower=[key(x) for x in head]
    title=p['titulo'];system='';output_col=None;input_cols=[]
    if title=='Skyrim:Atronach Forge':system='forja_atronach';output_col=2;input_cols=list(range(3,7))
    elif any(h.startswith('used') for h in lower) and any(h.startswith('created') for h in lower):
        system={'Skyrim:Cooking':'cocina','Skyrim:Baking':'horneado','Skyrim:Smelting':'fundicion','Skyrim:Tanning':'curtido'}.get(title,'conversion_materiales')
        output_col=next(i for i,h in enumerate(lower) if h.startswith('created'));input_cols=[next(i for i,h in enumerate(lower) if h.startswith('used'))]
    elif title=='Skyrim:Recipes':system='receta_alquimia_escrita';output_col=0;input_cols=[4]
    elif any('raw materials' in h for h in lower):
        system='herreria';output_col=next((i for i,h in enumerate(lower) if h.startswith('name')),None)
        input_cols=[i for i,h in enumerate(lower) if 'raw materials' in h]
    elif any(h.split(' / ')[-1]=='materials' for h in lower) and any(h.split(' / ')[-1] in {'parts','options'} for h in lower):
        system='construccion' if any(h.split(' / ')[-1]=='parts' for h in lower) else 'mobiliario'
        output_col=max(i for i,h in enumerate(lower) if h.split(' / ')[-1] in {'parts','options'});input_cols=[next(i for i,h in enumerate(lower) if h.split(' / ')[-1]=='materials')]
    elif title in {'Skyrim:Grindstone','Skyrim:Workbench'} and 'requires' in lower:
        system='mejora_arma' if title.endswith('Grindstone') else 'mejora_armadura';output_col=0;input_cols=[1]
    elif title=='Skyrim:Forge' and 'requirement' in lower:
        system='requisitos_herreria';output_col=0;input_cols=[2]
    elif 'created staff' in lower:
        system='encantamiento_baston';output_col=0;input_cols=[2]
    elif 'ingredients' in lower and any(h.startswith('name') for h in lower):
        system='arañas' if title=='Skyrim:Spider Scrolls' else 'receta_objeto'
        output_col=next(i for i,h in enumerate(lower) if h.startswith('name'));input_cols=[lower.index('ingredients')]
    else:return
    if output_col is None or not input_cols:return
    w=Writer(ctx,p,ti,system,section_for(p['texto'],t));data=[r for r in rows if not r.is_header]
    skipped=0;grouped=set();header_raw={}
    for r in rows:
        if r.is_header:
            for j,c in enumerate(r.cells):
                if c:header_raw[j]=c.raw
    for r in data:
        actual_inputs=input_cols
        if system=='forja_atronach' and len(r.cells)!=len(head):
            # Las dos últimas celdas son notas y receta asociada. Las filas
            # irregulares omiten una celda vacía de ingrediente.
            actual_inputs=list(range(3,len(r.cells)-2))
            ctx.issue('recetas',p,'fila_columnas_irregular','Fila con una celda vacía de ingrediente omitida; se identifican las notas y la receta asociada por las dos últimas celdas.',f'tabla {ti}, fila {r.number}','resuelto_estructura_y_contenido')
        output=cell(r,output_col);raws=[];seen_cells=set()
        for j in actual_inputs:
            c=r.cells[j] if j<len(r.cells) else None
            if c and (c.row,c.col) not in seen_cells:raws.append(c.raw);seen_cells.add((c.row,c.col))
        if not output or not texto(output).strip(' ;') or any(re.match(r'^totals?\b',key(texto(cell(r,j)))) for j in range(len(r.cells))):skipped+=1;continue
        if len({(c.row,c.col) for c in r.cells if c})==1:skipped+=1;continue
        joined=' '.join(raws);text=texto(joined).strip(' ;')
        if not text or re.fullmatch(r'(?:N/?A|None|Not craftable|Cannot be crafted|—|–|-)',text,re.I):skipped+=1;continue
        notes=' '.join(cell(r,j) for j,h in enumerate(lower) if h in {'notes','enchantment/notes'})
        if system=='forja_atronach':notes=cell(r,len(r.cells)-2)
        if system in {'cocina','horneado','fundicion','curtido','conversion_materiales'}:
            oc=r.cells[output_col];origin=(oc.row,oc.col)
            if origin in grouped:continue
            grouped.add(origin)
            members=[row for row in data if len(row.cells)>output_col and row.cells[output_col] is oc]
            mats=[firstline(cell(row,input_cols[0])) for row in members]
            qty,qr=amount(firstline(output))
            rid=w.recipe(r,output,mats,qty,qr)
            for g,mat in enumerate(mats,1):
                q,rule=amount(mat);w.component(rid,g,mat,q,rule)
        elif system=='forja_atronach':
            prior=texto(cell(r,1));priority=int(prior) if prior.isdigit() else None
            rid=w.recipe(r,output,raws,1,'unidad_por_activacion',notes,priority=priority)
            previous=[]
            for g,raw in enumerate(raws,1):
                if not texto(raw):continue
                opts=alternatives(raw)
                if 'same 5 options' in raw:opts=previous
                if 'Raw Meat' in raw and targets(raw):
                    opts=['[['+target+'|'+label+']]' for target,label in targets(raw)];previous=opts
                for a,opt in enumerate(opts,1):w.component(rid,g,opt,1,'unidad_por_celda',alt=a)
            if 'Sigil Stone' in notes:
                w.component(rid,10,'[[Skyrim:Sigil Stone|Sigil Stone]]',1,'requisito',role='requisito_no_consumido')
            w.condition(rid,'condicion_fuente',texto(notes))
        elif system=='herreria':
            if all(re.fullmatch(r'(?:N/?A|—|-|)',texto(raw).strip(),re.I) for raw in raws):skipped+=1;continue
            qty,qr=amount(firstline(output),1)
            if qr=='unidad_implicita_en_lista':qr='unidad_por_objeto'
            batch_note=re.search(r'Produces\s+(\d+|two|three|four)\s+at one time',texto(notes),re.I)
            if batch_note:
                word=batch_note[1].lower();qty=float(word) if word.isdigit() else {'two':2,'three':3,'four':4}[word];qr='lote_explicito_nota'
            eq=next((raw for raw in raws if '=' in raw or re.search(r'\bMakes\s+\d+',texto(raw),re.I)),None)
            if eq:
                m=re.search(r'(?:=\s*(?:;\s*)?(?:Makes\s+)?|\bMakes\s+)(\d+)',texto(eq),re.I)
                qty=float(m[1]) if m else None;qr='lote_explicito' if m else 'lote_no_interpretado'
            rid=w.recipe(r,output,raws,qty,qr,notes)
            done=set();g=0
            for j in input_cols:
                c=r.cells[j] if j<len(r.cells) else None
                if not c or (c.row,c.col) in done:continue
                done.add((c.row,c.col));raw=c.raw;s=texto(raw).strip()
                if not s or s in {'0','—','-','N/A'}:continue
                if re.search(r'Unlocked by|Requires|cannot be|not craftable',s,re.I):
                    w.condition(rid,'requisito_o_disponibilidad',s);continue
                if re.fullmatch(r'\d+(?:\.\d+)?',s):
                    g+=1;w.component(rid,g,header_raw.get(j,head[j]),float(s),'columna_numerica')
                else:
                    parts=split_materials(raw.split('=')[0])
                    for part in parts:
                        if re.match(r'^Makes\s+\d+',texto(part),re.I):continue
                        g+=1
                        for a,opt in enumerate(alternatives(part),1):
                            q,rule=amount(opt,1 if targets(opt) else None)
                            w.component(rid,g,opt,q,rule,alt=a)
            w.condition(rid,'requisitos_generales','Consultar requisitos_herreria y la sección de la página fuente; la tabla de materiales no enumera necesariamente ventajas o misiones previas.')
        elif system=='encantamiento_baston':
            rid=w.recipe(r,output,raws,1,'unidad_por_baston',notes)
            count=texto(cell(r,2)).strip();n=float(count) if count.isdigit() else None
            if n!=0:w.component(rid,1,'[[Skyrim:Heart Stone|Heart Stone]]',n,'columna_numerica' if n is not None else 'no_declarada')
            if 'spell' in lower:
                school=next((s for s in ['Alteration','Conjuration','Destruction','Illusion','Restoration'] if s in w.section),'')
                w.component(rid,2,'[[Skyrim:Staves#Unenchanted '+school+' Staff|Unenchanted '+school+' Staff]]',1,'regla_seccion')
                w.condition(rid,'hechizo_conocido',texto(cell(r,1)))
            else:
                w.condition(rid,'mision_y_materiales_especificos',texto(cell(r,1))+' | '+texto(notes))
                if 'Arm of the Moon' in output or 'Arm of the Sun' in output:
                    base='Arm of the Moon' if 'Arm of the Moon' in output else 'Arm of the Sun'
                    stone='Green Sigil Stone' if 'Moon' in base else 'Orange Sigil Stone'
                    w.component(rid,2,'Unenchanted '+base,1,'regla_nota')
                    w.component(rid,3,'[[Skyrim:'+stone+'|'+stone+']]',1,'regla_nota')
                elif 'Staff of Sheogorath' in output:
                    for g,item in enumerate(['Branch of the Tree of Shades',"Ciirta's Eye"],2):w.component(rid,g,'[[Skyrim:'+item+'|'+item+']]',1,'regla_nota')
        elif system=='receta_alquimia_escrita':
            bad='†' in joined or '‡' in joined
            rid=w.recipe(r,output,raws,None,'efecto_declarado_por_documento',status='erronea_segun_fuente' if bad else 'documento_del_juego',ids=' | '.join(form_ids(cell(r,2))))
            w.material_list(rid,joined)
            if bad:w.condition(rid,'error_documentado','El documento confunde sales de fuego/escarcha o incluye Gourd, que no es un ingrediente alquímico. La fuente menciona corrección USKP 1.3.2; no se modifica silenciosamente la receta.')
        elif system=='requisitos_herreria':
            rid=w.recipe(r,output,raws,status='lista_general_sin_cantidades')
            w.material_list(rid,joined,default=None)
            w.condition(rid,'ventaja_o_requisito',texto(cell(r,3)));w.condition(rid,'habilidad_herreria',texto(cell(r,4)))
        else:
            qty=None;qr='no_declarada'
            if system in {'construccion','mobiliario'}:
                qty,qr=amount(output,1)
                if qr=='unidad_implicita_en_lista':qr='unidad_de_construccion'
            if system=='arañas':qr='depende_de_gema_y_tipo_ver_condiciones'
            rid=w.recipe(r,output,raws,qty,qr,notes)
            if 'No materials needed' in texto(joined):w.condition(rid,'sin_materiales_y_requisito',texto(joined))
            else:w.material_list(rid,joined,default=None if system=='receta_objeto' else 1)
            if system in {'construccion','mobiliario'}:
                for j,h in enumerate(lower):
                    if h.split(' / ')[-1] in {'step','option','type','room'}:w.condition(rid,h.split(' / ')[-1],texto(cell(r,j)))
            if system.startswith('mejora_'):
                w.component(rid,100,firstline(output),1,'objeto_a_mejorar',role='objeto_transformado')
                w.condition(rid,'calidad_resultado','Depende de Herrería, ventajas y bonificaciones. No se calcula una calidad final.')
            if system=='arañas':
                if any(g in joined for g in ['Ruby','Sapphire','Emerald','Amethyst']):
                    w.condition(rid,'cantidad_variable','Receta elemental: 3 pergaminos con gema normal, 6 con gema perfecta, según Notes. Cada alternativa consume una sola gema.')
                if 'Not available in game' in notes:
                    ctx.db.execute("UPDATE recetas SET estado='no_disponible_en_juego_segun_fuente' WHERE receta_id=?",(rid,))
    ctx.db.execute('INSERT INTO tablas_fabricacion VALUES (?,?,?,?,?,?,?)',(w.did,ti,system,len(data),w.count,skipped,'extraida_con_reglas'))
    made={row[0]:row[1] for row in ctx.db.execute('SELECT fila,receta_id FROM recetas WHERE documento_id=? AND tabla=?',(w.did,ti))}
    for r in data:
        rid=made.get(r.number);status='receta';reason='Fila principal de receta.'
        if not rid and system in {'cocina','horneado','fundicion','curtido','conversion_materiales'}:
            oc=r.cells[output_col] if output_col<len(r.cells) else None
            rid=made.get(oc.row) if oc else None
            if rid:status='continuacion_ingredientes';reason='Celda de resultado compartida por rowspan.'
        if not rid:
            status='excluida';reason='Total, cabecera, fila sin materiales o N/A; no se crea una receta.'
        ctx.db.execute('INSERT INTO filas_fabricacion VALUES (?,?,?,?,?,?)',(w.did,ti,r.number,rid,status,reason))
    ctx.coverage('recetas',p,'tabla_'+str(ti),len(data),len(data),'Filas examinadas; '+str(w.count)+' recetas, '+str(skipped)+' filas sin receta. Las filas de ingredientes con rowspan pertenecen a una sola receta.')

def build(ctx):
    candidates=json.loads((__import__('descargar').ROOT/'data/trabajo/perfil_editorial.json').read_text(encoding='utf-8'))
    titles={x['titulo'] for x in candidates}|{'Skyrim:Recipes'}
    # Staves y Staff Enchanter transcluyen el mismo catálogo. Se conserva una fuente canónica de tabla.
    titles.discard('Skyrim:Staves')
    for title in sorted(titles):
        p=ctx.pages['uesp',title]
        for ti,t in enumerate(tables(p['texto']),1):build_table(ctx,p,ti,t)
    for candidate in candidates:
        p=ctx.pages['uesp',candidate['titulo']];did=ctx.document(p);ti=candidate['tabla']
        extracted=ctx.db.execute('SELECT 1 FROM tablas_fabricacion WHERE documento_id=? AND tabla=?',(did,ti)).fetchone()
        treatment='modelada' if extracted else 'no_es_tabla_de_fabricacion_admitida'
        if candidate['titulo']=='Skyrim:Staves':treatment='duplicada_en_staff_enchanter'
        if candidate['titulo']=='Skyrim:Useful Potions':treatment='ejemplos_incluidos_en_combinaciones_derivadas'
        ctx.db.execute('INSERT INTO tablas_candidatas_recetas VALUES (?,?,?,?)',(did,ti,candidate['cabeceras'],treatment))
