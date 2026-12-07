import sys
import unittest
import sqlite3
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import mwparserfromhell as mw
from modelo import classify, categories, game_contexts, links, numeric, plain, redirect, infobox_type
from construir import make_resolver, ref_nodes
from conciliar import construir_correspondencias

class ModeloTest(unittest.TestCase):
    def classify(self,title,text):
        return classify(title,text,'fandom_es',mw.parse(text).filter_templates(),categories(text))

    def test_lore_no_es_juego_por_mencion(self):
        self.assertEqual(self.classify('Alduin','Aparece en {{Skyrim}}. [[Categoría:Lore: Personajes]]')[0],'lore')
        self.assertEqual(self.classify('Persona (Online)','Se menciona {{Skyrim}}. [[Categoría:Online: Personajes]]')[0],'excluido')

    def test_fichas_y_libros(self):
        self.assertEqual(self.classify('Balgruuf','{{Personaje Skyrim|raza=Nórdico}}')[0],'juego')
        self.assertEqual(self.classify('Libro','{{Libro|skyrim/id=00012345|online/id=123}}')[0],'juego')
        self.assertEqual(self.classify('Arma','{{Dragonborn/Arma|peso=3}}')[0],'juego')

    def test_menciones_no_marcan_expansiones(self):
        text='{{NPC Summary|race=Nord}} Puede aparecer en {{DB}} y conocer a {{CC|Example}}'
        self.assertEqual(game_contexts('Skyrim:Example',text,'uesp',mw.parse(text).filter_templates(),[]),{})
        text='{{Mod Header|Dawnguard}}{{NPC Summary|race=Nord}}'
        self.assertEqual(game_contexts('Skyrim:Example',text,'uesp',mw.parse(text).filter_templates(),[]),{'Dawnguard':'Mod Header:Dawnguard'})

    def test_rangos_y_formulas_no_se_convierten(self):
        for v in ['10-30','PC×1.5 (10-30)','{{hover|formula|30}}','50%','Desconocido']:
            self.assertIsNone(numeric(v))
        self.assertEqual(numeric('0.5'),0.5)
        self.assertEqual(numeric('0'),0)

    def test_notas_no_son_relaciones_del_atributo(self):
        v='[[Nord]]<ref>[[Libro]]</ref>{{ref|[[Otra obra]]}}'
        self.assertEqual([x[0] for x in links(v)],['Nord'])

    def test_plantillas_desconocidas_visibles(self):
        self.assertIn('⟦hover',plain('{{hover|fórmula|12-45}}'))
        self.assertEqual(plain('[[Skyrim:Nord|Nord]]<ref>Nota</ref>'),'Nord')

    def test_redirecciones_anclas_y_alias(self):
        pages={('uesp','Dragonborn:Example'):{'redireccion':'SR:Example#Stage'},('uesp','Skyrim:Example'):{'redireccion':''}}
        resolve=make_resolver(pages,{('uesp','Skyrim:Example'):'uesp:1'},{'sr':'Skyrim'})
        self.assertEqual(resolve('uesp','Dragonborn:Example','Skyrim:Origin'),('Skyrim:Example','Stage','uesp:1','resuelto_redireccion'))
        self.assertIsNone(resolve('uesp','Example','Skyrim:Origin')[2])
        self.assertEqual(redirect('#REDIRECCIÓN [[Alduin (Skyrim)]]'),'Alduin (Skyrim)')

    def test_ciclos_no_se_resuelven(self):
        resolve=make_resolver({('fandom_es','A'):{'redireccion':'B'},('fandom_es','B'):{'redireccion':'A'}},{},{})
        self.assertEqual(resolve('fandom_es','A','C')[3],'ciclo_redireccion')

    def test_notas_nombradas(self):
        refs=list(ref_nodes(mw.parse('<ref name="a">[[Libro]]</ref><ref name="a"/>')))
        self.assertEqual([(x[1],x[3]) for x in refs],[('a','[[Libro]]'),('a','')])

    def test_fichas_anidadas(self):
        code=mw.parse('{{NPC Summary Multi|{{NPC Summary|baseid=00000001}}{{NPC Summary|baseid=00000002}}}}')
        boxes=[t for t in code.filter_templates() if infobox_type(str(t.name),'uesp')]
        self.assertEqual(len(boxes),2)

    def test_correspondencias_respetan_ficha_en_pagina_colectiva(self):
        db=sqlite3.connect(':memory:')
        db.executescript('CREATE TABLE entidades(entidad_id TEXT, fuente_id TEXT,ambito TEXT); CREATE TABLE fichas(ficha_id TEXT); CREATE TABLE atributos(entidad_id TEXT,ficha_id TEXT,atributo_id TEXT,campo_normalizado TEXT,contexto_campo TEXT,valor_texto TEXT,orden INTEGER);')
        db.executemany('INSERT INTO entidades VALUES (?,?,?)',[('es1','fandom_es','juego'),('en1','uesp','juego')])
        db.executemany('INSERT INTO atributos VALUES (?,?,?,?,?,?,?)',[('es1','esf1','esa1','id_juego','','00000001',1),('en1','enf1','ena1','id_juego','','00000001',1),('en1','enf2','ena2','id_juego','','00000002',1)])
        construir_correspondencias(db)
        self.assertEqual(db.execute('SELECT ficha_es_id,ficha_uesp_id FROM correspondencias').fetchall(),[('esf1','enf1')])
        db.execute("INSERT INTO atributos VALUES ('en1','enf3','ena3','id_juego','','00000001',1)")
        construir_correspondencias(db)
        self.assertEqual(db.execute('SELECT count(*) FROM correspondencias').fetchone()[0],0)

if __name__=='__main__': unittest.main()
