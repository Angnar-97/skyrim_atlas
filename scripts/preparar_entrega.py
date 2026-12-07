"""Exportación, vistas de fichas y diccionario inspeccionable."""
import csv
import json
import shutil
import sqlite3
from descargar import ROOT
from diccionario_editorial import FIELDS

COMMON = {
 'entidad_id':'Clave estable del registro de página: proveedor e ID de página. No identifica por sí sola un ser único entre fuentes.',
 'fuente_id':'Proveedor de la instantánea; permite recuperar la licencia y la procedencia.',
 'pagina_id':'Identificador numérico estable de página en la wiki de origen.',
 'titulo':'Título exacto de la página en la instantánea.', 'nombre':'Título de consulta; en UESP se retira el espacio de nombres.',
 'idioma':'Idioma de la fuente, sin traducción automática.', 'ambito':'juego: página seleccionada por marca de Skyrim/expansión; lore: trasfondo general explícito.',
 'tipo_principal':'Concepto único, multiple cuando hay varios, o sin_clasificar. Consultar conceptos para el detalle.',
 'criterio_seleccion':'Regla y evidencia que aceptaron la página.', 'revision_id':'Revisión MediaWiki recuperada.',
 'fecha_revision_utc':'Fecha de la revisión, distinta de la fecha de descarga.', 'recuperado_utc':'Momento de recuperación del lote, en UTC.',
 'sha256_wikitext':'SHA-256 del wikitext original de la página.', 'url':'URL de la fuente.', 'url_revision':'Enlace permanente a la revisión utilizada.',
 'url_historial':'Historial de colaboradores utilizado para la atribución.', 'lote_original':'Archivo local de la respuesta API; no incluido en el ZIP público.',
 'concepto':'Clase editorial de ficha o categoría; pueden coexistir varias clases por página.', 'evidencia':'Campo, categoría o plantilla que fundamenta la marca.',
 'juego_o_expansion':'Marca explícita de la entrada. Ausencia no equivale a juego base.', 'categoria':'Categoría escrita explícitamente en el wikitext; no incluye categorías añadidas al expandir plantillas.',
 'ficha_id':'Identificador de una invocación concreta de ficha; una página puede tener varias variantes.', 'plantilla':'Nombre original de la plantilla de ficha.',
 'posicion':'Posición de la plantilla en el recorrido de plantillas, incluidas las anidadas.', 'atributo_id':'Identificador único de un parámetro no vacío de una ficha.',
 'orden':'Posición original; preserva duplicados y orden del contenido.', 'campo_original':'Nombre exacto del parámetro.',
 'campo_normalizado':'Nombre normalizado en castellano cuando existe correspondencia; en otro caso, nombre original normalizado.',
 'contexto_campo':'Prefijo del parámetro que identifica un juego; vacío cuando no existe prefijo explícito.',
 'valor_wikitext':'Valor original del parámetro, incluidas sus condiciones y marcas.', 'valor_texto':'Vista auxiliar legible; ⟦…⟧ indica una plantilla que no se ha expandido.',
 'valor_numerico':'Solo valor decimal simple en campos cuantitativos admitidos. NULL para rangos, expresiones e identificadores.',
 'contiene_plantilla':'1 si el valor original contiene plantillas; 0 en caso contrario.',
 'referencia_id':'Clave de una nota bibliográfica de la página.', 'grupo':'Grupo MediaWiki de la nota.', 'forma':'Etiqueta ref o plantilla ref.',
 'texto_wikitext':'Texto original de la nota o entrada de lista seleccionada.', 'texto_legible':'Representación auxiliar que conserva marcas de plantillas pendientes.',
 'estado':'Resultado explícito de la resolución; una ausencia o conflicto no se sustituye por un valor supuesto.',
 'mencion_id':'Clave de la entrada en una lista de apariciones, fuentes o misiones relacionadas.', 'seccion':'Encabezado original de la lista.',
 'solo_mencion':'Marca textual de solo mencionado; 0 significa que no se detectó la marca, no prueba de presencia física.',
 'plantilla_no_resuelta':'1 si la entrada contiene plantillas no expandidas en la vista legible.',
 'enlace_id':'Clave del vínculo extraído.', 'entidad_origen_id':'Página que contiene el vínculo.',
 'contexto':'atributo, referencia o mencion; no son relaciones semánticas intercambiables.',
 'registro_origen_id':'Clave del atributo, referencia o mención que contiene el vínculo.', 'campo':'Campo original normalizado o sección que da contexto al enlace.',
 'destino_original':'Destino escrito en la fuente, o derivado de una plantilla explícitamente documentada en metodo.',
 'destino_normalizado':'Destino tras normalizar espacios, alias de espacio de nombres y redirecciones.',
 'fragmento':'Ancla o sección del destino; debe conservarse al interpretar vínculos a índices.',
 'entidad_destino_id':'Clave del destino cuando pertenece a la selección; NULL cuando no se resuelve.',
 'etiqueta':'Etiqueta de presentación del enlace.', 'metodo':'Regla de extracción o correspondencia; distingue enlaces escritos de los derivados de una plantilla.',
 'entidad_es_id':'Página de la wiki española asociada por un ID exacto.', 'entidad_uesp_id':'Página UESP asociada por un ID exacto.',
 'ficha_es_id':'Ficha española concreta que contiene el identificador; evita equiparar una página colectiva con un solo objeto.',
 'ficha_uesp_id':'Ficha UESP concreta que contiene el identificador.',
 'atributo_es_id':'Parámetro español que aporta la evidencia del identificador coincidente.',
 'atributo_uesp_id':'Parámetro UESP que aporta la evidencia del identificador coincidente.',
 'identificador_tipo':'base_id, ref_id o id_juego; los tipos nunca se mezclan.', 'identificador':'ID textual coincidente, conservando ceros iniciales.',
 'incidencia_id':'Clave local del aviso.', 'tipo':'Clase de incidencia.', 'detalle':'Descripción concreta de la limitación o exclusión.',
 'licencia_original':'Licencia declarada para el contenido original del proveedor.', 'url_licencia':'Texto de la licencia original.',
 'recuperacion_inicio_utc':'Primera descarga de los lotes de páginas.', 'recuperacion_fin_utc':'Última descarga de los lotes de páginas.',
}
VIEWS = {
 'fichas_personajes': ('personaje',['raza','genero','nivel','salud','magia','aguante','clase','faccion','localizacion','ciudad','esencial','base_id','ref_id']),
 'fichas_misiones': ('mision',['id_juego','tipo','otorgante','localizacion','anterior','siguiente','requisito','recompensa']),
 'fichas_lugares': ('lugar',['tipo','region','provincia','localizacion','codigo_localizacion']),
 'fichas_ingredientes': ('ingrediente',['id_juego','peso','valor','efecto_1','efecto_2','efecto_3','efecto_4']),
}

