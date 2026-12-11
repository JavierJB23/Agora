import io
import unittest
from reportlab.pdfgen import canvas
from agora.answer_import import extract_key,parse_document_pages
from agora.questionnaires import extract_questions
from test_import_documents_rc2 import pdf


def marked_pdf(*,bad=None,appendix=False):
    b=io.BytesIO(); c=canvas.Canvas(b)
    def line(y,text,indent=0,bold=False):
        c.setFont('Helvetica-Bold' if bold else 'Helvetica',11)
        c.drawString(55+indent,y,text)
    line(795,'Simulacro 42 con respuestas')
    line(765,'1. Primera pregunta de prueba:')
    line(745,'a) Primera opción',20,bad=='two')
    line(725,'b) Segunda opción con texto',20,bad!='none')
    line(710,'que continúa debajo.',38,bad!='none')
    line(690,'c) Tercera opción',20)
    line(660,'Comentario en negrita que no es solución.',0,True)
    line(640,'A: explicación de otra alternativa.',0,True)
    line(610,'2. Segunda pregunta de prueba:')
    line(590,'a) Otra opción',20,True)
    line(570,'b) Alternativa diferente',20)
    line(550,'c) Última alternativa',20)
    c.showPage()
    line(780,'Preguntas de reserva:')
    line(750,'1. Pregunta de reserva:')
    line(730,'a) Una',20)
    line(710,'b) Dos',20)
    line(690,'c) Tres',20,True)
    c.showPage()
    if appendix:
        line(780,'Respuestas simulacro 42'); line(750,'1 B'); line(730,'2 A'); line(710,'Reservas:'); line(690,'1 C'); c.showPage()
    c.save(); return b.getvalue()


class DocumentImportRC4(unittest.TestCase):
    def test_title_orders(self):
        for title in ('Respuestas simulacro 23','Respuestas del simulacro 47','Respuestas correctas del examen 3','Examen 9 - Respuestas','TEST 42: soluciones','Soluciones del test 5'):
            with self.subTest(title=title):
                self.assertEqual(extract_key(pdf([[title,'1 b','2 c']]),'clave.pdf').key,list('BC'))
    def test_three_columns_reverse_title_with_reserves(self):
        b=io.BytesIO(); c=canvas.Canvas(b);c.drawString(55,795,'Respuestas simulacro 42')
        expected='ABC'*40; reserves='BCABCCABA'
        for i in range(44):
            y=750-i*14
            c.drawString(70,y,f'{i+1}. {expected[i].lower()}');c.drawString(230,y,f'{i+45}. {expected[i+44].lower()}')
            if i<32: c.drawString(405,y,f'{i+89}. {expected[i+88].lower()}')
            if i==32: c.drawString(390,y,'Preguntas de reserva:')
            if 33<=i<42:c.drawString(405,y,f'{i-32}. {reserves[i-33].lower()}')
        c.showPage();c.save();k=extract_key(b.getvalue(),'clave.pdf')
        self.assertEqual(''.join(k.ordinary),expected); self.assertEqual(''.join(k.reserves),reserves)
    def test_bold_options_notes_and_reserves(self):
        data=marked_pdf();k=extract_key(data,'examen.pdf')
        self.assertEqual(k.key,list('BAC'));self.assertEqual(k.method,'negrita');self.assertEqual(k.reserves,('C',))
        qs,w=extract_questions('examen.pdf',data)
        self.assertEqual([q.number for q in qs],['1','2','R1']);self.assertEqual(w,[])
        self.assertEqual(qs[0].options['B'],'Segunda opción con texto que continúa debajo.')
    def test_ambiguity_is_not_an_answer(self):
        for bad in ('none','two'):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError,'negrita'):
                extract_key(marked_pdf(bad=bad),'examen.pdf')
    def test_explicit_appendix_takes_precedence(self):
        data=marked_pdf(bad='two',appendix=True);k=extract_key(data,'examen.pdf'); self.assertEqual(k.key,list('BAC'));self.assertEqual(k.method,'listado')
        qs,w=extract_questions('examen.pdf',data);self.assertEqual([q.number for q in qs],['1','2','R1'])
    def test_unknown_title_uses_table_structure_not_words(self):
        data=pdf([['Cuadernillo de claves de la convocatoria','1 A','2 B','3 C','4 A','5 B','6 C']])
        self.assertEqual(extract_key(data,'clave.pdf').key,list('ABCABC'))
        for lines in (['Texto desconocido','1 A','2 B'],['Cuadernillo de claves','1 A','2 B','3 C','4 A','6 C'],['Cuadernillo de claves','1 A','2 B','3 C','Comentario intermedio','4 A','5 B','6 C'],['Cuadernillo de claves','1 A','2 B','3 C','4 A','5 B','6 C','7 Z']):
            with self.subTest(lines=lines),self.assertRaises(ValueError):
                parse_document_pages(['\n'.join(lines)])
    def test_different_models_with_short_headers(self):
        with self.assertRaisesRegex(ValueError,'varios modelos'):
            parse_document_pages(['Respuestas modelo A\n1 A\n2 B\n3 C','Respuestas modelo B\n4 A\n5 B\n6 C'])
    def test_bad_numbered_lists_still_rejected(self):
        for text in ('1 A\n3 C','1 A\n2 Z','1 A\n1 B'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_document_pages(['Respuestas simulacro 42\n'+text])
    def test_partial_bold_distractor(self):
        b=io.BytesIO();c=canvas.Canvas(b)
        c.setFont('Helvetica',11);c.drawString(55,780,'1. Pregunta con énfasis:')
        t=c.beginText(75,750);t.setFont('Helvetica',11);t.textOut('a) Una frase ');t.setFont('Helvetica-Bold',11);t.textOut('destacada');t.setFont('Helvetica',11);t.textOut(' que no es correcta');c.drawText(t)
        c.setFont('Helvetica-Bold',11);c.drawString(75,725,'b) Alternativa correcta completa')
        c.setFont('Helvetica',11);c.drawString(75,700,'c) Otra opción');c.showPage();c.save()
        self.assertEqual(extract_key(b.getvalue(),'examen.pdf').key,['B'])
    def test_recovery_uses_same_bold_reader(self):
        from tempfile import TemporaryDirectory
        from dataclasses import asdict
        from agora.storage import Storage
        from agora.grading import ExamConfig
        from agora.questionnaire_recovery import recover_combined_questionnaires
        from agora.questionnaires import QuestionnaireLibrary
        with TemporaryDirectory() as d:
            s=Storage(d);ref=s.archive_solution_document('examen.pdf',marked_pdf());cfg=ExamConfig(name='Prueba',questions=2,reserves=1)
            aid=s.save_attempt(dict(config=asdict(cfg),key=list('BAC'),answers=['B','A','-'],key_source='Original',document_ref=ref,corrected=True,stage=3,mode='manual'))
            self.assertEqual(recover_combined_questionnaires(s),([aid],[]))
            qref=s.load_attempt(aid)['questionnaire_ref']; self.assertEqual(len(QuestionnaireLibrary(s).load(qref)[2]),3)
