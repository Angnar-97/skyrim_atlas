"""Construye de forma aditiva la revisión editorial 0.2 sobre el catálogo 0.1."""
import json
import re
import sqlite3
import time
from descargar import ROOT
import editorial_comun,cronologias,etapas_misiones,recetas,alquimia,perfilar_editorial

def editorial(ctx):
    db=ctx.db
    db.executescript('''CREATE TABLE contrastes_atributos(contraste_id TEXT PRIMARY KEY,ficha_es_id TEXT REFERENCES fichas,ficha_uesp_id TEXT REFERENCES fichas,campo TEXT,atributo_es_id TEXT REFERENCES atributos,atributo_uesp_id TEXT REFERENCES atributos,valor_es REAL,valor_uesp REAL,estado TEXT);
    CREATE TABLE revision_clasificacion(entidad_id TEXT PRIMARY KEY REFERENCES entidades,tipo_revision TEXT,evidencia TEXT,estado TEXT);''')
    # Sólo atributos simples, mismo campo, una sola observación por ficha/campo.
    fields={'peso','valor','salud','magia','aguante','dano','armadura'}
    for fa,fb in db.execute('SELECT DISTINCT ficha_es_id,ficha_uesp_id FROM correspondencias'):
        aa={};bb={}
        for fid,out in [(fa,aa),(fb,bb)]:
            for aid,field,value in db.execute("SELECT atributo_id,campo_normalizado,valor_numerico FROM atributos WHERE ficha_id=? AND valor_numerico IS NOT NULL AND (contexto_campo='' OR lower(contexto_campo) IN ('skyrim','dragonborn','dawnguard','hearthfire'))",(fid,)):
                if field in fields:out.setdefault(field,[]).append((aid,value))
        for field in sorted(aa.keys()&bb.keys()):
            if len(aa[field])!=1 or len(bb[field])!=1:continue
            a,av=aa[field][0];b,bv=bb[field][0]
            db.execute('INSERT INTO contrastes_atributos VALUES (?,?,?,?,?,?,?,?,?)',(editorial_comun.sha(a+'|'+b)[:24],fa,fb,field,a,b,av,bv,'coincide' if av==bv else 'difiere_requiere_contexto'))
    for eid,title,source in db.execute("SELECT entidad_id,titulo,fuente_id FROM entidades WHERE tipo_principal='sin_clasificar'"):
        p=ctx.pages[source,title];text=p['texto']
        if re.search(r'\{\{\s*(?:Index|List|Category Tree|Navbox)\b',text,re.I):typ='indice_o_navegacion';ev='Plantilla explícita de índice, lista o navegación; revisar uso en página.'
        elif re.search(r'\[\[Category:Skyrim-(?:Skills|Gameplay|Game Differences|Technical)',text,re.I):typ='mecanica_o_documentacion';ev='Categoría explícita de mecánica o documentación.'
        else:typ='pendiente_de_clasificacion';ev='Sin evidencia suficiente para asignar un concepto nuevo con seguridad.'
        db.execute('INSERT INTO revision_clasificacion VALUES (?,?,?,?)',(eid,typ,ev,'cribado_automatico_no_equivale_a_revision_manual'))

def main():
    started=time.time();perfilar_editorial.main()
    db=sqlite3.connect(ROOT/'data/candidato_kaggle/atlas_skyrim.sqlite')
    schemas=[editorial_comun.SCHEMA,recetas.SCHEMA,alquimia.SCHEMA]
    names=[n for s in schemas for n in re.findall(r'CREATE TABLE (\w+)',s)]+['contrastes_atributos','revision_clasificacion']
    db.execute('PRAGMA foreign_keys=OFF')
    for name in reversed(names):db.execute('DROP TABLE IF EXISTS '+name)
    db.commit();db.execute('PRAGMA foreign_keys=ON')
    for s in schemas:db.executescript(s)
    pages=editorial_comun.load_pages();ctx=editorial_comun.Context(db,pages)
    for module in [cronologias,etapas_misiones,recetas,alquimia]:
        module.build(ctx);db.commit();print(module.__name__,'completado',round(time.time()-started,1),'s',flush=True)
    editorial(ctx);db.commit()
    counts={n:db.execute('SELECT count(*) FROM '+n).fetchone()[0] for n in names}
    (ROOT/'auditoria/ampliacion_0.2.json').write_text(json.dumps(counts,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(counts,ensure_ascii=False),flush=True);db.close()

if __name__=='__main__':main()
