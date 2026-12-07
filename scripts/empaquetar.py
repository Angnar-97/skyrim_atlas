"""Entrega de revisión: tablas y código reproducible, sin caché ni entorno virtual."""
import hashlib
import json
import zipfile
import shutil
from descargar import ROOT

def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    out=ROOT/'data/candidato_kaggle'
    quality=json.loads((out/'resumen_calidad.json').read_text(encoding='utf-8'))
    if not quality['todos_los_controles_correctos']:raise ValueError('Faltan controles correctos')
    raw_manifest=[]
    for p in sorted((ROOT/'data/raw').rglob('*.json')):
        raw_manifest.append({'archivo':str(p.relative_to(ROOT)).replace('\\','/'),'bytes':p.stat().st_size,'sha256':digest(p)})
    (ROOT/'auditoria/manifiesto_fuentes.json').write_text(json.dumps(raw_manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'manifiesto_fuentes.json').write_text(json.dumps(raw_manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    extra_manifest=[{'archivo':str(p.relative_to(ROOT)).replace('\\','/'),'bytes':p.stat().st_size,'sha256':digest(p)} for p in sorted((ROOT/'data/raw_ampliacion/v0.2.0').rglob('*.json'))]
    (ROOT/'auditoria/manifiesto_fuentes_ampliacion.json').write_text(json.dumps(extra_manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'manifiesto_fuentes_ampliacion.json').write_text(json.dumps(extra_manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    manifest=[{'archivo':str(p.relative_to(out)).replace('\\','/'),'bytes':p.stat().st_size,'sha256':digest(p)} for p in sorted(out.rglob('*')) if p.is_file() and p.name!='manifiesto.json']
    (out/'manifiesto.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    dist=ROOT/'dist';dist.mkdir(exist_ok=True)
    version=quality['version']
    path=dist/f'atlas_skyrim_v{version}_revision.zip'
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(out.rglob('*')):
            if p.is_file():z.write(p,str(p.relative_to(out)))
        for folder in ['scripts','tests']:
            for p in sorted((ROOT/folder).glob('*.py')):z.write(p,'reproducir/'+str(p.relative_to(ROOT)))
        z.write(ROOT/'requirements.txt','reproducir/requirements.txt')
        z.write(ROOT/'auditoria/manifiesto_fuentes.json','reproducir/auditoria/manifiesto_fuentes.json')
        z.write(ROOT/'auditoria/manifiesto_fuentes_ampliacion.json','reproducir/auditoria/manifiesto_fuentes_ampliacion.json')
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None:raise ValueError('ZIP no íntegro')
    receipt={'archivo':path.name,'bytes':path.stat().st_size,'sha256':digest(path),'publicado':False}
    old=dist/'entrega.json'
    if old.exists():
        prior=json.loads(old.read_text(encoding='utf-8'))
        if prior.get('archivo')=='atlas_skyrim_v0.1.0_revision.zip' and not (dist/'entrega_v0.1.0.json').exists():shutil.copy2(old,dist/'entrega_v0.1.0.json')
    (dist/f'entrega_v{version}.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    (dist/'entrega.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(receipt),flush=True)

if __name__=='__main__':main()
