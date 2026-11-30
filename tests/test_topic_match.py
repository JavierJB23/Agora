import unittest
from tempfile import TemporaryDirectory
from dataclasses import asdict
from agora.topic_match import TopicIndex, sync_attempt, sync_all, assign, unassign, get_index
from agora.topics import TopicLibrary
from agora.questionnaires import Question, QuestionnaireLibrary
from agora.storage import Storage
from agora.grading import ExamConfig
from agora.progress import completed_attempts
from agora.topic_progress import review_groups,topic_responses,topic_counts
from test_topics import word

STEM='¿Cuál es el tratamiento psicológico del trastorno obsesivo compulsivo?'
ANSWER='Exposición con prevención de respuesta'
BODY='El tratamiento psicológico del trastorno obsesivo compulsivo es la exposición con prevención de respuesta.'
Q=Question('1',STEM,{'A':ANSWER,'B':'Entrenamiento muscular','C':'Relajación respiratoria'},'Página 1')
OTHER=Question('2','¿Qué dispone la ordenanza municipal sobre licencia urbanística?',{'A':'Cinco días','B':'Diez meses','C':'Un año'},'Página 2')

class RetrievalTests(unittest.TestCase):
    def test_exact_document_and_no_invention(self):
        idx=TopicIndex([('a','Párrafo 3',BODY),('b','Página 5','La administración municipal dispone de servicios públicos.')],{'a':'Tema 57','b':'Tema 1'})
        m=idx.find(Q,'A'); self.assertEqual(m.state,'strong'); self.assertEqual(m.candidates[0].topic_id,'a'); self.assertEqual(m.candidates[0].excerpt,BODY); self.assertEqual(m.candidates[0].reference,'Párrafo 3')
        self.assertNotIn(idx.find(OTHER,'C').state,('strong','topic')); self.assertEqual(idx.find(None,'A').state,'missing')
    def test_ambiguity_and_negative_and_bad_options(self):
        idx=TopicIndex([('a','Párrafo 1',BODY),('b','Párrafo 1',BODY)],{'a':'Tema 57','b':'Tema 58'})
        self.assertEqual(idx.find(Q,'A').state,'review')
        idx=TopicIndex([('a','Párrafo 1',BODY)],{'a':'Tema 57'})
        q=Question('1','¿Cuál NO es el tratamiento psicológico del trastorno obsesivo compulsivo?',Q.options,'Página 1'); self.assertNotIn(idx.find(q,'A').state,('strong','topic'))
        self.assertEqual(idx.find(Question('1',Q.stem,Q.options,'Página 1',True),'A').state,'review')
        self.assertNotIn(idx.find(Q,'B').state,('strong','topic'))
    def test_long_pdf_excerpts_are_literal_and_referenced(self):
        page=' '.join(['Texto introductorio.']*150)+' '+BODY+' '+' '.join(['Texto final.']*150)
        idx=TopicIndex([('a','Página 9',page)],{'a':'Tema 57'}); m=idx.find(Q,'A'); self.assertTrue(m.candidates); self.assertIn(m.candidates[0].excerpt,page); self.assertEqual(m.candidates[0].reference,'Página 9')

