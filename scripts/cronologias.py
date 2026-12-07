import re
import mwparserfromhell as mw
from editorial_comun import param,sha
from modelo import key,plain,template_name,links

ERAS=[('DA','Era del Amanecer','Lore:Dawn Era',0,0,'no_lineal'),('ME','Era Merética','Lore:Merethic Era',1,-1,'cuenta_atras'),
      ('1E','Primera Era','Lore:First Era',2,1,'lineal'),('2E','Segunda Era','Lore:Second Era',3,1,'lineal'),
      ('3E','Tercera Era','Lore:Third Era',4,1,'lineal'),('4E','Cuarta Era','Lore:Fourth Era',5,1,'lineal')]

def without_notes(value):
    code=mw.parse(value)
    for node in list(code.filter_templates())+list(code.filter_tags()):
        isref=isinstance(node,mw.nodes.Template) and template_name(node) in {'ref','intnote'}
        isref=isref or isinstance(node,mw.nodes.Tag) and key(node.tag)=='ref'
        if isref:
            try:code.remove(node)
            except ValueError:pass
    return str(code).strip()

def parse_date(value,era):
    text=plain(value).strip().replace('—','-').replace('–','-')
    if era=='DA':return None,None,'no_lineal',''
    text=re.sub(r'^Año\s*','',text,flags=re.I)
    text=re.sub(r'^post-','after ',text,flags=re.I)
    text=re.sub(r'^pre-','before ',text,flags=re.I)
    m=re.match(r'^(?:(c\.?|ca\.?|circa|hacia|aprox\.?|before|after|antes de|despues de|después de)\s*)?(?:(?:[1-4]E|ME|PE|SE|TE|CE)\s*)?(\d{1,4})(?:\s*-\s*(?:(?:[1-4]E|ME|PE|SE|TE|CE)\s*)?(\d{1,4}))?(?!\d)',text,re.I)
    if not m:return None,None,'sin_fecha_numerica',''
    a=int(m[2]);b=int(m[3]) if m[3] else a
    qualifier=key(m[1] or '')
    if qualifier in {'before','antes de'}:return None,a,'limite','antes'
    if qualifier in {'after','despues de'}:return a,None,'limite','despues'
    precision='intervalo' if a!=b else 'anio'
    if qualifier:precision='aproximada_'+precision
    return a,b,precision,''

def spanish_entries(text,era):
    headings=[];items=[];pending=None
    def flush():
        nonlocal pending
        if pending:items.append(pending);pending=None
    for line in text.splitlines():
        h=re.match(r'^(={2,6})\s*(.*?)\s*\1\s*$',line)
        if h:
            flush();level=len(h[1]);label=plain(h[2])
            headings=[x for x in headings if x[0]<level]+[(level,label)]
            continue
        section=' / '.join(x[1] for x in headings)
        if not headings or any(key(x[1]) in {'notas','referencias','vease tambien','apariciones'} for x in headings):continue
        if re.match(r'^\s*(?:\[\[(?:Archivo|File|Categoría|Category):|<!--|\{\{listaref|\[\[[a-z]{2}:)',line):continue
        if line.startswith('*'):
            if not line.startswith('**'):flush()
            if pending:pending[3]+='\n'+line;continue
            stripped=line.lstrip('*').strip();date=headings[-1][1]
            if era in {'3E','4E'}:
                m=re.match(r"\s*(?:'''|\[\[)?(?:Año\s*)?(?:[1-4]E\s*)?(?:c\.?\s*)?\d",stripped,re.I)
                if m:
                    first=plain(stripped)
                    date=re.split(r'\s[-–—:]\s',first,maxsplit=1)[0]
            pending=[date,section,'',stripped,'lista_cronologica']
        elif era in {'DA','ME'} and line.strip():
            if pending:pending[3]+='\n'+line
            else:pending=[headings[-1][1],section,headings[-1][1],line.strip(),'pasaje_cronologico']
        elif pending and line.strip():pending[3]+='\n'+line
        elif not line.strip():flush()
    flush();return items

