import unittest, tempfile
from dataclasses import asdict
from unittest.mock import Mock
from agora.answer_import import extract_key,parse_document_pages
from agora.questionnaires import extract_questions
from agora.pdf_pages import layout_text
from agora.storage import Storage
from agora.grading import ExamConfig,evaluate
from test_import_documents_rc2 import pdf

class DocumentImportRC3(unittest.TestCase):
    def test_short_title_variants(self):
        for title in ('RESPUESTAS','Simulacro 20','S20 respuestas correctas','Simulacro 20 respuestas correctas','Número Respuesta'):
            with self.subTest(title=title):
                self.assertEqual(extract_key(pdf([[title,'1 A','2 B','3 C']]),'clave.pdf').key,list('ABC'))
    def test_reserves_without_colon(self):
        k=extract_key(pdf([['Respuestas correctas','1 A','2 B','Preguntas de reserva','1 C']]),'clave.pdf')
        self.assertEqual(k.ordinary,tuple('AB'));self.assertEqual(k.reserves,('C',))
    def test_centered_reserve_heading(self):
        k=parse_document_pages(['Respuestas correctas\n                                 1 A\n                                 2 B\n                                 Preguntas de reserva:\n                                 1 C'])
        self.assertEqual(k.ordinary,tuple('AB'));self.assertEqual(k.reserves,('C',))
    def test_split_cells(self):
        k=extract_key(pdf([['Respuestas correctas','1','A','2','C','3','ANULADA']]),'clave.pdf')
        self.assertEqual(k.key,list('ACX'))
    def test_repeated_table_header(self):
        self.assertEqual(extract_key(pdf([['Respuestas correctas','1 A','2 B','PREGUNTA RESPUESTA','3 C']]),'clave.pdf').key,list('ABC'))
    def test_invisible_marks_and_punctuation(self):
        k=parse_document_pages(['Respuestas correctas\n1.\u200d a\n2 – (B)\n3 | C.\n4.- ANULADA'])
        self.assertEqual(k.key,list('ABCX'))
    def test_partial_and_conflicts_rejected(self):
        for pages in (['Respuestas correctas\n1 A\n2'],['Respuestas correctas\n1 A\nC'],['Respuestas correctas\n1 A\n3 C'],['Respuestas correctas\n1 A\n1 B'],['Respuestas correctas\n1 A','3'],['Respuestas correctas\nModelo A\n1 A','Respuestas correctas\nModelo B\n2 B']):
            with self.subTest(pages=pages),self.assertRaises(ValueError):parse_document_pages(pages)
    def test_alternate_question_punctuation(self):
        qs,w=extract_questions('examen.pdf',pdf([['PORTADA'],['1 - Primera pregunta','   A) - Uno','   B) - Dos'],['2.- Segunda pregunta','   A - Tres','   B - Cuatro']]))
        self.assertEqual([q.number for q in qs],['1','2']);self.assertEqual(qs[0].stem,'Primera pregunta');self.assertEqual(qs[0].options,{'A':'Uno','B':'Dos'});self.assertEqual(qs[1].stem,'Segunda pregunta');self.assertEqual(w,[])
    def test_layout_failure_native_fallback(self):
        p=Mock();p.get.return_value=True;p.get_contents.return_value=True;p.extract_text.side_effect=[ValueError('bad font'),'1 A\n2 B']
        self.assertEqual(layout_text(p),'1 A\n2 B')
    def test_layout_empty_native_fallback(self):
        p=Mock();p.get.return_value=True;p.get_contents.return_value=True;p.extract_text.side_effect=['','1 A\n2 B']
        self.assertEqual(layout_text(p),'1 A\n2 B')
    def test_library_archive_and_grading(self):
        data=pdf([['RESPUESTAS','1 A','2 B','3 C','Reservas','1 A']]);k=extract_key(data,'clave.pdf')
        with tempfile.TemporaryDirectory() as d:
            s=Storage(d);ref=s.archive_solution_document('clave.pdf',data);c=ExamConfig(name='clave',questions=3,reserves=1)
            tid=s.save_template('clave',{'config':asdict(c),'key':k.key,'document_ref':ref,'key_source':'clave.pdf'})
            self.assertEqual(s.load_solution_document(ref)[1],data); self.assertEqual(s.templates()[0][0],tid);self.assertEqual(evaluate(c,k.key,k.key).correct,3)
    def test_error_identifies_reader_and_file(self):
        with self.assertRaisesRegex(ValueError,'Lector de soluciones') as e:extract_key(pdf([['Respuestas correctas','1 A','3 C']]),'mi archivo.pdf')
        self.assertIn('mi archivo.pdf',str(e.exception));self.assertIn('Faltan soluciones',str(e.exception))
