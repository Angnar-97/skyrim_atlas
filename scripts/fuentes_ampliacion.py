"""Fuentes suplementarias fijadas para la revisión 0.2, sin alterar la caché 0.1."""
import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from descargar import ROOT,SOURCES

RAW=ROOT/'data/raw_ampliacion/v0.2.0'

def fetch(source,name,params):
    folder=RAW/source;folder.mkdir(parents=True,exist_ok=True)
    path=folder/(name+'.json')
    if path.exists():
        obj=json.loads(path.read_text(encoding='utf-8'))
        assert hashlib.sha256(json.dumps(obj['respuesta'],ensure_ascii=False,sort_keys=True).encode()).hexdigest()==obj['sha256_respuesta'],path
        return obj
    url=SOURCES[source]['api']+'?'+urllib.parse.urlencode({'format':'json',**params})
    req=urllib.request.Request(url,headers={'User-Agent':'SkyrimAtlas/0.2 (public API; cached editorial dataset)','Accept':'application/json'})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req,timeout=40) as response:result=json.load(response)
            if 'error' in result:raise ValueError(result['error'])
            break
        except urllib.error.HTTPError as exc:
            if exc.code not in (429,500,502,503,504):raise
            time.sleep(min(30,int(exc.headers.get('Retry-After',4*(attempt+1)))))
    else:raise RuntimeError(url)
    obj={'url':url,'recuperado_utc':datetime.now(timezone.utc).isoformat(),'respuesta':result,
         'sha256_respuesta':hashlib.sha256(json.dumps(result,ensure_ascii=False,sort_keys=True).encode()).hexdigest()}
    temp=path.with_suffix('.tmp');temp.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf-8');temp.replace(path)
    time.sleep(.25)
    return obj

TITLES=[
 'Lore:Dawn Era','Lore:Merethic Era','Lore:First Era','Lore:Second Era','Lore:Third Era','Lore:Fourth Era','Lore:History',
 'Template:Journal Entries','Template:Journal Entries/Doc','Template:Quest Objective','Template:Quest Objective/Doc',
 'Template:Skyrim Quest Stages Notes','Template:Smithing','Template:Smithing/Doc',
 'Skyrim:Alchemy','Skyrim:Atronach Forge','Skyrim:Spider Scrolls','Skyrim:Cooking','Skyrim:Baking',
 'Skyrim:Recipes','Skyrim:Smelting','Skyrim:Tanning','Skyrim:Staff Enchanter',
]

def main():
    pinned=ROOT/'auditoria/manifiesto_fuentes_ampliacion.json'
    if pinned.exists():
        for item in json.loads(pinned.read_text(encoding='utf-8')):
            path=ROOT/item['archivo']
            if not path.exists():raise ValueError('Falta caché suplementaria fijada: '+str(path))
            with path.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
            if actual!=item['sha256']:raise ValueError('Huella suplementaria distinta: '+str(path))
    fetch('uesp','cronologias_y_contratos',{'action':'query','prop':'revisions','rvprop':'ids|timestamp|content','rvslots':'main','titles':'|'.join(TITLES)})
    fetch('uesp','contratos_adicionales',{'action':'query','prop':'revisions','rvprop':'ids|timestamp|content','rvslots':'main','titles':'Template:Journal Entries/Line|Template:History Entry|Template:History Entry/Doc'})
    print('Fuentes editoriales suplementarias conservadas.')

if __name__=='__main__':main()
