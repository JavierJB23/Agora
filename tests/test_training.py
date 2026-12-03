import random, unittest
from dataclasses import asdict
from tempfile import TemporaryDirectory
from agora.storage import Storage
from agora.grading import ExamConfig,evaluate
from agora.questionnaires import Question,QuestionnaireLibrary
from agora.topics import TopicLibrary,Extracted,Fragment
from agora.training import bank,eligible,generate,TrainingStore,TrainingDraft,training_limits,finish,questions_for,progress_groups,topic_labels,topic_availability,training_date
from agora.topic_classifier import sync_all

class TrainingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.s=Storage(self.tmp.name)
        lib=TopicLibrary(self.s)
        self.a=lib.add('Tema 1.pdf',b'a','Astronomía','1',extracted=Extracted((Fragment('Página 1','Marte es un planeta. El Sol es una estrella.'),),'ready'))
        self.b=lib.add('Tema 2.pdf',b'b','Derecho','2',extracted=Extracted((Fragment('Página 1','El parlamento ejerce la potestad legislativa.'),),'ready'))
        self.qs=[Question('1','¿Qué planeta es rojo?',{'A':'Marte','B':'Venus','C':'Júpiter'},'P1'),Question('2','¿Qué es el Sol?',{'A':'Planeta','B':'Estrella','C':'Cometa'},'P1'),Question('3','¿Quién legisla?',{'A':'Parlamento','B':'Banco','C':'Policía'},'P1')]
        self.aid=self.attempt('Examen',self.qs,['A','B','A'],['B','B','-'])
        for n,t in [('1',self.a),('2',self.a),('3',self.b)]: self.s.assign_topic(self.aid,n,t)
    def attempt(self,name,qs,key,answers):
        c=ExamConfig(name=name,questions=len(qs),reserves=0)
        ref=QuestionnaireLibrary(self.s).archive(name+'.pdf',name.encode(),qs,[])
        return self.s.save_attempt(dict(config=asdict(c),key=key,answers=answers,key_source='official.pdf',questionnaire_ref=ref,mode='manual',corrected=True,stage=3))
    def test_topic_availability_matches_generation(self):
        items=bank(self.s)
        self.assertEqual(topic_availability(items,3,['Acierto','Error','En blanco']),{self.a:2,self.b:1})
        self.assertEqual(topic_availability(items,3,['Error']),{self.a:1})
        self.assertEqual(topic_availability(items,4,['Error']),{})
        self.assertEqual(topic_availability(items,3,[]),{})
        items[0]['topic_id']=''
        self.assertEqual(sum(topic_availability(items,3,['Acierto','Error','En blanco']).values()),3)
        self.assertEqual(topic_availability(items,3,['Acierto','Error','En blanco'])[''],1)
    def test_training_date_local_display(self):
        from datetime import datetime
        stamp='2026-12-03T17:23:58.414394+00:00'
        expected=datetime.fromisoformat(stamp).astimezone().strftime('%d/%m/%Y · %H:%M')
        self.assertEqual(training_date(stamp),expected)
        self.assertRegex(training_date(stamp),r'^\d{2}/\d{2}/\d{4} · \d{2}:\d{2}$')
        self.assertEqual(training_date('invalid'),'Fecha no disponible')
    def test_filters_and_mix(self):
        items=bank(self.s); self.assertEqual(len(items),3)
        self.assertEqual(len(eligible(items,self.a,3,['Error','Acierto'])),2)
        self.assertEqual(len(eligible(items,'',3,['En blanco'])),1)
        self.assertEqual(len(eligible(items,'',4,['Error','Acierto','En blanco'])),0)
        c=ExamConfig(name='Práctica',questions=2,reserves=1)
        p=generate(items,c,rng=random.Random(12)); self.assertEqual(set(questions_for(p)),{'1','2','R1'}); self.assertEqual(len({x['question']['stem'] for x in p['items']}),3)
        self.assertEqual({x['topic_id'] for x in p['items']},{self.a,self.b})
        for i,x in enumerate(p['items']): self.assertEqual(x['solution'],p['key'][i])
    def test_insufficient_never_invents(self):
        with self.assertRaisesRegex(ValueError,'Solo hay 2'):
            generate(bank(self.s),ExamConfig(questions=3,reserves=0),self.a)
    def test_dedup_latest_and_conflict(self):
        self.attempt('Repetido',[self.qs[0]],['A'],['A'])
        items=bank(self.s); self.assertEqual(len(items),3); self.assertEqual(next(x for x in items if x['question']['stem']==self.qs[0].stem)['status'],'Acierto')
        self.attempt('Inconsistente',[self.qs[0]],['B'],['A'])
        self.assertEqual(len(bank(self.s)),2)
    def test_skip_review_and_invalid_option(self):
        self.attempt('Dudoso',[Question('1','Otro',{'A':'A','B':'B','C':'C'},'P1',True)],['A'],['A'])
        self.attempt('Sin opción',[Question('1','Otro',{'A':'A','B':'B'},'P1')],['C'],['A'])
        self.assertEqual(len(bank(self.s)),3)
    def test_snapshot_and_reserves(self):
        store=TrainingStore(self.s); c=ExamConfig(questions=2,reserves=1,penalty='1/2'); p=generate(bank(self.s),c,rng=random.Random(3)); sid=store.save(p)
        p['answers']=['X',p['key'][1],p['key'][2]]; store.save(p,sid)
        self.assertFalse(TrainingStore(self.s).entries()[0][2]['corrected'])
        p=finish(p); store.save(p,sid); result=evaluate(c,p['key'],p['answers']); self.assertEqual(result.correct,2); self.assertEqual(result.reserve_used,1)
        self.s.delete_attempt(self.aid); saved=TrainingStore(self.s).entries()[0][2]; self.assertEqual(len(questions_for(saved)),3); self.assertTrue(saved['corrected']); self.assertEqual(self.s.attempts(),[])
    def test_blank_and_separate_history(self):
        p=finish(generate(bank(self.s),ExamConfig(questions=2,reserves=0)))
        store=TrainingStore(self.s); store.save(p); self.assertEqual(evaluate(ExamConfig(**p['config']),p['key'],p['answers']).blank,2)
        self.assertEqual(len(self.s.attempts()),1)
    def test_manual_assignment_preserved_and_validated(self):
        self.s.assign_topic(self.aid,'1',self.b); sync_all(self.s,force=True)
        link=self.s.topic_links(self.aid)[self.aid]['1']; self.assertEqual(link['topic_id'],self.b); self.assertEqual(link['method'],'manual')
        with self.assertRaises(ValueError): self.s.assign_topic(self.aid,'1','absent')
        with self.assertRaises(ValueError): self.s.assign_topic(self.aid,'99',self.a)
        self.assertEqual(len(self.s.topic_links(self.aid)[self.aid]),3)
        TopicLibrary(self.s).delete(self.b); self.assertNotIn('1',self.s.topic_links(self.aid)[self.aid])

    def test_multiple_topics_and_snapshot(self):
        items=bank(self.s)
        self.assertEqual(len(eligible(items,{self.a,self.b},3,['Error','Acierto','En blanco'])),3)
        self.assertEqual(len(eligible(items,[self.a,'missing'],3,['Error'])),1)
        self.assertEqual(eligible(items,['missing'],3,['Error','Acierto','En blanco']),[])
        p=generate(items,ExamConfig(name='Mi nombre',questions=2,reserves=1),{self.a,self.b},rng=random.Random(12)); self.assertEqual(set(p['topic']),{self.a,self.b}); self.assertEqual(set(topic_labels(p).values()),{'Astronomía','Derecho'}); sid=TrainingStore(self.s).save(p); self.assertEqual(TrainingStore(self.s).entries()[0][2],p)
    def test_progress_distinguishes_blank_pending_and_reserve(self):
        p=generate(bank(self.s),ExamConfig(questions=2,reserves=1),rng=random.Random(12)); p['answers']=['','-','X']; self.assertEqual(progress_groups(p),{'pending':[(0,'1')],'blank':[(1,'2')],'answered':[],'annulled':[(2,'R1')]}); p['answers'][0]='A'; self.assertEqual(progress_groups(p)['answered'],[(0,'1')])
    def test_legacy_general_and_topic_labels(self):
        p=generate(bank(self.s),ExamConfig(questions=1,reserves=0),self.a); self.assertEqual(p['topic'],self.a); p['items'][0].pop('topic_name'); self.assertEqual(topic_labels(p),{'1':'Sin tema vinculado'})

    def test_explicit_save_and_discard_preserves_last_snapshot(self):
        store=TrainingStore(self.s); p=generate(bank(self.s),ExamConfig(questions=2,reserves=1)); draft=TrainingDraft(store,None,p)
        self.assertTrue(draft.dirty); draft.payload['answers'][0]='A'; self.assertEqual(store.entries(),[])
        sid=draft.save(); self.assertFalse(draft.dirty); draft.payload['answers'][1]='-'; draft.payload['cursor']=1; self.assertTrue(draft.dirty)
        saved=store.entries()[0][2]; self.assertEqual(saved['answers'],['A','','']); self.assertEqual(saved['cursor'],0)
        resumed=TrainingDraft(store,sid,saved); self.assertFalse(resumed.dirty); resumed.payload['answers'][1]='B'; resumed.save(); self.assertEqual(len(store.entries()),1); self.assertEqual(store.entries()[0][2]['answers'],['A','B',''])
    def test_finish_without_prior_save_and_save_failure(self):
        store=TrainingStore(self.s); draft=TrainingDraft(store,None,generate(bank(self.s),ExamConfig(questions=2,reserves=0)))
        from unittest.mock import patch
        with patch.object(store,'save',side_effect=OSError('disco')):
            with self.assertRaises(OSError): draft.save()
        self.assertIsNone(draft.sid); self.assertTrue(draft.dirty); self.assertEqual(store.entries(),[])
        draft.save(finish(draft.payload)); self.assertTrue(store.entries()[0][2]['corrected']); self.assertFalse(draft.dirty)
    def test_dynamic_limits_share_bank(self):
        self.assertEqual(training_limits(5),(5,4)); self.assertEqual(training_limits(5,2),(3,4)); self.assertEqual(training_limits(5,99),(1,4)); self.assertEqual(training_limits(1),(1,0)); self.assertEqual(training_limits(0),(0,0)); self.assertEqual(training_limits(650,100),(500,100))
