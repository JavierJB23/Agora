"""Explicit recovery of legacy questionnaires without automatic topic matching."""
import unittest
from dataclasses import asdict
from tempfile import TemporaryDirectory
from agora.questionnaire_recovery import recover_combined_questionnaires,missing_questionnaires
from agora.questionnaires import Question,QuestionnaireLibrary
from agora.storage import Storage
from agora.grading import ExamConfig
from agora.topics import TopicLibrary
from agora.progress import completed_attempts
from test_topics import word

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.s=Storage(self.tmp.name)
        self.data=word('1. ¿Qué caracteriza la anorexia nerviosa?', 'a) Restricción alimentaria', 'b) Otro síntoma', 'c) Ninguno', '2. ¿Qué trastorno provoca ansiedad por separación?', 'a) Otro', 'b) Trastorno de ansiedad por separación', 'c) Ninguno', 'Respuestas correctas:', '1. a', '2. b')
        self.ref=self.s.archive_solution_document('Cuestionario.docx',self.data)
    def make(self,name,ref,key=('A','B'),**extra):
        return self.s.save_attempt(dict(config=asdict(ExamConfig(name=name,questions=2,reserves=0)),key=list(key),answers=['A','-'],key_source='Original',document_ref=ref,corrected=True,stage=3,mode='manual',**extra))
    def test_recover_exact_document_preserves_grade_and_date(self):
        a=self.make('Antiguo',self.ref); old=self.s.load_attempt(a); stamp=self.s.attempts()[0][1]; grade=completed_attempts(self.s.attempts())[0].result.grade
        self.assertEqual([x.id for x in missing_questionnaires(self.s)],[a]); self.assertEqual(recover_combined_questionnaires(self.s),([a],[]))
        new=self.s.load_attempt(a); ref=new.pop('questionnaire_ref'); self.assertEqual(old,new); self.assertEqual(stamp,self.s.attempts()[0][1]); self.assertEqual(grade,completed_attempts(self.s.attempts())[0].result.grade)
        self.assertEqual([q.number for q in QuestionnaireLibrary(self.s).load(ref)[2]],['1','2']); self.assertEqual(recover_combined_questionnaires(self.s),([],[])); self.assertEqual(missing_questionnaires(self.s),[])
    def test_no_recovery_if_key_differs_or_only_key(self):
        a=self.make('Distinto',self.ref,('B','B')); ref=self.s.archive_solution_document('Solo.docx',word('Respuestas correctas:','1. a','2. b')); b=self.make('Solo',ref); c=self.make('Sin original',None)
        before=self.s.attempts(); recovered,skipped=recover_combined_questionnaires(self.s); self.assertEqual(recovered,[]); self.assertEqual(len(skipped),3); self.assertEqual(before,self.s.attempts())
    def test_does_not_replace_already_imported_questions(self):
        q=Question('1','Enunciado revisado',{'A':'a','B':'b'},'Párrafo 1'); qref=QuestionnaireLibrary(self.s).archive('edit.docx',b'x',[q],[])
        a=self.make('Revisado',self.ref,questionnaire_ref=qref); before=self.s.load_attempt(a); self.assertEqual(recover_combined_questionnaires(self.s),([],[])); self.assertEqual(self.s.load_attempt(a),before)

    def test_explicit_decisions_survive_recovery(self):
        t=TopicLibrary(self.s).add('Tema.docx',word('Anorexia nerviosa y restricción alimentaria.'),'Tema')
        a=self.make('Antiguo',self.ref); self.s.replace_topic_links(a,{'1':dict(topic_id=t,topic_name='Tema',reference='Párrafo 1',method='manual')})
        self.assertEqual(recover_combined_questionnaires(self.s),([a],[]))
        self.assertEqual(set(self.s.topic_links()[a]),{'1'}); self.assertEqual(self.s.topic_links()[a]['1']['method'],'manual')
