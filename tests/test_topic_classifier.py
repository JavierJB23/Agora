import unittest
from tempfile import TemporaryDirectory
from dataclasses import asdict
from agora.storage import Storage
from agora.grading import ExamConfig
from agora.questionnaires import Question, QuestionnaireLibrary
from agora.topics import TopicLibrary, Extracted, Fragment
from agora.topic_classifier import sync_all, get_index, exclusion_identity
from agora.progress import completed_attempts
from agora.topic_progress import review_groups, topic_responses

class ClassificationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.s=Storage(self.tmp.name)
        lib=TopicLibrary(self.s)
        self.a=lib.add('one.docx',b'one','Tema 5','5',extracted=Extracted((Fragment('Párrafo 1','La exposición con prevención de respuesta es un tratamiento del trastorno obsesivo compulsivo. La exposición con prevención de respuesta reduce rituales compulsivos.'),),'text',''))
        self.b=lib.add('two.docx',b'two','Tema 7','7',extracted=Extracted((Fragment('Párrafo 1','La mitosis celular incluye profase metafase anafase telofase. Los cromosomas duplicados se separan durante la anafase.'),),'text',''))
        self.qs=[Question('1','¿Qué tratamiento del trastorno obsesivo compulsivo reduce rituales compulsivos?',{'A':'Exposición con prevención de respuesta','B':'Relajación','C':'Descanso'},'Página 1'),Question('2','¿Qué planeta tiene anillos de hielo?',{'A':'Saturno','B':'Marte','C':'Venus'},'Página 1')]
        ref=QuestionnaireLibrary(self.s).archive('exam.pdf',b'exam',self.qs,[])
        self.payload=dict(config=asdict(ExamConfig(name='Simulacro mixto',questions=2,reserves=0)),key=list('AA'),answers=list('BA'),key_source='test',corrected=True,stage=3,mode='manual',questionnaire_ref=ref)
        self.aid=self.s.save_attempt(self.payload)
    def test_classifies_without_reference_and_keeps_attempt(self):
        before=self.s.load_attempt(self.aid); self.assertEqual(sync_all(self.s),1); links=self.s.topic_links(self.aid)[self.aid]; self.assertEqual(set(links),{'1'}); self.assertEqual(links['1']['topic_id'],self.a); self.assertEqual(links['1']['reference'],''); self.assertEqual(self.s.load_attempt(self.aid),before); self.assertEqual(sync_all(self.s),0)
        other=self.s.save_attempt(self.payload); sync_all(self.s); groups=review_groups(completed_attempts(self.s.attempts()),self.s.topic_links()); self.assertEqual(len(groups[self.a]),2); self.assertEqual(len(groups['']),2)
    def test_reclassify_and_rejection(self):
        sync_all(self.s); p=self.s.load_attempt(self.aid)
        with self.s.connection() as db: db.execute('INSERT INTO topic_link_exclusions VALUES (?,?,?)',(self.aid,'1',exclusion_identity(p,'1')))
        sync_all(self.s,force=True); self.assertEqual(self.s.topic_links(self.aid),{})
    def test_changed_key_invalidates_classification(self):
        sync_all(self.s); p=self.s.load_attempt(self.aid); p['key'][0]='B'; self.s.save_attempt(p,self.aid); self.assertEqual(self.s.topic_links(self.aid),{})

    def test_new_topic_reclassifies_without_resaving_attempt(self):
        sync_all(self.s); before=self.s.load_attempt(self.aid)
        lib=TopicLibrary(self.s)
        tid=lib.add('three.docx',b'three','Tema 9','9',extracted=Extracted((Fragment('Párrafo 1','Saturno es un planeta con anillos de hielo. Los anillos de hielo del planeta Saturno son muy visibles.'),),'text',''))
        sync_all(self.s); links=self.s.topic_links(self.aid)[self.aid]
        self.assertEqual(links['2']['topic_id'],tid); self.assertEqual(self.s.load_attempt(self.aid),before)
        lib.delete(tid); sync_all(self.s); self.assertNotIn('2',self.s.topic_links(self.aid)[self.aid])

    def test_incompatible_questionnaire_not_classified_by_prefix(self):
        p=self.s.load_attempt(self.aid); p['questionnaire_ref']=QuestionnaireLibrary(self.s).archive('other.pdf',b'other',self.qs+[Question('3','Extra',{'A':'A','B':'B'},'Página 1')],[])
        self.s.save_attempt(p,self.aid); sync_all(self.s); self.assertEqual(self.s.topic_links(self.aid),{})