class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.s=Storage(self.tmp.name); self.lib=TopicLibrary(self.s); self.ql=QuestionnaireLibrary(self.s)
        self.ref=self.ql.archive('x.pdf',b'original',[Q,OTHER,Question('R1',Q.stem,Q.options,'Página 2')],[])
        self.p=dict(config=asdict(ExamConfig(name='S24',questions=2,reserves=1)),key=['A','C','A'],answers=['A','-','B'],key_source='key.pdf',questionnaire_ref=self.ref,corrected=True,stage=3,mode='manual')
        self.a=self.s.save_attempt(self.p)
    def test_new_topics_sync_and_no_exam_mutation(self):
        before=self.s.load_attempt(self.a); sync_all(self.s); self.assertEqual(self.s.topic_links(),{})
        t=self.lib.add('T57.docx',word(BODY),'Tema 57','57'); sync_all(self.s); links=self.s.topic_links(self.a)[self.a]; self.assertEqual(set(links),{'1','R1'}); self.assertEqual(links['1']['topic_id'],t); self.assertEqual(self.s.load_attempt(self.a),before)
        rows=topic_responses(completed_attempts(self.s.attempts()),self.s.topic_links()); self.assertEqual(topic_counts(rows),(1,0,0)); groups=review_groups(completed_attempts(self.s.attempts()),self.s.topic_links()); self.assertEqual(len(groups['']),1); self.assertEqual(len(groups[t]),1)
        self.lib.edit(t,'TOC','57'); sync_all(self.s); self.assertEqual(self.s.topic_links()[self.a]['1']['topic_name'],'TOC')
        self.lib.delete(t); sync_all(self.s); self.assertEqual(self.s.topic_links(),{}); self.assertEqual(self.s.load_attempt(self.a),before)
    def test_manual_assignment_preserved_and_exclusion(self):
        t=self.lib.add('T57.docx',word(BODY),'Tema 57','57'); other=self.lib.add('T1.docx',word('Ordenanzas y licencias.'),'Tema 1','1'); sync_all(self.s)
        assign(self.s,self.a,'1',other,'Párrafo 1'); unassign(self.s,self.a,'R1'); sync_all(self.s,force=True); links=self.s.topic_links()[self.a]; self.assertEqual(set(links),{'1'}); self.assertEqual(links['1']['topic_id'],other); self.assertEqual(links['1']['method'],'manual')
        with self.assertRaises(ValueError): assign(self.s,self.a,'1',t,'Página inexistente')
        self.assertEqual(Storage(self.tmp.name).topic_links(),self.s.topic_links()); assign(self.s,self.a,'R1',t); self.assertIn('R1',self.s.topic_links()[self.a])
    def test_solution_change_invalidates_auto_and_repeated_occurrences(self):
        t=self.lib.add('T57.docx',word(BODY),'Tema 57','57'); b=self.s.save_attempt(dict(self.p,config=dict(self.p['config'],name='S19'),answers=['B','C','A'])); sync_all(self.s)
        self.assertEqual(topic_counts(topic_responses(completed_attempts(self.s.attempts()),self.s.topic_links())),(1,1,0))
        self.s.save_attempt(dict(self.p,key=['B','C','A']),self.a); self.assertNotIn('1',self.s.topic_links()[self.a]); sync_all(self.s); self.assertNotIn('1',self.s.topic_links()[self.a])
        self.s.save_attempt(dict(self.p,answers=['X','-','A']),self.a); sync_all(self.s); groups=review_groups(completed_attempts(self.s.attempts()),self.s.topic_links()); self.assertIn('R1',[r.number for a,r in groups[t] if a.id==self.a]); self.assertNotIn('1',[r.number for a,r in groups[t] if a.id==self.a])
    def test_replacing_source_drops_manual_and_old_links(self):
        t=self.lib.add('T57.docx',word(BODY),'Tema 57','57'); sync_all(self.s); assign(self.s,self.a,'2',t)
        new=self.ql.archive('y.pdf',b'other',[OTHER],[]); self.s.save_attempt(dict(self.p,questionnaire_ref=new),self.a); sync_all(self.s); self.assertEqual(self.s.topic_links(),{})

try:
    from PySide6.QtWidgets import QApplication,QPushButton,QTableWidget
    HAS_QT=True
except ImportError: HAS_QT=False

@unittest.skipUnless(HAS_QT,'PySide6 no disponible')
class IntegrationUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen'); cls.app=QApplication.instance() or QApplication([])
    def test_topic_accordion_and_read_only_question(self):
        from agora.ui import MainWindow
        from unittest.mock import patch
        with TemporaryDirectory() as d:
            s=Storage(d); lib=TopicLibrary(s); t=lib.add('T57.docx',word(BODY),'Tema 57','57'); ref=QuestionnaireLibrary(s).archive('x.pdf',b'original',[Q],[])
            c=ExamConfig(name='S24',questions=1,reserves=0); aid=s.save_attempt(dict(config=asdict(c),key=['A'],answers=['B'],key_source='key.pdf',questionnaire_ref=ref,corrected=True,stage=3)); before=s.load_attempt(aid)
            w=MainWindow(s); w.show(); w.go('errors'); p=w.review_page; p.switch('topic'); self.app.processEvents(); p.toggle_topic(t); self.app.processEvents()
            table=next(x for x in p.findChildren(QTableWidget) if x.isVisible()); self.assertEqual(table.item(0,0).text(),'S24'); self.assertEqual(table.item(0,2).text(),'Error')
            with patch('agora.topic_match_ui.consult',return_value=0) as run: table.cellWidget(0,3).click(); run.assert_called_once()
            self.assertEqual(s.load_attempt(aid),before); p.search.setText('inexistente'); self.app.processEvents(); self.assertFalse(any(x.isVisible() for x in p.findChildren(QTableWidget))); w.close(); w.deleteLater(); self.app.processEvents()