def main():
    COMMON.update(FIELDS)
    out=ROOT/'data/candidato_kaggle';db=sqlite3.connect(out/'atlas_skyrim.sqlite')
    db.execute('CREATE INDEX IF NOT EXISTS atributos_ficha_campo ON atributos(ficha_id,campo_normalizado,orden)')
    for view,(concept,fields) in VIEWS.items():
        db.execute(f'DROP VIEW IF EXISTS {view}')
        # Una fila por ficha (variante), nunca un MAX que mezcle dos personajes de una misma página.
        cols=','.join(f"(SELECT group_concat(valor_texto,' || ') FROM (SELECT valor_texto FROM atributos a WHERE a.ficha_id=f.ficha_id AND a.campo_normalizado='{field}' AND (a.contexto_campo='' OR lower(a.contexto_campo) IN ('skyrim','dragonborn','dawnguard','hearthfire')) ORDER BY a.orden)) AS {field}" for field in fields)
        db.execute(f"CREATE VIEW {view} AS SELECT f.ficha_id,e.entidad_id,e.fuente_id,e.nombre,e.ambito,{cols},e.url_revision FROM fichas f JOIN entidades e USING(entidad_id) WHERE f.concepto='{concept}'")
    db.commit()
    schema={}; dictionary=[]
    for name,typ,sql in db.execute("SELECT name,type,sql FROM sqlite_master WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%' ORDER BY type,name").fetchall():
        columns=db.execute(f'PRAGMA table_info("{name}")').fetchall()
        schema[name]={'tipo':typ,'sql':sql,'columnas':[{'nombre':c[1],'tipo':c[2],'clave_primaria':bool(c[5]),'no_nulo_declarado':bool(c[3])} for c in columns], 'claves_externas':[list(x) for x in db.execute(f'PRAGMA foreign_key_list("{name}")')], 'filas':db.execute(f'SELECT count(*) FROM "{name}"').fetchone()[0]}
        for c in columns:
            desc=COMMON.get(c[1],f'Vista de consulta del campo {c[1]} en atributos. Valores múltiples separados por ||; vacío si no consta.')
            if name=='referencias' and c[1]=='nombre':desc='Nombre de la nota; vacío para referencias sin nombre.'
            dictionary.append((name,c[1],c[2],int(bool(c[5])),desc))
        with (out/(name+'.csv')).open('w',encoding='utf-8',newline='') as f:
            cur=db.execute(f'SELECT * FROM "{name}"');w=csv.writer(f);w.writerow([d[0] for d in cur.description]);w.writerows(cur)
    with (out/'diccionario_datos.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f);w.writerow(['tabla','columna','tipo_sqlite','clave_primaria','descripcion']);w.writerows(dictionary)
    with (out/'diccionario_campos.csv').open('w',encoding='utf-8',newline='') as f:
        cur=db.execute('SELECT e.fuente_id,f.plantilla,a.campo_original,a.campo_normalizado,a.contexto_campo,count(*) AS registros FROM atributos a JOIN entidades e USING(entidad_id) JOIN fichas f USING(ficha_id) GROUP BY 1,2,3,4,5 ORDER BY 1,2,3,4,5')
        w=csv.writer(f);w.writerow([d[0] for d in cur.description]);w.writerows(cur)
    (out/'esquema.json').write_text(json.dumps(schema,ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'esquema.sql').write_text('\n\n'.join(v['sql']+';' for v in schema.values()),encoding='utf-8')
    for name in ['README.md','LICENSE-DATOS.md']:
        if (ROOT/name).exists(): shutil.copy2(ROOT/name,out/name)
    for folder in ['docs','examples']:
        if (ROOT/folder).exists():shutil.copytree(ROOT/folder,out/folder,dirs_exist_ok=True)
    shutil.copy2(ROOT/'data/trabajo/seleccion.csv',out/'auditoria_seleccion.csv')
    db.close()
    print(json.dumps({k:v['filas'] for k,v in schema.items()},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
