import unittest
from tempfile import TemporaryDirectory
from dataclasses import asdict
from io import BytesIO
from agora.topic_scope import declared_numbers,document_scope,resolve_scope
from agora.topic_classifier import sync_all,classification_diagnostics,get_index
from agora.storage import Storage
from agora.topics import TopicLibrary,Extracted,Fragment
from agora.questionnaires import Question,QuestionnaireLibrary,extract_questions
from agora.answer_import import parse_pages
from agora.grading import ExamConfig


def combined_pdf(header='Kahoot 14: temas 56-59'):
    from reportlab.pdfgen.canvas import Canvas
    b=BytesIO(); c=Canvas(b); t=c.beginText(50,790)
    for line in (header,'','1. La fobia especifica se caracteriza por:','    a) Miedo a un objeto concreto','    b) Una actitud hacia una persona','    c) Falta de sueno','2. El TOC presenta:','    a) Obsesiones y compulsiones','    b) Ansiedad social','    c) Atracones'):
        t.textLine(line)
    c.drawText(t); c.showPage(); c.drawString(50,790,'Respuestas correctas:'); c.drawString(50,760,'1. A     2. A'); c.save(); return b.getvalue()


class ScopeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.s=Storage(self.tmp.name); self.lib=TopicLibrary(self.s)
        self.t56=self.topic(56,'Trastornos de ansiedad','Fobia especifica. La fobia especifica se caracteriza por miedo a un objeto concreto. Ansiedad social y panico.')
        self.t57=self.topic(57,'Trastorno obsesivo compulsivo','TOC. Trastorno obsesivo compulsivo (TOC). Obsesiones y compulsiones. Las obsesiones y compulsiones son sintomas del TOC.')
        self.t58=self.topic(58,'Trastornos alimentarios','La anorexia nerviosa y la bulimia son trastornos alimentarios. Atracones y restriccion de ingesta.')
        self.t59=self.topic(59,'Trastornos de personalidad','Los trastornos de personalidad incluyen el limite, el narcisista y el histrionico.')
        self.t41=self.topic(41,'Actitudes','La fobia especifica se caracteriza por miedo a un objeto concreto. Una actitud hacia una persona. Fobia especifica. Ansiedad social. Obsesiones y compulsiones.')
    def topic(self,n,name,body):
        return self.lib.add(f'Tema {n}.docx',str(n).encode(),name,str(n),extracted=Extracted((Fragment('Párrafo 1',body),),'ready',''))
    def attempt(self,name='Kahoot 14',data=None,filename='examen.pdf'):
        data=data or combined_pdf(); qs,w=extract_questions(filename,data); ref=QuestionnaireLibrary(self.s).archive(filename,data,qs,w)
        c=ExamConfig(name=name,questions=2,reserves=0)
        return self.s.save_attempt(dict(config=asdict(c),key=['A','A'],answers=['A','B'],key_source='key',corrected=True,stage=3,mode='manual',questionnaire_ref=ref))
    def test_explicit_ranges_lists_and_numbers(self):
        self.assertEqual(declared_numbers('Kahoot 14: temas 56-59'),frozenset(range(56,60)))
        self.assertEqual(declared_numbers('Preguntas: temas 56, 57, 58 y 59 (1)'),frozenset(range(56,60)))
        self.assertEqual(declared_numbers('23/24/25/37',bare=True),frozenset((23,24,25,37)))
        for name in ('Simulacro 24','Kahoot 14','24/25','02/12/2026'):
            if name=='02/12/2026': continue  # bare three-number dates are rejected by separate test
            self.assertFalse(declared_numbers(name,bare=True))
        self.assertFalse(declared_numbers('temas 59-56'))
    def test_pdf_heading_and_answer_key(self):
        from pypdf import PdfReader
        data=combined_pdf(); self.assertEqual(document_scope('examen.pdf',data),frozenset(range(56,60)))
        self.assertEqual(parse_pages([p.extract_text(extraction_mode='layout') for p in PdfReader(BytesIO(data)).pages]).key,['A','A'])
    def test_scope_limits_candidates_preserves_data(self):
        aid=self.attempt(); before=self.s.load_attempt(aid)
        self.assertEqual(sync_all(self.s),2); links=self.s.topic_links(aid)[aid]
        self.assertEqual(links['1']['topic_id'],self.t56); self.assertEqual(links['2']['topic_id'],self.t57)
        self.assertEqual(self.s.load_attempt(aid),before); self.assertEqual(sync_all(self.s),0)
        self.assertIn('Ámbito: 56, 57, 58, 59',classification_diagnostics(self.s))
    def test_missing_topic_does_not_send_questions_elsewhere(self):
        aid=self.attempt(); sync_all(self.s); self.lib.delete(self.t58); sync_all(self.s)
        self.assertEqual(self.s.topic_links(aid),{}); self.assertIn('Temas no encontrados: 58',classification_diagnostics(self.s))
    def test_unreadable_topic_reported(self):
        self.lib.delete(self.t59); self.lib.add('Tema 59.pdf',b'scan','Tema 59','59',extracted=Extracted((),'pending',''))
        aid=self.attempt(); sync_all(self.s); self.assertEqual(self.s.topic_links(aid),{}); self.assertIn('Temas sin texto: 59',classification_diagnostics(self.s))
    def test_conflict_requires_review_and_preserves_manual(self):
        aid=self.attempt('23/24/25/37'); self.s.replace_topic_links(aid,{'1':dict(topic_id=self.t56,topic_name='Ansiedad',method='manual')}); sync_all(self.s)
        self.assertEqual(set(self.s.topic_links(aid)[aid]),{'1'}); self.assertIn('indican temas diferentes',classification_diagnostics(self.s))
    def test_duplicate_number_reported(self):
        self.lib.add('duplicate.docx',b'different','Otro tema','56',extracted=Extracted((Fragment('Párrafo 1','Otro texto'),),'ready'))
        aid=self.attempt(); sync_all(self.s); self.assertEqual(self.s.topic_links(aid),{}); self.assertIn('Numeración de temas duplicada: 56',classification_diagnostics(self.s))
    def test_rename_recalculates(self):
        aid=self.attempt(); sync_all(self.s); p=self.s.load_attempt(aid); p['config']['name']='23/24/25/37'; self.s.save_attempt(p,aid); sync_all(self.s)
        self.assertEqual(self.s.topic_links(aid),{})
    def test_scope_is_not_positive_evidence(self):
        scope=resolve_scope(self.s,'Temas 56-59'); idx=get_index(self.s,ids=scope.ids)
        q=Question('1','¿Qué planeta tiene anillos de hielo?',{'A':'Saturno','B':'Marte','C':'Venus'},'Página 1')
        self.assertNotIn(idx.find(q,'A').state,('topic','strong'))
    def test_negative_question_subject_not_wrong_option(self):
        scope=resolve_scope(self.s,'Temas 56-59'); idx=get_index(self.s,ids=scope.ids)
        q=Question('1','¿Cuál NO es una característica de la fobia especifica?',{'A':'Miedo a un objeto concreto','B':'Obsesiones y compulsiones del trastorno obsesivo compulsivo','C':'Ansiedad'},'Página 1')
        result=idx.find(q,'B'); self.assertEqual(result.candidates[0].topic_id,self.t56); self.assertIn(result.state,('topic','strong'))
    def test_ambiguous_topic_name_not_date(self):
        self.assertFalse(declared_numbers('02/12/2026',bare=True))
        self.assertFalse(declared_numbers('2/12/26',bare=True))
        self.assertEqual(declared_numbers('23/24/25/37',bare=True),frozenset((23,24,25,37)))
    def test_fallback_from_filename_and_number_from_name(self):
        self.lib.edit(self.t56,'Tema 56 · Ansiedad','')
        scope=resolve_scope(self.s,'Kahoot 14','Preguntas_ Temas 56, 57, 58 y 59(1).pdf',b'invalid')
        self.assertFalse(scope.blocked); self.assertIn(self.t56,scope.ids)
    def test_numeric_exam_title_limits_scope_without_document_heading(self):
        a=self.topic(23,'Fobias','Fobia especifica. Fobia especifica se caracteriza por miedo a un objeto concreto.')
        b=self.topic(24,'Obsesiones','TOC. Trastorno obsesivo compulsivo (TOC). Obsesiones y compulsiones.')
        self.topic(25,'Aprendizaje','Condicionamiento instrumental y refuerzo positivo.'); self.topic(37,'Memoria','Memoria episodica y semantica.')
        aid=self.attempt('23/24/25/37',combined_pdf('Ejercicio mixto'))
        sync_all(self.s); links=self.s.topic_links(aid)[aid]
        self.assertEqual(links['1']['topic_id'],a); self.assertEqual(links['2']['topic_id'],b)
        self.assertNotIn(self.t41,{v['topic_id'] for v in links.values()})
    def test_negative_comparison_with_personality_distractor(self):
        self.lib.delete(self.t59)
        self.topic(59,'Trastornos de personalidad','Trastorno de personalidad obsesivo compulsiva. Perfeccionismo y control. Trastorno de personalidad obsesivo compulsiva.')
        scope=resolve_scope(self.s,'Temas 56-59'); idx=get_index(self.s,ids=scope.ids)
        q=Question('1','¿Cuál NO es una característica del TOC?',{'A':'Obsesiones','B':'Trastorno de personalidad obsesivo compulsiva','C':'Compulsiones'},'Página 1')
        result=idx.find(q,'B'); self.assertEqual(result.candidates[0].topic_id,self.t57); self.assertIn(result.state,('topic','strong'))
