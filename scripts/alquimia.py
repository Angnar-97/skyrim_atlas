"""Enumeración exacta de combinaciones de 2/3 fichas de ingredientes UESP.

Deriva presencia de efectos, no magnitudes, precio, disponibilidad conjunta ni
compatibilidad entre modificaciones. No suprime tríos que conservan los efectos
de una pareja: un tercer ingrediente puede modificar las magnitudes.
"""
import collections
import itertools
import json
from modelo import norm
from tablas_wiki import targets

SCHEMA='''
CREATE TABLE ingredientes_alquimia(ingrediente_id INTEGER PRIMARY KEY,ficha_id TEXT REFERENCES fichas,entidad_id TEXT REFERENCES entidades,nombre TEXT,form_id TEXT,contextos TEXT,categorias_disponibilidad TEXT);
CREATE TABLE efectos_alquimia(efecto_id INTEGER PRIMARY KEY,nombre TEXT,titulo_resuelto TEXT,entidad_id TEXT REFERENCES entidades,estado_resolucion TEXT);
CREATE TABLE ingrediente_efectos(ingrediente_id INTEGER REFERENCES ingredientes_alquimia,ranura INTEGER,efecto_id INTEGER REFERENCES efectos_alquimia,atributo_id TEXT REFERENCES atributos,nombre_original TEXT,modificadores_originales TEXT,PRIMARY KEY(ingrediente_id,ranura));
CREATE TABLE conjuntos_efectos(conjunto_id INTEGER PRIMARY KEY,numero_efectos INTEGER);
CREATE TABLE conjunto_efectos(conjunto_id INTEGER REFERENCES conjuntos_efectos,efecto_id INTEGER REFERENCES efectos_alquimia,PRIMARY KEY(conjunto_id,efecto_id));
CREATE TABLE combinaciones_alquimia(combinacion_id INTEGER PRIMARY KEY,ingrediente_1 INTEGER REFERENCES ingredientes_alquimia,ingrediente_2 INTEGER REFERENCES ingredientes_alquimia,ingrediente_3 INTEGER REFERENCES ingredientes_alquimia,conjunto_id INTEGER REFERENCES conjuntos_efectos,tiene_pareja_mismos_efectos INTEGER);
CREATE TABLE reglas_alquimia(regla_id TEXT PRIMARY KEY,documento_id TEXT REFERENCES documentos_editoriales,regla TEXT);
CREATE INDEX alquimia_por_ingredientes ON combinaciones_alquimia(ingrediente_1,ingrediente_2,ingrediente_3);
CREATE INDEX alquimia_por_conjunto ON combinaciones_alquimia(conjunto_id);
'''

def shared(a,b,c=0):return (a&b)|(a&c)|(b&c)

