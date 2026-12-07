import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import mwparserfromhell as mw
from tablas_wiki import tables,table_rows,texto
from recetas import amount,alternatives,split_materials
from cronologias import parse_date,without_notes
from etapas_misiones import parse_journal,objectives
from alquimia import shared
from editorial_comun import ref_nodes

class EditorialTests(unittest.TestCase):
    def test_rowspan_groups_ingredients(self):
        raw='''{|\n! Input !! Output\n|-\n| A || rowspan=2| Soup\n|-\n| B\n|}'''
        rows=table_rows(tables(raw)[0])
        self.assertIs(rows[1].cells[1],rows[2].cells[1])
        self.assertEqual(texto(rows[2].cells[0].raw),'B')

    def test_th_data_are_not_headers(self):
        raw='''{|\n! Priority !! Result\n|-\n! 1 !! A\n|-\n! 2 !! B\n|}'''
        # A pure-th table needs a td to distinguish its initial heading block;
        # mixed UESP rows establish the data boundary before later pure-th rows.
        raw=raw.replace('! 1 !! A','! 1 || A\n| data')
        rows=table_rows(tables(raw)[0]);self.assertFalse(rows[-1].is_header)

    def test_amount_and_alternatives(self):
        self.assertEqual(amount('[[Skyrim:Green Apple|Green Apple]] &times; 2'),(2.0,'explicita'))
        self.assertEqual(amount('[[Skyrim:Green Apple|Green Apple]]'),(None,'no_declarada'))
        self.assertEqual(len(alternatives("[[Skyrim:Ruby|Ruby]] ''or''<br/>[[Skyrim:Flawless Ruby|Flawless Ruby]]")),2)
        self.assertEqual(len(split_materials('[[Skyrim:X|X, Y]], 2 Nails + [[Skyrim:Salt|Salt]]')),3)

    def test_dates_do_not_share_a_calendar(self):
        self.assertEqual(parse_date('ME 2500','ME'),(2500,2500,'anio',''))
        self.assertEqual(parse_date('Creation','DA'),(None,None,'no_lineal',''))
        self.assertEqual(parse_date('ca. 2E 582','2E'),(582,582,'aproximada_anio',''))
        self.assertEqual(parse_date('1E 200–1E 240','1E'),(200,240,'intervalo',''))
        self.assertEqual(parse_date('post-1E 2484','1E'),(2484,None,'limite','despues'))

    def test_non_official_reference_group(self):
        ref=list(ref_nodes(mw.parse('{{ref|name=dev|group=UOL|Developer text}}')))[0]
        self.assertEqual(ref[2],'UOL')
        self.assertEqual(without_notes('2E 582 {{ref|group=UOL|Text}}'),'2E 582')

    def test_stage_variants_and_secondary_quest(self):
        t=mw.parse('{{Journal Entries|10:2||A|^||B|100|fin|Done|!|Auxiliary|ID2|20|fail|Failed|missing=ID1: 0, 5\nID2: 1, 2}}').filter_templates()[0]
        b,pad=parse_journal(t,'Main','ID1')
        self.assertEqual(pad,0)
        self.assertEqual([r['num'] for r in b[0]['rows']],[10,10,100])
        self.assertEqual(b[0]['missing'],['0','5'])
        self.assertEqual(b[1]['id'],'ID2')
        self.assertEqual(b[1]['rows'][0]['flag'],'fail')

    def test_quest_objective_aliases_and_or(self):
        rows=objectives('{{Quest Objective|10|Talk to <Alias&#61;Friend>|20|Return to the city}}')
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0][-1],'<Alias=Friend>')
        self.assertIn('⟨Alias=Friend⟩',rows[0][-2])
        self.assertEqual(rows[1][1:3],(1,2))

    def test_three_ingredient_effect_rule(self):
        # One effect for AB, another for AC; no effect need occur in all three.
        self.assertEqual(shared(0b11,0b01,0b10),0b11)
        self.assertEqual(shared(1,2,4),0)

if __name__=='__main__':unittest.main()
