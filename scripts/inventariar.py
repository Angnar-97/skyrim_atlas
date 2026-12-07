"""Conserva la instantánea, comprueba lotes y perfila las fichas disponibles."""
import collections
import hashlib
import json
import sqlite3
from pathlib import Path
import mwparserfromhell as mw
from descargar import ROOT, SOURCES
from modelo import categories, redirect, template_name

def main():
    work = ROOT / 'data/trabajo'
    work.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(work / 'inventario.sqlite')
    db.executescript('DROP TABLE IF EXISTS paginas; CREATE TABLE paginas (fuente TEXT, id INTEGER, titulo TEXT, ns INTEGER, revision INTEGER, fecha TEXT, recuperado TEXT, lote TEXT, sha256 TEXT, redireccion TEXT, texto TEXT, PRIMARY KEY(fuente,id), UNIQUE(fuente,titulo));')
    profiles = {}
    for source, conf in SOURCES.items():
        folder = ROOT / 'data/raw' / source
        complete = json.loads((folder / 'completo.json').read_text(encoding='utf-8'))
        tcounts, ccounts, ns_counts = collections.Counter(), collections.Counter(), collections.Counter()
        for ns in conf['namespaces']:
            for n in range(complete['espacios'][str(ns)]['lotes']):
                path = folder / f'ns{ns}_{n:05d}.json'
                obj = json.loads(path.read_text(encoding='utf-8'))
                digest = hashlib.sha256(json.dumps(obj['respuesta'], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
                assert digest == obj['sha256_respuesta'], path
                for page in obj['respuesta'].get('query', {}).get('pages', {}).values():
                    rev = page['revisions'][0]
                    text = rev['slots']['main'].get('*', '')
                    db.execute('INSERT INTO paginas VALUES (?,?,?,?,?,?,?,?,?,?,?)', (source, page['pageid'], page['title'], page['ns'], rev['revid'], rev['timestamp'], obj['recuperado_utc'], str(path.relative_to(ROOT)).replace('\\','/'), hashlib.sha256(text.encode()).hexdigest(), redirect(text), text))
                    ns_counts[ns] += 1
                    if page['ns'] in (0,134,146) and not redirect(text):
                        code = mw.parse(text)
                        tcounts.update(template_name(t) for t in code.filter_templates(recursive=False))
                        ccounts.update(categories(text))
                if n % 50 == 0: db.commit()
        profiles[source] = {'espacios': dict(ns_counts), 'plantillas': tcounts.most_common(), 'categorias': ccounts.most_common()}
        print(source, dict(ns_counts), 'fichas:', tcounts.most_common(25), flush=True)
    db.commit()
    db.close()
    (work / 'perfil.json').write_text(json.dumps(profiles, ensure_ascii=False, indent=2), encoding='utf-8')

if __name__ == '__main__': main()