def build(ctx):
    db=ctx.db
    for era,es,en,order,direction,typ in ERAS:
        db.execute('INSERT INTO eras VALUES (?,?,?,?,?)',(era,es,order,direction,typ))
        for source,title in [('fandom_es',es),('uesp',en)]:
            p=ctx.pages[source,title];did=ctx.document(p);entries=[]
            if source=='uesp':
                history=[t for t in mw.parse(p['texto']).filter_templates() if template_name(t)=='history entry'];cursor=0
                for t in history:
                    start=p['texto'].find(str(t),cursor);end=start+len(str(t));cursor=end
                    date=param(t,'year',param(t,1));label=param(t,'title',param(t,2));body=param(t,'event',param(t,3))
                    # Algunas entradas cierran la plantilla antes de sus viñetas.
                    tail=re.split(r'\{\{\s*History Entry|^={2,6}',p['texto'][end:],maxsplit=1,flags=re.M|re.I)[0]
                    if tail.lstrip().startswith('*'):body+='\n'+tail.strip()
                    minor=param(t,'minoradd')
                    if minor:body+='\n'+minor
                    entries.append((date,date,label,body,'entrada_history_entry',param(t,'day')))
            else:entries=[(*r,'') for r in spanish_entries(p['texto'],era)]
            for i,(date,section,label,body,unit,day) in enumerate(entries,1):
                cleaned_date=without_notes(date)
                a,b,precision,limit=parse_date(cleaned_date,era);eid=f'{did}:cr{i}'
                refs=ctx.reference_rows(p,date+'\n'+label+'\n'+body)
                uol=any(r[0]=='UOL' for r in db.execute('SELECT grupo FROM referencias_editoriales WHERE referencia_id IN ('+','.join('?'*len(refs))+')',refs)) if refs else False
                # Exporta metadatos y vínculos. La narración se identifica por huella,
                # no se incorpora como un corpus de prosa de las wikis.
                caption=plain(without_notes(label))
                if not caption and source=='uesp' and precision in {'no_lineal','sin_fecha_numerica'}:caption=plain(cleaned_date)
                if not caption:
                    names=list(dict.fromkeys(lab for _,lab,_ in links(body)))[:8]
                    caption='Referencias: '+', '.join(names) if names else section
                db.execute('INSERT INTO cronologia_entradas VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                    (eid,did,era,i,plain(without_notes(section)),cleaned_date,a,b,precision,limit,day,caption,sha(body),len(body),unit,int(uol),'metadatos_y_vinculos_con_procedencia'))
                db.executemany('INSERT INTO cronologia_referencias VALUES (?,?)',[(eid,r) for r in refs])
                for target,_,_ in links(without_notes(date+'\n'+label+'\n'+body)):
                    _,_,dest,status=ctx.resolve(source,target,title)
                    db.execute('INSERT OR IGNORE INTO cronologia_vinculos VALUES (?,?,?,?)',(eid,target,dest,status))
            ctx.coverage('cronologia',p,'entradas_de_cronologia',len(entries),len(entries),'Unidad documental, puede agrupar varios sucesos. No se fusionan relatos entre wikis.')
    # Discrepancias identificadas leyendo las dos fuentes, conservadas sin corrección inventada.
    ctx.issue('cronologia',ctx.pages['fandom_es','Primera Era'],'fecha_discrepante','La fundación de la dinastía Camoran aparece bajo el año 1 en esta fuente y bajo 1E 0 en UESP. Se conservan ambos registros.','1','contrastado_sin_resolver')
    ctx.issue('cronologia',ctx.pages['fandom_es','Segunda Era'],'computo_era_discrepante','La introducción española declara 896 años; UESP declara 895. Revisar la convención calendárica antes de construir una escala continua.','introduccion','contrastado_sin_resolver')
