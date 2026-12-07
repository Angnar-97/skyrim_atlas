"""Tablas MediaWiki con celdas combinadas y coordenadas de procedencia."""
from dataclasses import dataclass
import html
import re
import mwparserfromhell as mw
from modelo import plain,template_name

def texto(value):
    code=mw.parse(str(value))
    for t in list(code.filter_templates()):
        name=template_name(t);replace=None
        if name in {'anchor','he'}:replace=str(t.get(1).value) if t.has(1) else ''
        elif name in {'id','icon','intnote','note','newleft','newline'}:replace=''
        elif name.endswith(' icon'):replace=name.removesuffix(' icon')
        elif name in {'hf','db','dg'}:replace={'hf':'[Hearthfire]','db':'[Dragonborn]','dg':'[Dawnguard]'}[name]
        elif name in {'cc','creation club'}:replace='[Creation Club'+(': '+str(t.get(1).value) if t.has(1) else '')+']'
        if replace is not None:
            try:code.replace(t,replace)
            except ValueError:pass
    for l in list(code.filter_wikilinks()):
        if re.match(r'^(?:File|Archivo|Image|Imagen):',str(l.title),re.I):
            try:code.remove(l)
            except ValueError:pass
    return plain(str(code))

@dataclass
class Cell:
    raw:str
    kind:str
    row:int
    col:int
    rowspan:int=1
    colspan:int=1

@dataclass
class Row:
    number:int
    cells:list
    headers:list
    is_header:bool

def table_rows(table):
    groups=[];initial=[]
    for tag in table.contents.filter_tags(recursive=False):
        kind=str(tag.tag)
        if kind in {'td','th'}:initial.append(tag)
        elif kind=='tr':
            if initial:groups.append(initial);initial=[]
            groups.append([t for t in tag.contents.filter_tags(recursive=False) if str(t.tag) in {'th','td'}])
    if initial:groups.append(initial)
    pending={};headers={};result=[];seen_data=False
    for rownum,tags in enumerate(groups,1):
        grid={k[1]:v for k,v in pending.items() if k[0]==rownum};col=0
        # Algunas tablas reutilizan una cabecera rowspan=2 sin segunda fila
        # de cabecera (Bonemold Bolt). La fila completa de datos manda.
        if grid and headers and tags and any(str(t.tag)=='td' for t in tags):
            explicit=0
            for t in tags:
                a=next((str(a.value).strip('"\' ') for a in t.attributes if str(a.name).lower()=='colspan'),'1')
                explicit+=int(a) if a.isdigit() else 1
            width=max(headers)+1
            if explicit>=width and explicit+len(grid)>width:
                grid={j:c for j,c in grid.items() if c.kind!='th'}
        for t in tags:
            while col in grid:col+=1
            attrs={str(a.name).strip().lower():str(a.value).strip('"\' ') for a in t.attributes}
            rs=int(attrs.get('rowspan','1')) if attrs.get('rowspan','1').isdigit() else 1
            cs=int(attrs.get('colspan','1')) if attrs.get('colspan','1').isdigit() else 1
            cell=Cell(str(t.contents).strip(),str(t.tag),rownum,col,max(1,rs),max(1,cs))
            for dr in range(cell.rowspan):
                for dc in range(cell.colspan):
                    if dr==0:grid[col+dc]=cell
                    else:pending[rownum+dr,col+dc]=cell
            col+=cell.colspan
        if not grid:continue
        # UESP utiliza también ! en filas de datos (Atronach Forge).
        isheader=not seen_data and bool(tags) and all(str(t.tag)=='th' for t in tags)
        if not isheader:seen_data=True
        if isheader:
            for j,cell in grid.items():
                val=texto(cell.raw)
                if val and (not headers.get(j) or headers[j][-1]!=val):headers.setdefault(j,[]).append(val)
        n=max(grid)+1
        result.append(Row(rownum,[grid.get(j) for j in range(n)],[' / '.join(headers.get(j,[])) for j in range(n)],isheader))
    return result

def tables(text):
    return [t for t in mw.parse(text).filter_tags() if str(t.tag)=='table']

def form_ids(value):
    result=[]
    for t in mw.parse(value).filter_templates():
        if template_name(t)=='id' and t.has(1):result.append(str(t.get(1).value).strip())
    return result

def targets(value):
    out=[]
    for l in mw.parse(value).filter_wikilinks():
        target=str(l.title).strip()
        if re.match(r'^(?:File|Archivo|Image|Imagen):',target,re.I):
            m=re.search(r'(?:^|\|)link=([^|]+)',str(l.text or ''))
            if m:out.append((m[1].strip(),m[1].split(':')[-1]))
        elif not re.match(r'^:?(?:Category|Categoría):',target,re.I):out.append((target,texto(l.text or l.title)))
    return list(dict.fromkeys(out))
