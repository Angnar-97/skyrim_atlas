"""Normalización conservadora: una página es un registro, no una persona única."""
import html
import re
import unicodedata
from urllib.parse import unquote
import mwparserfromhell as mw

def key(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', str(value).strip().casefold()) if not unicodedata.combining(c))

def norm(value):
    value = html.unescape(unquote(str(value))).replace('_', ' ').strip().lstrip(':')
    value = re.sub(r'\s+', ' ', value)
    return value[:1].upper() + value[1:]

def template_name(t):
    return key(re.sub(r'^(?:Template|Plantilla):', '', str(t.name).strip(), flags=re.I))

def plain(value):
    code = mw.parse(str(value))
    for node in list(code.filter_comments()):
        try: code.remove(node)
        except ValueError: pass
    for node in list(code.filter_tags()):
        if key(node.tag) in ('ref', 'gallery'):
            try: code.remove(node)
            except ValueError: pass
    # Las plantillas desconocidas siguen visibles, no se borran silenciosamente.
    for node in list(code.filter_templates(recursive=False)):
        token = str(node)
        code.replace(node, '⟦' + token[2:-2] + '⟧')
    value = str(code).replace('<br>', '; ').replace('<br/>', '; ').replace('<br />', '; ')
    value = mw.parse(value).strip_code(normalize=True, collapse=True)
    return re.sub(r'\s+', ' ', html.unescape(value)).strip()

def categories(text):
    return sorted(set(norm(x) for x in re.findall(r'\[\[(?:Categoría|Category):([^\]|]+)', text, re.I)))

def redirect(text):
    m = re.match(r'\s*#(?:REDIRECT|REDIRECCI[ÓO]N)\s*:?\s*\[\[([^\]|]+)', text, re.I)
    return norm(m[1]) if m else ''

UESP_TYPES = {
    'npc summary': 'personaje', 'creature summary': 'criatura', 'place summary': 'lugar',
    'city summary': 'lugar', 'store summary': 'lugar', 'inn summary': 'lugar',
    'quest header': 'mision', 'game book': 'libro', 'game book compilation': 'libro',
    'book summary': 'libro', 'ingredient summary': 'ingrediente', 'artifact summary': 'objeto',
    'weapon summary': 'arma', 'armor summary': 'armadura', 'clothing summary': 'vestimenta',
    'item summary': 'objeto', 'spell summary': 'magia', 'shout summary': 'grito',
    'power summary': 'magia', 'effect summary': 'magia', 'faction summary': 'faccion',
    'gameinfo': 'obra', 'content summary': 'obra', 'race summary': 'raza',
    'factions': 'faccion', 'faction header': 'faccion', 'item data': 'objeto',
    'skills summary': 'habilidad', 'real book summary': 'obra',
}
ES_TYPES = [('personaje', 'personaje'), ('criatura', 'criatura'), ('lugares', 'lugar'),
            ('ciudad', 'lugar'), ('provincia', 'lugar'), ('region', 'lugar'), ('comarca', 'lugar'),
            ('mision', 'mision'), ('libro', 'libro'), ('ingrediente', 'ingrediente'),
            ('armadura', 'armadura'), ('arma', 'arma'), ('joyeria', 'objeto'),
            ('objeto', 'objeto'), ('artefacto', 'objeto'), ('ropa', 'vestimenta'),
            ('hechizo', 'magia'), ('grito', 'grito'), ('poder', 'magia'), ('efecto', 'magia'),
            ('faccion', 'faccion'), ('organizacion', 'faccion'), ('deidad', 'deidad'),
            ('raza', 'raza'), ('conflicto', 'acontecimiento'), ('batalla', 'acontecimiento'),
            ('guerra', 'acontecimiento'), ('videojuego', 'obra')]

def infobox_type(name, source, known_es=None):
    name = key(name)
    if source == 'uesp': return UESP_TYPES.get(name)
    if known_es is not None and name not in known_es: return None
    if name.endswith('/arma'): return 'arma'
    if name.startswith('infobox '): name=name.removeprefix('infobox ')
    if name == 'lugar': return 'lugar'
    if name == 'juego': return 'obra'
    if name in {'principe daedrico'}: return 'deidad'
    if name in {'emperador'}: return 'personaje'
    if name.startswith(('insecto','enemigo')): return 'criatura'
    if name.startswith(('comida','pergamino','pociones')): return 'objeto'
    if name in {'libro negro','libronegro','resumen de libro'}: return 'libro'
    for prefix, concept in ES_TYPES:
        if name.startswith(prefix): return concept
    return 'sin_clasificar' if known_es and name in known_es else None

def classify(title, text, source, templates, cats):
    names = [template_name(t) for t in templates]
    if redirect(text): return 'redireccion', 'redireccion'
    if any(n in {'desambiguacion', 'disambig', 'disambiguation', 'disambig page'} for n in names) or '(desambiguación)' in title:
        return 'excluido', 'desambiguacion'
    if source == 'uesp':
        if title.startswith(('Skyrim:', 'Dragonborn:')): return 'juego', 'espacio_de_nombres_uesp'
        return 'excluido', 'fuera_de_alcance'
    relevant = re.compile(r'(?:skyrim|dawnguard|hearthfire|dragonborn|creation club|anniversary)', re.I)
    if relevant.search(title) and (re.search(r'\([^)]*(?:Skyrim|Dawnguard|Hearthfire|Dragonborn|Creation Club|Anniversary)[^)]*\)', title, re.I)
        or title.startswith('The Elder Scrolls V:')):
        return 'juego', 'titulo_del_juego_o_expansion'
    for c in cats:
        if re.match(r'^(Skyrim|Dawnguard|Hearthfire|Dragonborn|Creation Club|Anniversary)(:|$)', c, re.I):
            return 'juego', 'categoria:' + c
    for t in templates:
        name = template_name(t)
        if relevant.search(name) and infobox_type(name, source):
            return 'juego', 'ficha:' + str(t.name).strip()
        if name == 'libro' and any(key(p.name).startswith(('skyrim/', 'dragonborn/', 'dawnguard/', 'hearthfire/')) for p in t.params):
            return 'juego', 'metadatos_libro_skyrim'
    lore_cats = {'Lore','Razas','Deidades','Línea temporal','Eras','Cosmología','Religión','Panteones'}
    if title in {'Lore', 'Cronología'} or any(c in lore_cats or c.startswith('Lore:') for c in cats):
        return 'lore', 'categoria_o_portal_lore'
    return 'excluido', 'sin_marca_de_skyrim_o_lore'

def game_contexts(title, text, source, templates, cats):
    """Marcas de la propia entrada; una mención incidental no implica pertenencia."""
    found = {}
    games = {'skyrim':'Skyrim', 'dawnguard':'Dawnguard', 'hearthfire':'Hearthfire',
             'dragonborn':'Dragonborn', 'creation club':'Creation Club', 'anniversary':'Anniversary Edition'}
    for low, game in games.items():
        if re.search(r'\([^)]*' + re.escape(game) + r'[^)]*\)', title, re.I): found[game] = 'sufijo_titulo'
        for c in cats:
            ck = key(c)
            if ck.startswith(low + ':') or ck == low or (source == 'uesp' and ck.startswith('skyrim-' + low)):
                found[game] = 'categoria:' + c
        for t in templates:
            name = template_name(t)
            if source == 'fandom_es' and low in name and infobox_type(name, source): found[game] = 'ficha:' + str(t.name).strip()
            if name == 'libro' and any(key(p.name).startswith(low + '/') for p in t.params): found[game] = 'campo_libro'
            if source == 'uesp' and name in ('mod header', 'cc header'):
                arg = str(t.get(1).value).strip() if t.has(1) else ''
                if name == 'cc header': found['Creation Club'] = 'CC Header:' + arg
                elif key(arg) == low: found[game] = 'Mod Header:' + arg
    # El espacio Skyrim de UESP engloba DLC y Creation Club: no significa juego base.
    if source == 'uesp' and title.startswith('Dragonborn:'): found['Dragonborn'] = 'espacio_dragonborn'
    return found

FIELD_MAP = {
 'raza':'raza','race':'raza','genero':'genero','gender':'genero','nivel':'nivel','level':'nivel',
 'salud':'salud','health':'salud','magia':'magia','magicka':'magia','aguante':'aguante','stamina':'aguante',
 'esencial':'esencial','essential':'esencial','base id':'base_id','baseid':'base_id','refid':'ref_id',
 'id':'id_juego','valor':'valor','value':'valor','peso':'peso','weight':'peso','damage':'dano','dano':'dano',
 'armor':'armadura','armadura':'armadura','author':'autor','autor':'autor',
 'city':'ciudad','ciudad':'ciudad','loc':'localizacion','localizacion':'localizacion','ubicacion':'localizacion',
 'region':'region','provincia':'provincia','faction':'faccion','faccion':'faccion','clase':'clase','class':'clase',
 'tipo':'tipo','type':'tipo','prev':'anterior','anterior':'anterior','next':'siguiente','siguiente':'siguiente',
 'giver':'otorgante','jefe':'otorgante','reward':'recompensa','recompensa':'recompensa','requisito':'requisito',
 'prereq':'requisito','locationcode':'codigo_localizacion','school':'escuela','escuela':'escuela',
 'eff1':'efecto_1','eff2':'efecto_2','eff3':'efecto_3','eff4':'efecto_4','efecto1':'efecto_1',
 'efecto2':'efecto_2','efecto3':'efecto_3','efecto4':'efecto_4','habilidad':'habilidad',
 'skill':'habilidad','cost':'coste','coste':'coste','charge':'cargas','cargas':'cargas',
}
MEDIA_FIELD = re.compile(r'^(?:imagen|image|icon|sonido|sound|audio|video|mapa|mapimage|boxart|imgdesc|caption|width|height|color|tamaño|tamano|logo|sumimg)', re.I)

def canonical_field(name):
    return FIELD_MAP.get(key(name), key(name).replace(' ', '_'))

def links(value):
    code=mw.parse(str(value))
    for node in list(code.filter_tags()):
        if key(node.tag)=='ref':
            try: code.remove(node)
            except ValueError: pass
    for node in list(code.filter_templates()):
        if template_name(node)=='ref':
            try: code.remove(node)
            except ValueError: pass
    for link in code.filter_wikilinks():
        target = str(link.title).strip()
        if re.match(r'^:?(?:File|Archivo|Imagen|Image|Categoría|Category):', target, re.I): continue
        yield target, plain(link.text if link.text is not None else link.title), 'enlace_wiki'

def numeric(value):
    cleaned = plain(value)
    # No interpreta rangos, niveles escalados, porcentajes ni IDs como cifras.
    if re.fullmatch(r'-?\d+(?:\.\d+)?', cleaned): return float(cleaned)
    return None
