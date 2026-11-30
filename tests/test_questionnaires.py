import io, os, tempfile, unittest, zipfile
from dataclasses import asdict
from agora.questionnaires import parse_fragments, extract_questions, QuestionnaireLibrary, Question, counts
from agora.storage import Storage
from agora.grading import ExamConfig
from agora.topic_progress import source_identity
from agora.answer_import import extract_key

def word(*paras):
    from xml.sax.saxutils import escape
    b=io.BytesIO()
    xml='<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+''.join('<w:p><w:r><w:t>'+escape(p)+'</w:t></w:r></w:p>' for p in paras)+'</w:body></w:document>'
    with zipfile.ZipFile(b,'w') as z:z.writestr('word/document.xml',xml)
    return b.getvalue()

SAMPLE='1. Enunciado uno\n    a) Uno\n    b) Dos\n    c) Tres\n2.El segundo\n    a) Sí\n    b) No\n    c) Otro\nPreguntas de reserva:\n1, Reserva\n    a) Uno\n    b) Dos\n    c) Tres'

class QuestionnaireTests(unittest.TestCase):
    def test_questions_and_reserves(self):
        q,w=parse_fragments([('Página 1',SAMPLE)])
        self.assertEqual([x.number for x in q],['1','2','R1']);self.assertEqual(q[0].options,{'A':'Uno','B':'Dos','C':'Tres'});self.assertEqual(w,[])
    def test_notes_and_nested_lists_ignored(self):
        text='1. Pregunta\n    a) Uno\n    b) Dos\n    c) Tres\n\nExplicación: nota\n1) Enumeración\n2) Enumeración\n2. Segunda pregunta\n    a) A\n    b) B\n    c) C'
        q,w=parse_fragments([('Página 1',text)]);self.assertEqual(len(q),2);self.assertEqual(q[0].options['C'],'Tres');self.assertEqual(q[1].stem,'Segunda pregunta')
    def test_multpage_and_reserve(self):
        q,w=parse_fragments([('Página 1','1. Pregunta\n    a) Primera\n    b) Segunda'),('Página 2','         parte final\n    c) Tercera\nPreguntas de reserva\n1. Reserva\n    a) A\n    b) B')]);self.assertEqual(q[0].options['B'],'Segunda parte final');self.assertEqual(q[1].number,'R1');self.assertEqual(q[0].reference,'Página 1')
    def test_combined_key_ignored_and_key_import_independent(self):
        from reportlab.pdfgen import canvas
        b=io.BytesIO(); c=canvas.Canvas(b)
        for page in [SAMPLE,'Respuestas correctas\n1. A\n2. B\nPreguntas de reserva:\n1. C']:
            y=780
            for line in page.splitlines():c.drawString(55,y,line); y-=20
            c.showPage()
        c.save(); data=b.getvalue(); q,w=extract_questions('examen.pdf',data)
        self.assertEqual(counts(q),(2,1)); self.assertEqual(extract_key(data,'examen.pdf').key,['A','B','C'])
    def test_combined_reverse_heading(self):
        q,w=parse_fragments([('Página 1',SAMPLE),('Página 2','Simulacro 20, respuestas correctas\n1. B   2. C\nPreguntas de reserva:\n1. A')]);self.assertEqual(counts(q),(2,1));self.assertEqual(q[-1].options['C'],'Tres')
    def test_invalid_key_only_rejected(self):
        with self.assertRaises(ValueError):parse_fragments([('Página 1','Respuestas correctas\n1. A\n2. B')])
    def test_duplicate_option_is_flagged(self):
        q,w=parse_fragments([('Página 1','1. Pregunta\n    a) Primero\n    a) Segundo\n    b) Tercero')]);self.assertTrue(q[0].review);self.assertIn('Segundo',q[0].options['A']);self.assertNotIn('C',q[0].options);self.assertTrue(w)
    def test_gap_not_renumbered(self):
        q,w=parse_fragments([('Página 1','1. Pregunta\n    a) Uno\n    b) Dos\n3. Otra pregunta\n    a) Uno\n    b) Dos')]);self.assertEqual([x.number for x in q],['1','3']);self.assertTrue(w)
    def test_word_typed_numbering(self):
        q,w=extract_questions('test.docx',word('1. Pregunta','a) Uno','b) Dos','c) Tres','Explicación: no guardar','2. Otra','a) Uno','b) Dos'))
        self.assertEqual(q[0].options['C'],'Tres');self.assertEqual(q[1].reference,'Párrafo 6'); self.assertEqual(counts(q),(2,0))
    def test_storage_and_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            storage=Storage(d); lib=QuestionnaireLibrary(storage); q,w=parse_fragments([('Página 1',SAMPLE)]); data=b'original'; ref=lib.archive('test.pdf',data,q,w); self.assertEqual(lib.entries(),[]);lib.register(ref,'Examen 1'); self.assertEqual(lib.entries('exámen')[0][0],ref)
            with self.assertRaises(ValueError):lib.register(ref,'Duplicado')
            c=ExamConfig(questions=2,reserves=1); payload=dict(config=asdict(c),key=['A','B','C'],answers=['A','A','C'],questionnaire_ref=ref,mode='manual',corrected=True,stage=3,key_source='clave.pdf'); aid=storage.save_attempt(payload)
            lib.rename(ref,'Nuevo nombre');lib.delete(ref); self.assertEqual(lib.entries(),[]);s=Storage(d);self.assertEqual(s.load_attempt(aid)['questionnaire_ref'],ref);self.assertEqual(QuestionnaireLibrary(s).load(ref)[2],q);self.assertEqual(s.load_attempt(aid)['answers'],payload['answers'])
            new=Question('1','Otro',{'A':'x','B':'y'},'Página 1'); ref2=lib.archive('test.pdf',data,[new],[]);self.assertNotEqual(ref,ref2);self.assertNotEqual(source_identity(payload),source_identity(dict(payload,questionnaire_ref=ref2)))
    def test_no_phantom_links_or_note_changes(self):
        with tempfile.TemporaryDirectory() as d:
            s=Storage(d);lib=QuestionnaireLibrary(s);q,w=parse_fragments([('Página 1',SAMPLE)]);ref=lib.archive('a.pdf',b'content',q,w);c=ExamConfig(questions=2,reserves=1);p=dict(config=asdict(c),key=['A','B','C'],answers=['A','A','C'],key_source='clave.pdf',corrected=True,stage=3,questionnaire_ref=ref);aid=s.save_attempt(p)
            self.assertEqual(s.topic_links(aid),{});self.assertEqual(s.load_attempt(aid)['key'],p['key'])

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from PySide6.QtWidgets import QApplication
    HAS_QT=True
