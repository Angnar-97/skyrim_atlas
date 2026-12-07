import collections
import json
import sqlite3
from descargar import ROOT
from tablas_wiki import tables,table_rows

def main():
    c=sqlite3.connect(ROOT/'data/trabajo/inventario.sqlite')
    result=[]
    for source,pid,title,text in c.execute("SELECT fuente,id,titulo,texto FROM paginas WHERE ns IN (0,134,146) AND redireccion='' AND texto LIKE '%{|%'"):
        if source!='uesp':continue
        for i,t in enumerate(tables(text),1):
            rows=table_rows(t)
            data=[r for r in rows if not r.is_header]
            hdr=' | '.join(dict.fromkeys(h for r in rows for h in r.headers))
            if any(w in hdr.lower() for w in ['ingredients','raw materials','materials','created','used','requires','recipe']):
                result.append({'fuente':source,'pagina':pid,'titulo':title,'tabla':i,'filas':len(data),'cabeceras':hdr[:1800]})
    (ROOT/'data/trabajo/perfil_editorial.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Tablas candidatas',len(result),'páginas',len(set(r['titulo'] for r in result)))

if __name__=='__main__':main()