def build(ctx):
    db=ctx.db;p=ctx.pages['uesp','Skyrim:Alchemy'];did=ctx.document(p)
    rules={
        'combinacion':'Dos o tres ingredientes distintos; aparece cada efecto presente en al menos dos de ellos.',
        'alcance':'Combinaciones derivadas de las fichas UESP incluidas. Consultar contextos y categorías de cada ingrediente antes de suponer disponibilidad conjunta.',
        'magnitud':'No calcula potencia, duración, valor, clasificación final poción/veneno, ventajas ni Purity. Los modificadores de cada ranura se conservan.',
        'alias':'Los nombres de efecto se concilian mediante redirecciones de la misma instantánea UESP; no mediante parecido léxico.',
        'trios':'Se conservan todos los tríos con algún efecto compartido, incluidos los que tienen una pareja con los mismos efectos. Esta marca no asegura redundancia de magnitud.'}
    db.executemany('INSERT INTO reglas_alquimia VALUES (?,?,?)',[(k,did,v) for k,v in rules.items()])
    ingredients=list(db.execute("SELECT f.ficha_id,e.entidad_id,e.nombre,e.titulo FROM fichas f JOIN entidades e USING(entidad_id) WHERE f.concepto='ingrediente' AND e.fuente_id='uesp' ORDER BY f.ficha_id"))
    effect_map={};parsed=[]
    for fid,eid,name,title in ingredients:
        attrs={r[0]:r[1:] for r in db.execute('SELECT campo_normalizado,atributo_id,valor_wikitext,valor_texto FROM atributos WHERE ficha_id=? ORDER BY orden',(fid,))}
        effect_rows=[]
        for slot in range(1,5):
            attr,raw,label=attrs['efecto_'+str(slot)]
            links=targets(raw);target=links[0][0] if len(links)==1 else 'Skyrim:'+label
            resolved,fragment,dest,state=ctx.resolve('uesp',target,title)
            canonical=resolved+('#'+fragment if fragment else '')
            if canonical not in effect_map:effect_map[canonical]=(resolved.split(':',1)[-1],resolved,dest,state)
            mods={k:vals[1] for k,vals in attrs.items() if k in {'extra'+str(slot),'type'+str(slot)}}
            effect_rows.append((slot,canonical,attr,label,json.dumps(mods,ensure_ascii=False)))
        parsed.append((fid,eid,name,title,attrs,effect_rows))
    codes={k:i for i,k in enumerate(sorted(effect_map),1)}
    for name,idx in codes.items():db.execute('INSERT INTO efectos_alquimia VALUES (?,?,?,?,?)',(idx,*effect_map[name]))
    masks=[]
    for idx,(fid,eid,name,title,attrs,rows) in enumerate(parsed,1):
        context=[r[0] for r in db.execute('SELECT juego_o_expansion FROM contextos WHERE entidad_id=? ORDER BY 1',(eid,))]
        cats=[r[0] for r in db.execute('SELECT categoria FROM categorias WHERE entidad_id=? ORDER BY 1',(eid,))]
        formid=attrs.get('id_juego',('','',''))[2]
        db.execute('INSERT INTO ingredientes_alquimia VALUES (?,?,?,?,?,?,?)',(idx,fid,eid,name,formid,' | '.join(context),' | '.join(cats)))
        mask=0
        for slot,canonical,attr,label,mods in rows:
            effect_id=codes[canonical];mask|=1<<(effect_id-1)
            db.execute('INSERT INTO ingrediente_efectos VALUES (?,?,?,?,?,?)',(idx,slot,effect_id,attr,label,mods))
        masks.append((idx,mask))
    sets={};batch=[];ci=0
    def register(items,mask,pair_flag):
        nonlocal ci,batch
        if mask not in sets:
            sid=len(sets)+1;sets[mask]=sid
            db.execute('INSERT INTO conjuntos_efectos VALUES (?,?)',(sid,mask.bit_count()))
            db.executemany('INSERT INTO conjunto_efectos VALUES (?,?)',[(sid,e) for e in codes.values() if mask&(1<<(e-1))])
        ci+=1;ids=[i[0] for i in items]
        batch.append((ci,ids[0],ids[1],ids[2] if len(ids)==3 else None,sets[mask],pair_flag))
        if len(batch)>=10000:db.executemany('INSERT INTO combinaciones_alquimia VALUES (?,?,?,?,?,?)',batch);batch=[]
    for a,b in itertools.combinations(masks,2):
        mask=shared(a[1],b[1])
        if mask:register((a,b),mask,None)
    pairs=ci
    for a,b,c in itertools.combinations(masks,3):
        mask=shared(a[1],b[1],c[1])
        if mask:register((a,b,c),mask,int(mask in (a[1]&b[1],a[1]&c[1],b[1]&c[1])))
    if batch:db.executemany('INSERT INTO combinaciones_alquimia VALUES (?,?,?,?,?,?)',batch)
    ctx.coverage('alquimia',p,'fichas_ingrediente_con_cuatro_efectos',len(ingredients),len(parsed),f'{len(codes)} efectos resueltos, {pairs} parejas y {ci-pairs} tríos derivados. No son recetas publicadas individualmente por la fuente.')
    print('Alquimia:',len(ingredients),'ingredientes;',pairs,'parejas;',ci-pairs,'tríos',flush=True)