except ImportError:HAS_QT=False

@unittest.skipUnless(HAS_QT,'PySide6 no disponible')
class QuestionnaireUITests(unittest.TestCase):
    def test_navigation_and_persistence(self):
        from agora.ui import MainWindow
        from agora.answer_import import ImportedKey
        from unittest.mock import patch
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as d:
            s=Storage(d);w=MainWindow(s);w.show();app.processEvents()
            with patch('agora.manual.ManualPage.allow_leave',return_value=True),patch('agora.manual.ManualPage.allow_enter',return_value=True):
                w.go('library');w.select_library_tab(3);self.assertEqual(w.library_tabs.tabText(3),'Mis enunciados');self.assertEqual(w.mobile_connection.destination()[0],('library',3))
                lib=w.questionnaires_page.lib; qs,ww=parse_fragments([('Página 1',SAMPLE)]);ref=lib.archive('test.pdf',b'original',qs,ww);lib.register(ref,'Prueba')
                for mode in ('manual','automatic'):
                    w.go(mode);m=getattr(w,mode);m.step_labels[4].click();self.assertEqual(m.stage,4);self.assertEqual(w.mobile_connection.destination()[0][1],4);m.attach_questionnaire(ref);self.assertEqual(m.payload()['questionnaire_ref'],ref);m.move_stage(1);m.install_key(ImportedKey(('A','B'),('C',)),'clave.pdf',3);self.assertEqual(m.questionnaire_ref,ref);m.answers[:]=['A','B','C'];from agora.grading import evaluate
                    m.result=evaluate(m.config,m.key,m.answers);m.move_stage(3);self.assertTrue(m.save_progress());aid=m.attempt_id;m.start_new();m.open_saved(aid);self.assertEqual(m.questionnaire_ref,ref);self.assertEqual(m.result.correct,2);m.move_stage(4);self.assertEqual(m.result.correct,2)
                w.close();w.deleteLater();app.processEvents()
