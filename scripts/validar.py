"""Controles de selección, conservación, referencias, exportación y procedencia."""
import collections
import csv
import hashlib
import json
import sqlite3
from descargar import ROOT, SOURCES

def main():
    out=ROOT/'data/candidato_kaggle';db=sqlite3.connect(out/'atlas_skyrim.sqlite');db.row_factory=sqlite3.Row
    inv=sqlite3.connect(ROOT/'data/trabajo/inventario.sqlite');inv.row_factory=sqlite3.Row
    checks=[]
    def check(name,ok,detail=''):
        checks.append({'control':name,'correcto':bool(ok),'detalle':detail})
    check('integridad_sqlite',db.execute('PRAGMA integrity_check').fetchone()[0]=='ok')
    errors=[list(x) for x in db.execute('PRAGMA foreign_key_check')]
    check('claves_externas',not errors,errors[:10])
    decisions=list(csv.DictReader((out/'auditoria_seleccion.csv').open(encoding='utf-8',newline='')))
    main_count=inv.execute('SELECT count(*) FROM paginas WHERE ns IN (0,134,146)').fetchone()[0]
    check('seleccion_cubre_inventario',len(decisions)==main_count,{'inventario':main_count,'decisiones':len(decisions)})
    expected={(d['fuente_id'],int(d['pagina_id'])) for d in decisions if d['seleccion'] in ('juego','lore')}
    observed={(r[0],r[1]) for r in db.execute('SELECT fuente_id,pagina_id FROM entidades')}
    check('seleccion_identica_al_catalogo',expected==observed,{'seleccion':len(expected),'catalogo':len(observed)})
    provenance_errors=[]
    for r in db.execute('SELECT * FROM entidades'):
        p=inv.execute('SELECT * FROM paginas WHERE fuente=? AND id=?',(r['fuente_id'],r['pagina_id'])).fetchone()
        if p is None or p['revision']!=r['revision_id'] or hashlib.sha256(p['texto'].encode()).hexdigest()!=r['sha256_wikitext']:
            provenance_errors.append(r['entidad_id'])
    check('revisiones_y_huellas_de_todas_las_paginas',not provenance_errors,provenance_errors[:10])
    schema=json.loads((out/'esquema.json').read_text(encoding='utf-8'))
    export_errors=[]
    for table,info in schema.items():
        with (out/(table+'.csv')).open(encoding='utf-8',newline='') as f:
            reader=csv.reader(f);cols=next(reader)
            if cols!=[c['nombre'] for c in info['columnas']]:export_errors.append(table+':cabecera')
            count=0
            for row in reader:
                count+=1
                if len(row)!=len(cols):export_errors.append(table+':ancho');break
        actual=db.execute(f'SELECT count(*) FROM "{table}"').fetchone()[0]
        if count!=actual or actual!=info['filas']:export_errors.append(table+':conteo')
    check('csv_coinciden_con_sqlite_y_esquema',not export_errors,export_errors)
    origin_errors=[]
    for context,table,pk in [('atributo','atributos','atributo_id'),('referencia','referencias','referencia_id'),('mencion','menciones','mencion_id')]:
        n=db.execute(f'SELECT count(*) FROM enlaces e LEFT JOIN {table} t ON e.registro_origen_id=t.{pk} AND e.entidad_origen_id=t.entidad_id WHERE e.contexto=? AND t.{pk} IS NULL',(context,)).fetchone()[0]
        if n:origin_errors.append((context,n))
    check('origenes_de_los_enlaces',not origin_errors,origin_errors)
    check('ids_juego_no_convertidos_en_numeros',db.execute("SELECT count(*) FROM atributos WHERE campo_normalizado IN ('base_id','ref_id','id_juego') AND valor_numerico IS NOT NULL").fetchone()[0]==0)
    check('valores_cero_conservados',db.execute('SELECT count(*) FROM atributos WHERE valor_numerico=0').fetchone()[0]>0)
    # Casos reales comprobados en ambas fuentes: incluye IDs con ceros, rango y expansiones.
    probes=[('fandom_es','Balgruuf el Grande','base_id','00013BBD'),('uesp','Skyrim:Balgruuf the Greater','base_id','00013BBD'),
            ('fandom_es','Antes de la tormenta (Skyrim)','id_juego','MQ102'),('uesp','Skyrim:Bleak Falls Barrow (quest)','id_juego','MQ103')]
    for source,title,field,value in probes:
        n=db.execute('SELECT count(*) FROM atributos a JOIN entidades e USING(entidad_id) WHERE fuente_id=? AND titulo=? AND campo_normalizado=? AND valor_texto=?',(source,title,field,value)).fetchone()[0]
        check('muestra:'+source+':'+title+':'+field,n==1)
    check('lore_separado_de_ficha_alduin',db.execute("SELECT ambito FROM entidades WHERE fuente_id='fandom_es' AND titulo='Alduin'").fetchone()[0]=='lore' and db.execute("SELECT ambito FROM entidades WHERE fuente_id='fandom_es' AND titulo='Alduin (Skyrim)'").fetchone()[0]=='juego')
    check('variantes_de_capitan_valmir',db.execute("SELECT count(*) FROM fichas f JOIN entidades e USING(entidad_id) WHERE e.titulo='Skyrim:Captain Valmir' AND f.concepto='personaje'").fetchone()[0]==2)
    check('expansion_serana',db.execute("SELECT count(*) FROM contextos c JOIN entidades e USING(entidad_id) WHERE e.titulo='Skyrim:Serana' AND c.juego_o_expansion='Dawnguard'").fetchone()[0]==1)
    check('contraparte_balgruuf',db.execute("SELECT count(*) FROM correspondencias WHERE identificador_tipo='base_id' AND identificador='00013BBD'").fetchone()[0]==1)
    cross_errors=db.execute('''SELECT count(*) FROM correspondencias c
      JOIN atributos a ON a.atributo_id=c.atributo_es_id JOIN atributos b ON b.atributo_id=c.atributo_uesp_id
      WHERE a.ficha_id<>c.ficha_es_id OR b.ficha_id<>c.ficha_uesp_id OR a.entidad_id<>c.entidad_es_id OR b.entidad_id<>c.entidad_uesp_id
       OR upper(a.valor_texto)<>c.identificador OR upper(b.valor_texto)<>c.identificador
       OR a.campo_normalizado<>c.identificador_tipo OR b.campo_normalizado<>c.identificador_tipo''').fetchone()[0]
    check('correspondencias_a_fichas_y_atributos_exactos',cross_errors==0,cross_errors)
    from validar_editorial import validate
    validate(db,check)
    references=[dict(r) for r in db.execute('SELECT estado,count(*) AS registros FROM referencias GROUP BY estado')]
    sources=[dict(r) for r in db.execute('SELECT fuente_id,ambito,count(*) AS paginas FROM entidades GROUP BY 1,2')]
    types=[dict(r) for r in db.execute('SELECT concepto,count(DISTINCT entidad_id) AS paginas FROM conceptos GROUP BY concepto ORDER BY paginas DESC')]
    summary={
        'version':'0.2.0','estado':'candidato_local_ampliado_y_validado','fecha_local':'2026-11-19','zona_horaria':'Europe/Madrid',
        'unidad_catalogo':'Página de una wiki; no equivale a una entidad ficticia única entre fuentes, juegos y variantes.',
        'paginas_inventariadas':inv.execute('SELECT count(*) FROM paginas').fetchone()[0],
        'paginas_espacios_de_contenido':main_count,'paginas_seleccionadas':len(observed),'seleccion_por_fuente_y_ambito':sources,
        'conceptos_no_aditivos':types,'tablas_y_vistas':{n:x['filas'] for n,x in schema.items()},
        'correspondencias_pares_distintos':db.execute('SELECT count(*) FROM (SELECT DISTINCT entidad_es_id,entidad_uesp_id FROM correspondencias)').fetchone()[0],
        'correspondencias_pares_fichas_distintos':db.execute('SELECT count(*) FROM (SELECT DISTINCT ficha_es_id,ficha_uesp_id FROM correspondencias)').fetchone()[0],
        'enlaces_por_estado':[dict(r) for r in db.execute('SELECT estado,count(*) AS registros FROM enlaces GROUP BY estado')],
        'referencias_por_estado':references,'campos_con_plantillas':db.execute('SELECT count(*) FROM atributos WHERE contiene_plantilla=1').fetchone()[0],
        'controles':checks,'todos_los_controles_correctos':all(c['correcto'] for c in checks),
        'limitaciones':[
            'Selección por marcas de página y categorías explícitas; no certifica exhaustividad del juego ni de todo el lore.',
            'Las revisiones se recuperaron por lotes; no constituyen una transacción simultánea de las dos wikis.',
            'Los registros de las dos wikis y las versiones por juego no se fusionan; contar páginas no cuenta personajes únicos.',
            'Los párrafos narrativos, diálogos y textos de libros no se convierten en afirmaciones ni se redistribuyen completos.',
            'La ampliación modela seis eras de dos fuentes, todas las Journal Entries recuperadas y tablas de fabricación identificadas. No equivale a una extracción exhaustiva de los archivos del juego.',
            'Las cronologías conservan rótulos, fechas, referencias y vínculos; los pasajes narrativos se identifican por huella y revisión. Referencias en un rótulo no es un resumen de la acción.',
            'Una receta puede reaparecer en varias páginas. Los requisitos generales y documentos alquímicos erróneos no son recetas ejecutables completas.',
            'Las combinaciones de alquimia son derivadas. No calculan magnitud, precio, Purity ni disponibilidad conjunta entre ediciones, contenido no usado y modificaciones.',
            'Las categorías generadas por plantillas y sus valores por defecto no se infieren; las plantillas desconocidas quedan visibles.',
            'La ausencia de marca de expansión no demuestra pertenencia al juego base; Skyrim en UESP engloba también DLC y Creations.',
            'Las etiquetas españolas proceden de una wiki colaborativa; no se presentan como cotejo con la traducción oficial.',
            'Las correspondencias usan IDs simples únicos por ficha y fuente; los IDs con xx/FExxx, listas y variantes se conservan sin emparejar automáticamente.',
            'Los enlaces no resueltos, notas sin definición y entradas sin clasificación se mantienen explícitos.',
        ]}
    (out/'resumen_calidad.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    audit=ROOT/'auditoria';audit.mkdir(exist_ok=True)
    (audit/'validacion.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'paginas':len(observed),'fuentes':sources,'controles_correctos':summary['todos_los_controles_correctos'],'fallos':[c for c in checks if not c['correcto']]},ensure_ascii=False),flush=True)
    if not summary['todos_los_controles_correctos']: raise SystemExit(1)

if __name__=='__main__':main()
