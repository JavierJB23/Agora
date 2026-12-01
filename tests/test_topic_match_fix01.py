"""08C FIX01 regressions: corpus-level topic attribution, traceable context, legacy recovery."""
import unittest
from dataclasses import asdict
from tempfile import TemporaryDirectory
from agora.topic_match import TopicIndex,recover_combined_questionnaires,sync_all,missing_questionnaires
from agora.questionnaires import Question,QuestionnaireLibrary
from agora.storage import Storage
from agora.grading import ExamConfig
from agora.topics import TopicLibrary
from agora.progress import completed_attempts
from test_topics import word

class CorpusTests(unittest.TestCase):
    def setUp(self):
        self.fragments=[('a','Párrafo 1','Trastorno de ansiedad por separación. Síntomas y diagnóstico.'),('a','Párrafo 2','El trastorno de ansiedad por separación puede aparecer en niños y adultos.'),('a','Párrafo 3','En adultos la ansiedad por separación tiene comorbilidad con trastornos depresivos.'),('a','Párrafo 4','La ansiedad por separación también se asocia a trastornos de personalidad.'),('b','Párrafo 1','Anorexia nerviosa y trastornos de la conducta alimentaria.'),('b','Párrafo 2','La anorexia nerviosa se caracteriza por restricción alimentaria y pérdida de peso.'),('b','Párrafo 3','La gravedad se determina mediante el índice de masa corporal.'),('b','Párrafo 4','La anorexia nerviosa requiere tratamiento multidisciplinar.')]
        self.idx=TopicIndex(self.fragments,{'a':'Tema A','b':'Tema B'})
    def test_generic_answer_uses_topic_not_letter(self):
        q=Question('1','¿Con qué trastornos es comórbido el trastorno de ansiedad por separación en adultos?',{'A':'Trastornos depresivos','B':'Trastornos de personalidad','C':'Ambas son correctas'},'Página 1')
        m=self.idx.find(q,'C'); self.assertEqual(m.state,'topic'); self.assertEqual(m.candidates[0].topic_id,'a'); self.assertIn('no ha sido demostrada',m.reason)
        self.assertIn((m.candidates[0].topic_id,m.candidates[0].reference,m.candidates[0].excerpt),self.fragments)
    def test_negative_question_can_identify_subject_without_verifying(self):
        q=Question('1','¿Cuál NO es una característica de la anorexia nerviosa?',{'A':'Restricción alimentaria','B':'Aumento de peso','C':'Pérdida de peso'},'Página 1')
        m=self.idx.find(q,'B'); self.assertEqual(m.state,'topic'); self.assertEqual(m.candidates[0].topic_id,'b'); self.assertIn('no ha sido demostrada',m.reason)
    def test_missing_topic_and_ambiguous_documents(self):
        q=Question('1','¿Cuál es el plazo de presentación de recursos de alzada?',{'A':'Cinco días','B':'Diez meses','C':'Un año'},'Página 1')
        self.assertNotIn(self.idx.find(q,'A').state,('topic','strong'))
        idx=TopicIndex([('a',r,t) for _,r,t in self.fragments]+[('b',r,t) for _,r,t in self.fragments],{'a':'a','b':'b'})
        q=Question('1','¿Qué caracteriza a la anorexia nerviosa?',{'A':'Restricción alimentaria','B':'Otra respuesta'},'Página 1')
        self.assertNotIn(idx.find(q,'A').state,('topic','strong'))
    def test_context_is_literal_and_within_topic(self):
        idx=TopicIndex([('a','Párrafo 1','Tratamiento para insomnio según Pérez: eficacia de tipo uno.'),('a','Párrafo 2','Programa multicomponente'),('b','Párrafo 1','Otros tratamientos.')],{'a':'A','b':'B'})
        q=Question('1','Según Pérez, ¿qué tratamiento tiene eficacia de tipo uno para el insomnio?',{'A':'Programa multicomponente','B':'Otro tratamiento'},'Página 1')
        m=idx.find(q,'A'); self.assertTrue(m.candidates); self.assertEqual(m.candidates[0].topic_id,'a'); self.assertTrue(idx.context_has_answer(m.candidates[0],q.options['A']))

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
        from agora.topic_match import assign,unassign
        t=TopicLibrary(self.s).add('Tema.docx',word('Anorexia nerviosa y restricción alimentaria.'),'Tema')
        a=self.make('Antiguo',self.ref); assign(self.s,a,'1',t,'Párrafo 1'); unassign(self.s,a,'2')
        self.assertEqual(recover_combined_questionnaires(self.s),([a],[])); sync_all(self.s,force=True)
        self.assertEqual(set(self.s.topic_links()[a]),{'1'}); self.assertEqual(self.s.topic_links()[a]['1']['method'],'manual')
