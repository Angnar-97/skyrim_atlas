"""Controles de cobertura y semántica de la ampliación, además de su integridad."""
import collections
import itertools
import re
import mwparserfromhell as mw
from editorial_comun import load_pages,sha,param
from modelo import template_name
from preparar_entrega import COMMON
from diccionario_editorial import FIELDS

def validate(db,check):
    pages=load_pages();errors=[]
    for row in db.execute('SELECT * FROM documentos_editoriales'):
        p=pages.get((row['fuente_id'],row['titulo']))
        if not p or row['revision_id']!=p['revision'] or row['sha256_wikitext']!=sha(p['texto']):errors.append(row['documento_id'])
    check('editorial_procedencia_de_todos_los_documentos',not errors,errors[:10])
    errors=[];expected_journal_rows=0;expected_templates=0;expected_missing=0
    for (source,title),p in pages.items():
        if source!='uesp' or p['ns'] not in (134,146) or p['redireccion'] or not re.search(r'\{\{\s*Journal[ _]Entries\b',p['texto'],re.I):continue
        journals=[t for t in mw.parse(p['texto']).filter_templates() if template_name(t)=='journal entries']
        for t in journals:
            expected_templates+=1
            ps=[str(v.value).strip() for v in t.params if str(v.name).strip().isdigit()]
            expected_journal_rows+=(len(ps)+2)//3-sum(x=='!' for x in ps[::3])
            # Las etiquetas de misión pueden contener dígitos; sólo se cuentan
            # números aislados después de retirar el prefijo de cada línea.
            missing=param(t,'missing')
            for line in missing.splitlines():
                line=re.sub(r'^\s*[A-Za-z][A-Za-z0-9_]+\s*:\s*','',line.lstrip('*: '))
                expected_missing+=sum(v.strip().rstrip('.').isdigit() for v in line.split(','))
        actual=db.execute('SELECT count(DISTINCT plantilla_posicion) FROM misiones_tecnicas m JOIN documentos_editoriales d USING(documento_id) WHERE d.fuente_id=? AND d.titulo=?',(source,title)).fetchone()[0]
        if actual!=len(journals):errors.append((title,len(journals),actual))
    actual=db.execute("SELECT count(*) FROM etapas_mision WHERE estado_entrada<>'sin_entrada_diario'").fetchone()[0]
    check('todas_las_plantillas_de_etapas_y_sus_filas',not errors and actual==expected_journal_rows,{'plantillas':expected_templates,'filas_esperadas':expected_journal_rows,'filas':actual,'errores':errors})
    actual_missing=db.execute("SELECT count(*) FROM etapas_mision WHERE estado_entrada='sin_entrada_diario'").fetchone()[0]
    check('etapas_vacias_son_numeros_declarados',actual_missing==expected_missing,{'fuente':expected_missing,'tabla':actual_missing})
    check('etapas_vacias_no_inventan_flags',db.execute("SELECT count(*) FROM etapas_mision WHERE estado_entrada='sin_entrada_diario' AND (finaliza IS NOT NULL OR falla IS NOT NULL OR reinicia IS NOT NULL)").fetchone()[0]==0)
    probe=db.execute("SELECT count(*),count(DISTINCT grupo_variantes) FROM etapas_mision e JOIN misiones_tecnicas m USING(mision_tecnica_id) WHERE codigo_mision='MQ102' AND numero_etapa=10 AND estado_entrada='fila_documentada'").fetchone()
    check('MQ102_conserva_dos_variantes_etapa_10',tuple(probe)==(2,1),list(probe))
    probe=db.execute("SELECT count(*) FROM objetivos_mision WHERE alias_dinamicos<>'' AND instr(texto_legible,'⟨')>0").fetchone()[0]
    check('objetivos_conservan_alias_dinamicos',probe>0,probe)
    errors=[]
    for era,title in [('DA','Lore:Dawn Era'),('ME','Lore:Merethic Era'),('1E','Lore:First Era'),('2E','Lore:Second Era'),('3E','Lore:Third Era'),('4E','Lore:Fourth Era')]:
        n=sum(template_name(t)=='history entry' for t in mw.parse(pages['uesp',title]['texto']).filter_templates())
        actual=db.execute("SELECT count(*) FROM cronologia_entradas c JOIN documentos_editoriales d USING(documento_id) WHERE d.fuente_id='uesp' AND c.era_id=?",(era,)).fetchone()[0]
        if actual!=n:errors.append((title,n,actual))
    check('cronologias_uesp_cubren_todas_las_history_entry',not errors,errors)
    check('amanecer_no_recibe_anios_lineales',db.execute("SELECT count(*) FROM cronologia_entradas WHERE era_id='DA' AND (anio_inicial IS NOT NULL OR anio_final IS NOT NULL)").fetchone()[0]==0)
    check('notas_UOL_conservadas_y_marcadas',db.execute("SELECT count(*) FROM cronologia_entradas WHERE fuente_no_oficial=1").fetchone()[0]>0)
    check('todas_las_filas_de_fabricacion_tienen_tratamiento',db.execute('SELECT sum(filas_candidatas) FROM tablas_fabricacion').fetchone()[0]==db.execute('SELECT count(*) FROM filas_fabricacion').fetchone()[0])
    check('ningun_total_se_publica_como_receta',db.execute("SELECT count(*) FROM recetas WHERE lower(resultado) LIKE 'total%' OR resultado='Name (ID)'").fetchone()[0]==0)
    apple={r[0]:r[1] for r in db.execute("SELECT c.nombre,c.cantidad FROM recetas r JOIN receta_componentes c USING(receta_id) WHERE r.sistema='horneado' AND r.resultado='Apple Pie'")}
    check('apple_pie_seis_ingredientes_y_dos_manzanas_de_cada',len(apple)==6 and apple.get('Green Apple')==2 and apple.get('Red Apple')==2,apple)
    smith=dict(db.execute("SELECT resultado,cantidad_resultado FROM recetas WHERE sistema='herreria' AND resultado IN ('Iron Arrow','Gold Ring','Silver Ring','Nails','Hinge')"))
    check('lotes_flechas_anillos_clavos_bisagras',smith=={'Iron Arrow':24,'Gold Ring':2,'Silver Ring':2,'Nails':10,'Hinge':2},smith)
    atr=list(db.execute("SELECT c.nombre,c.funcion FROM recetas r JOIN receta_componentes c USING(receta_id) WHERE r.sistema='forja_atronach' AND r.resultado='Daedra Heart'"))
    check('piedra_sigilo_es_requisito_no_consumido',set(map(tuple,atr))=={('Human Heart','consumido'),('Black Soul Gem','consumido'),('Sigil Stone','requisito_no_consumido')},list(map(list,atr)))
    meat=db.execute("SELECT count(*),count(DISTINCT grupo_requerido) FROM receta_componentes c JOIN recetas r USING(receta_id) WHERE r.sistema='forja_atronach' AND r.resultado='Dremora' AND c.nombre IN ('Dog Meat','Mammoth Snout','Horse Meat','Horker Meat','Leg of Goat')").fetchone()
    check('dremora_dos_grupos_independientes_de_cinco_carnes',tuple(meat)==(10,2),list(meat))
    check('recetas_escritas_erroneas_no_se_corrigen_en_silencio',db.execute("SELECT count(*) FROM recetas WHERE estado='erronea_segun_fuente'").fetchone()[0]==2)
    # Verificación independiente mediante conjuntos, sin usar máscaras de bits.
    effects=collections.defaultdict(set);sets=collections.defaultdict(set)
    for i,e in db.execute('SELECT ingrediente_id,efecto_id FROM ingrediente_efectos'):effects[i].add(e)
    for s,e in db.execute('SELECT conjunto_id,efecto_id FROM conjunto_efectos'):sets[s].add(e)
    expected_pairs=expected_triples=0;ids=sorted(effects)
    for a,b in itertools.combinations(ids,2):expected_pairs+=bool(effects[a]&effects[b])
    for a,b,c in itertools.combinations(ids,3):expected_triples+=bool((effects[a]&effects[b])|(effects[a]&effects[c])|(effects[b]&effects[c]))
    errors=[];pairs=triples=0
    for cid,a,b,c,sid,flag in db.execute('SELECT * FROM combinaciones_alquimia'):
        es=effects[a]&effects[b]
        if c:
            es|=(effects[a]&effects[c])|(effects[b]&effects[c]);triples+=1
            pf=int(es in [effects[a]&effects[b],effects[a]&effects[c],effects[b]&effects[c]])
            if not a<b<c or flag!=pf:errors.append(cid)
        else:
            pairs+=1
            if not a<b or flag is not None:errors.append(cid)
        if not es or es!=sets[sid]:errors.append(cid)
    unique=db.execute('SELECT count(*) FROM (SELECT ingrediente_1,ingrediente_2,ingrediente_3 FROM combinaciones_alquimia GROUP BY 1,2,3)').fetchone()[0]
    check('alquimia_todos_los_conjuntos_y_conteo_exhaustivo',not errors and unique==pairs+triples and pairs==expected_pairs and triples==expected_triples,{'parejas':pairs,'trios':triples,'errores':errors[:10]})
    missing=[];known={**COMMON,**FIELDS}
    for name, in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"):
        missing.extend(name+'.'+r[1] for r in db.execute('PRAGMA table_info('+name+')') if r[1] not in known)
    check('diccionario_define_todos_los_campos_de_tablas',not missing,missing)
