"""Cruza fichas concretas, sin equiparar una página colectiva con un objeto."""
import collections
import re
import sqlite3
from descargar import ROOT
from modelo import key

TABLE_SQL='''CREATE TABLE correspondencias (
 entidad_es_id TEXT REFERENCES entidades, entidad_uesp_id TEXT REFERENCES entidades,
 ficha_es_id TEXT REFERENCES fichas, ficha_uesp_id TEXT REFERENCES fichas,
 atributo_es_id TEXT REFERENCES atributos, atributo_uesp_id TEXT REFERENCES atributos,
 identificador_tipo TEXT, identificador TEXT, metodo TEXT,
 PRIMARY KEY(ficha_es_id,ficha_uesp_id,identificador_tipo,identificador));'''

def construir_correspondencias(db):
    db.execute('DROP TABLE IF EXISTS correspondencias')
    db.execute(TABLE_SQL)
    identifiers=collections.defaultdict(lambda:collections.defaultdict(dict))
    query='''SELECT a.entidad_id,e.fuente_id,a.ficha_id,a.atributo_id,a.campo_normalizado,a.contexto_campo,a.valor_texto
      FROM atributos a JOIN entidades e USING(entidad_id)
      WHERE e.ambito='juego' AND a.campo_normalizado IN ('base_id','ref_id','id_juego')
      ORDER BY a.ficha_id,a.orden'''
    for eid,source,fid,aid,field,context,value in db.execute(query):
        if context and key(context) not in {'skyrim','dragonborn','dawnguard','hearthfire'}:continue
        value=value.strip().upper()
        if field in {'base_id','ref_id'} and not re.fullmatch(r'[0-9A-F]{8}',value):continue
        if field=='id_juego' and not re.fullmatch(r'(?:[0-9A-F]{8}|[A-Z][A-Z0-9_]{2,40})',value):continue
        identifiers[field,value][source].setdefault(fid,(eid,aid))
    for (field,value),sources in sorted(identifiers.items()):
        if len(sources['fandom_es'])==len(sources['uesp'])==1:
            esf,(ese,esa)=next(iter(sources['fandom_es'].items()))
            uf,(ue,ua)=next(iter(sources['uesp'].items()))
            db.execute('INSERT INTO correspondencias VALUES (?,?,?,?,?,?,?,?,?)',(ese,ue,esf,uf,esa,ua,field,value,'identificador_exacto_unico_por_fuente_y_ficha'))

def main():
    with sqlite3.connect(ROOT/'data/candidato_kaggle/atlas_skyrim.sqlite') as db:
        construir_correspondencias(db)
        print('Evidencias de correspondencia:',db.execute('SELECT count(*) FROM correspondencias').fetchone()[0])

if __name__=='__main__':main()
