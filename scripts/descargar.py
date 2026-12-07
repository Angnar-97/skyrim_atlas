"""Instantáneas reanudables de las API públicas; una petición a la vez por proveedor."""
import argparse
import concurrent.futures
import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    'fandom_es': {'api': 'https://elderscrolls.fandom.com/es/api.php', 'namespaces': [0, 10, 14],
                  'web': 'https://elderscrolls.fandom.com/es/wiki/', 'idioma': 'es', 'licencia': 'CC-BY-SA-3.0'},
    'uesp': {'api': 'https://en.uesp.net/w/api.php', 'namespaces': [134, 146],
             'web': 'https://en.uesp.net/wiki/', 'idioma': 'en', 'licencia': 'CC-BY-SA-2.5'},
}

def fetch(source, key, params):
    folder = ROOT / 'data/raw' / source
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / (key + '.json')
    if dest.exists():
        obj = json.loads(dest.read_text(encoding='utf-8'))
        digest = hashlib.sha256(json.dumps(obj['respuesta'], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        if obj['sha256_respuesta'] != digest:
            raise ValueError(f'Caché alterada: {dest}')
        return obj
    url = SOURCES[source]['api'] + '?' + urllib.parse.urlencode({'format': 'json', **params})
    req = urllib.request.Request(url, headers={'User-Agent': 'SkyrimAtlas/0.1 (public API; cached academic dataset)', 'Accept': 'application/json'})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as response:
                result = json.load(response)
            if 'error' in result:
                if result['error'].get('code') == 'maxlag':
                    time.sleep(5 * (attempt + 1)); continue
                raise RuntimeError(result['error'])
            break
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504):
                raise
            time.sleep(min(60, int(exc.headers.get('Retry-After', 5 * (attempt + 1)))))
        except (TimeoutError, urllib.error.URLError):
            if attempt == 4: raise
            time.sleep(3 * (attempt + 1))
    else:
        raise RuntimeError(f'Fuente no disponible: {url}')
    obj = {'url': url, 'recuperado_utc': datetime.now(timezone.utc).isoformat(), 'respuesta': result,
           'sha256_respuesta': hashlib.sha256(json.dumps(result, ensure_ascii=False, sort_keys=True).encode()).hexdigest()}
    temp = dest.with_suffix('.tmp')
    temp.write_text(json.dumps(obj, ensure_ascii=False), encoding='utf-8')
    temp.replace(dest)
    time.sleep(0.25)
    return obj

def download(source):
    conf = SOURCES[source]
    for prop in ('general', 'rightsinfo', 'statistics', 'namespaces', 'namespacealiases'):
        fetch(source, 'siteinfo_' + prop, {'action': 'query', 'meta': 'siteinfo', 'siprop': prop})
    if source == 'uesp':
        fetch(source, 'politica_licencia', {'action': 'query', 'prop': 'revisions', 'rvprop': 'ids|timestamp|content',
              'rvslots': 'main', 'titles': 'UESPWiki:Copyright and Ownership'})
        fetch(source, 'plantillas_enlaces', {'action':'query','prop':'revisions','rvprop':'ids|timestamp|content',
              'rvslots':'main','titles':'Template:Faction|Template:Quest Link|Template:Place Link|Template:Effect Link|Template:Ingredient Summary'})
    totals = {}
    for ns in conf['namespaces']:
        continuation, batch, count = {}, 0, 0
        while True:
            obj = fetch(source, f'ns{ns}_{batch:05d}', {'action': 'query', 'generator': 'allpages',
                        'gapnamespace': ns, 'gaplimit': 50, 'prop': 'revisions',
                        'rvprop': 'ids|timestamp|content', 'rvslots': 'main', **continuation})
            result = obj['respuesta']
            count += len(result.get('query', {}).get('pages', {}))
            batch += 1
            if batch % 25 == 0:
                print(f'{source} ns={ns}: {count:,} páginas, {batch} lotes', flush=True)
            continuation = result.get('continue')
            if not continuation: break
        totals[str(ns)] = {'paginas': count, 'lotes': batch}
    done = {'fuente': source, 'completo': True, 'espacios': totals, 'fin_utc': datetime.now(timezone.utc).isoformat()}
    receipt=ROOT/'data/raw'/source/'completo.json'
    if receipt.exists():
        previous=json.loads(receipt.read_text(encoding='utf-8'))
        if previous['espacios']!=totals:raise ValueError('El inventario difiere del cierre de la instantánea')
        done=previous
    else:
        receipt.write_text(json.dumps(done, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(done, ensure_ascii=False), flush=True)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--fuente', choices=list(SOURCES))
    args = parser.parse_args()
    pinned = ROOT/'auditoria/manifiesto_fuentes.json'
    if pinned.exists():
        errors=[]
        for item in json.loads(pinned.read_text(encoding='utf-8')):
            path=ROOT/item['archivo']
            # completo.json registra el fin del recorrido, no es una entrada de datos.
            if path.name=='completo.json': continue
            if not path.exists():errors.append(str(path))
            else:
                with path.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
                if actual!=item['sha256']:errors.append(str(path))
        if errors:
            raise ValueError('La versión está fijada por manifiesto y necesita su caché original. No se sustituirá por revisiones actuales: '+str(errors[:5]))
    if args.fuente: download(args.fuente)
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            for result in pool.map(download, SOURCES): pass

if __name__ == '__main__': main()
