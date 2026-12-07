import collections
import html
import re
import mwparserfromhell as mw
from editorial_comun import param,sha
from modelo import key,template_name,plain,norm

def objectives(text):
    result=[]
    for group,t in enumerate((t for t in mw.parse(text).filter_templates() if template_name(t)=='quest objective'),1):
        ps=[str(p.value).strip() for p in t.params if str(p.name).strip().isdigit()]
        for i in range(0,len(ps)-1,2):
            raw=ps[i+1];decoded=html.unescape(raw)
            aliases=re.findall(r'<(?:Alias|Global)\s*=\s*[^>]+>',decoded,re.I)
            safe=decoded
            for a in aliases:safe=safe.replace(a,'⟨'+a[1:-1]+'⟩')
            result.append((ps[i],group,i//2+1,raw,plain(safe),' | '.join(aliases)))
    return result

def parse_journal(t,default_name,default_id):
    ps=[str(p.value).strip() for p in t.params if str(p.name).strip().isdigit()]
    missing_count=(-len(ps))%3
    ps+=['']*missing_count
    blocks=[{'name':param(t,'name',default_name),'id':param(t,'id',default_id),'rows':[],'missing':[]}]
    last=None;variant=0;group=0
    for i in range(0,len(ps),3):
        stage,flag,body=ps[i:i+3]
        if stage=='!':
            blocks.append({'name':flag or param(t,'name',default_name),'id':body,'rows':[],'missing':[]});last=None;variant=0;continue
        if stage=='^':variant+=1
        else:
            m=re.fullmatch(r'(\d+)(?::\d+)?',stage)
            last=int(m[1]) if m else None;variant=1;group+=1
        blocks[-1]['rows'].append({'num':last,'stage':stage,'flag':key(flag).strip('\u200e '),'body':body,'variant':variant,'group':group})
    current=blocks[-1]
    for line in param(t,'missing').splitlines():
        line=line.lstrip('*: ').strip()
        if not line:continue
        m=re.match(r'^([A-Za-z][A-Za-z0-9_]+)\s*:\s*(.*)',line)
        if m:
            code,line=m.groups();current=next((b for b in blocks if key(b['id'])==key(code)),None)
            if current is None:
                current={'name':default_name,'id':code,'rows':[],'missing':[]};blocks.append(current)
        for value in line.split(','):
            v=value.strip().rstrip('.')
            if v:current['missing'].append(v)
    return blocks,missing_count

def build(ctx):
    db=ctx.db;covered=set()
    for (source,title),p in ctx.pages.items():
        if source!='uesp' or p['ns'] not in (134,146) or p['redireccion'] or not re.search(r'\{\{\s*Journal[ _]Entries\b',p['texto'],re.I):continue
        code=mw.parse(p['texto']);temps=code.filter_templates();journals=[t for t in temps if template_name(t)=='journal entries']
        if not journals:continue
        did=ctx.document(p);entity=ctx.selected.get((source,norm(title)));covered.add(entity)
        header=next((t for t in temps if template_name(t)=='quest header'),None)
        default_id=param(header,'id') if header else ''
        if not default_id:
            header_match=re.search(r'\{\{\s*Quest Header\b(.*?)^\}\}',p['texto'],re.S|re.M|re.I)
            id_match=re.search(r'^\|\s*ID\s*=\s*([^\n|]+)',header_match[1],re.M|re.I) if header_match else None
            if id_match:
                default_id=id_match[1].strip()
                ctx.issue('misiones',p,'cabecera_sintaxis_irregular','ID recuperado del parámetro explícito de Quest Header que el analizador no reconoce como plantilla.','Quest Header','resuelto_parametro_explicito')
        num_expected=num_done=0
        for ti,t in enumerate(journals,1):
            blocks,padded=parse_journal(t,title.split(':',1)[-1],default_id)
            if padded:ctx.issue('misiones',p,'parametros_finales_implicitos',f'Se interpretaron {padded} parámetros finales omitidos como vacíos, conforme a la plantilla.','Journal Entries '+str(ti),'resuelto_regla_documentada')
            for bi,b in enumerate(blocks,1):
                if not b['rows'] and not b['missing']:continue
                mid=f'{did}:q{ti}.{bi}'
                db.execute('INSERT INTO misiones_tecnicas VALUES (?,?,?,?,?,?,?,?)',(mid,did,entity,b['id'],b['name'],bi,ti,'Journal Entries'))
                variants=collections.Counter()
                for order,r in enumerate(b['rows'],1):
                    eid=mid+':s'+str(order);flag=r['flag'];body=r['body']
                    vg=mid+(':stage'+str(r['num']) if r['num'] is not None else ':g'+str(r['group']))
                    variants[vg]+=1
                    db.execute('INSERT INTO etapas_mision VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                        (eid,mid,order,r['num'],r['stage'],variants[vg],vg,'numero_desconocido' if r['num'] is None else 'fila_documentada',int(flag in {'fin','yes'}),int(flag=='fail'),int(flag=='restart'),sha(body),len(body),'Journal Entries '+str(ti)+' / bloque '+str(bi)+' / fila '+str(order)))
                    for oi,obj in enumerate(objectives(body),1):db.execute('INSERT INTO objetivos_mision VALUES (?,?,?,?,?,?,?,?)',(eid+':o'+str(oi),eid,*obj))
                    num_expected+=1;num_done+=1
                for order,stage in enumerate(b['missing'],1):
                    if not re.fullmatch(r'\d+',stage):
                        ctx.issue('misiones',p,'etapa_vacia_no_numerica',stage,'missing:'+b['id'])
                        if stage.strip()=='{{huh}}':continue
                    num=int(stage) if stage.isdigit() else None
                    db.execute('INSERT INTO etapas_mision VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                        (mid+':empty'+str(order),mid,len(b['rows'])+order,num,stage,1,mid+':empty'+str(order),'sin_entrada_diario',None,None,None,sha(''),0,'missing / '+b['id']))
                    num_expected+=1;num_done+=1
                if not b['id']:ctx.issue('misiones',p,'codigo_mision_no_declarado','El bloque no especifica ID y no hay ID heredable inequívoco.',mid)
        ctx.coverage('misiones',p,'filas_y_etapas_vacias',num_expected,num_done,'Los números no implican orden, transición ni desenlace canónico. El diario completo se identifica por huella y revisión.')
    for eid,title,source in db.execute("SELECT e.entidad_id,e.titulo,e.fuente_id FROM entidades e WHERE EXISTS (SELECT 1 FROM conceptos c WHERE c.entidad_id=e.entidad_id AND c.concepto='mision')"):
        if source=='uesp' and eid not in covered:
            p=ctx.pages[source,title]
            ctx.coverage('misiones',p,'disponibilidad_tabla_etapas',0,0,'Sin plantilla Journal Entries en la revisión de esta página; puede ser índice o misión sin tabla publicada.')
            ctx.issue('misiones',p,'sin_tabla_de_etapas','La página clasificada como misión no publica una tabla Journal Entries.','Quest Stages')
