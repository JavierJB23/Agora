import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
from agora.topic_classifier import TopicIndex,Match,sync_all,classification_diagnostics,_CACHE
from agora.questionnaires import Question,QuestionnaireLibrary
from agora.answer_topic_recovery import recover,answer_evidence
from agora.semantic_recovery import SemanticRecovery
from test_semantic_v8 import FakeEncoder
from agora.classification_log import read,write
from agora.storage import Storage

class AnswerRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.idx=TopicIndex([('a','1','Tricotilomanía. Arrancamiento recurrente del pelo.'),('a','2','Tricotilomanía: se trabaja mediante inversión del hábito.'),('b','1','Entrenamiento en habilidades sociales para el trastorno de conducta. Cleptomanía.'),('c','1','Trastornos de ansiedad. Entrenamiento en relajación.')],{'a':'A','b':'B','c':'C'},scoped=True)
        self.q=Question('81','Para cuál de los siguientes trastornos está más indicado el entrenamiento de reversión del hábito:',{'A':'TOC','B':'Tricotilomanía','C':'Cleptomanía'},'1')
    def test_real_question_synthetic_topics_regression(self):
        # Actual question, synthetic passages. This is not a test of the user's syllabus.
        with patch('agora.answer_topic_recovery.recover',side_effect=lambda i,q,s,p:p):
            self.assertNotIn(self.idx.find(self.q,'B').state,('topic','strong'))
        self.idx.results.clear()
        m=self.idx.find(self.q,'B'); self.assertEqual(m.state,'topic'); self.assertEqual(m.candidates[0].topic_id,'a')
    def test_generic_engineering_recovery(self):
        idx=TopicIndex([('a','1','Termografía: método de inspección.'),('a','2','La termografía registra el mapa térmico de superficies.'),('b','1','Radiografía: método de inspección de componentes metálicos.'),('c','1','Ensayos de dureza de materiales.')],{'a':'A','b':'B','c':'C'})
        q=Question('1','¿Qué método de inspección permite estudiar el perfil térmico?',{'A':'Termografía','B':'Radiografía','C':'Dureza'},'1')
        self.assertEqual(recover(idx,q,'A',Match('review')).candidates[0].topic_id,'a')
    def test_negative_not_using_excluded_answer(self):
        q=Question('1','¿Cuál NO es una técnica de reversión del hábito?',self.q.options,'1')
        self.assertEqual(recover(self.idx,q,'B',Match('review')).state,'review')
    def test_answer_alone_not_enough(self):
        q=Question('1','¿Qué planeta tiene anillos de hielo?',self.q.options,'1')
        self.assertEqual(recover(self.idx,q,'B',Match('review')).state,'review')
    def test_duplicate_answer_in_two_topics_abstains(self):
        idx=TopicIndex([('a','1','Tricotilomanía: reversión del hábito.'),('b','1','Tricotilomanía: tratamiento.')],{'a':'A','b':'B'})
        self.assertEqual(recover(idx,self.q,'B',Match('review')).state,'review')
    def test_overlap_not_double_counted(self):
        idx=TopicIndex([('a','1','texto '*95+'tricotilomanía '+ 'texto '*80),('b','1','otro tema')],{'a':'A','b':'B'})
        self.assertEqual(answer_evidence(idx,self.q,'B')['a'][0],1)
    def test_review_and_missing_solution(self):
        q=Question('1',self.q.stem,self.q.options,'1',review=True)
        self.assertEqual(recover(self.idx,q,'B',Match('review')).state,'review')
        self.assertEqual(recover(self.idx,self.q,'D',Match('review')).state,'review')
    def test_semantic_separate_answer_channel(self):
        idx=TopicIndex([('a','1','Tricotilomanía. Arrancamiento del pelo.'),('a','2','Tricotilomanía. Intervención conductual.'),('b','1','Entrenamiento y modificación de hábitos en otras patologías.')],{'a':'A','b':'B'})
        # Simulated vectors: combined query favors B, independent answer favors A,
        # stem is comparable. Exercise the logic, not the actual model accuracy.
        def vector(t):
            if t==self.q.stem: return [.64,.77,0]
            if t==self.q.options['B']: return [1,0,0]
            if t==self.q.stem+' '+self.q.options['B']: return [.4,.9,-.173]
            if 'Tricotilomanía.' in t: return [1,0,0]
            return [.02,.80,.60]
        # The semantic subject must not prefer a competing topic clearly.
        # Make the competing passage's subject match approximately .64.
        def fn(t):
            if 'otras patologías' in t: return [.02,.79,.62]
            return vector(t)
        with TemporaryDirectory() as d:
            m=SemanticRecovery(idx,d,FakeEncoder(fn)).find(self.q,'B',Match('review'))
        self.assertEqual(m.state,'topic',m.reason); self.assertEqual(m.candidates[0].topic_id,'a')
        self.assertIn('solución específica',m.reason)

class PersistentDiagnosticsTests(unittest.TestCase):
    def test_diagnostics_signature_and_reopen(self):
        with TemporaryDirectory() as d:
            s=Storage(d); write(s,10,'s1',{'81':'Motivo y candidatos'})
            self.assertEqual(read(Storage(d),10,'s1'),{'81':'Motivo y candidatos'})
            self.assertEqual(read(s,10,'s2'),{})
    def test_actual_sync_records_rejection_after_memory_cache_clear(self):
        from test_topic_classifier import ClassificationTests
        case=ClassificationTests(); case.setUp()
        try:
            sync_all(case.s,force=True); _CACHE.clear()
            output=classification_diagnostics(case.s)
            self.assertIn('Pregunta 2:',output)
        finally: case.doCleanups()

if __name__=='__main__': unittest.main()
