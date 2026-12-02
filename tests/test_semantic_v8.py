import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
import numpy as np
from agora.questionnaires import Question
from agora.topic_classifier import TopicIndex,Match
from agora.semantic_recovery import SemanticRecovery,cached_vectors,passages,DIM

class FakeEncoder:
    """Deterministic stand-in to test control flow, NOT neural quality."""
    def __init__(self, fn): self.fn=fn; self.calls=0
    def encode(self,texts):
        self.calls+=1
        v=np.zeros((len(texts),DIM),np.float32)
        for i,t in enumerate(texts):
            x=self.fn(t); v[i,:len(x)]=x
        return v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-8)

class SemanticRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.d=TemporaryDirectory(); self.addCleanup(self.d.cleanup)
        self.idx=TopicIndex([('a','1','El músculo cardíaco impulsa el fluido sanguíneo.'),('b','1','El planeta Saturno tiene anillos de hielo.')],{'a':'Cardiología','b':'Astronomía'},scoped=True)
        self.q=Question('1','¿Qué órgano distribuye líquido vital?',{'A':'Corazón','B':'Saturno','C':'Urano'},'1')
        self.prev=Match('review')
    def test_recovers_paraphrase_without_exact_words(self):
        model=FakeEncoder(lambda t: [0,1] if 'Saturno' in t else [1,0])
        self.idx.semantic=SemanticRecovery(self.idx,self.d.name,model)
        with patch.object(self.idx,'_scoped_subject',return_value=None),patch.object(self.idx,'_find',return_value=self.prev),patch.object(self.idx,'_lexical_fallback',return_value=self.prev),patch.object(self.idx,'_passage_recovery',return_value=self.prev):
            m=self.idx.find(self.q,'A')
        self.assertEqual(m.state,'topic'); self.assertEqual(m.candidates[0].topic_id,'a')
    def test_tied_topics_stay_unlinked(self):
        model=FakeEncoder(lambda t:[1,0])
        m=SemanticRecovery(self.idx,self.d.name,model).find(self.q,'A',self.prev)
        self.assertEqual(m.state,'review'); self.assertIn('margen',m.reason)
    def test_unrelated_question_stays_unlinked(self):
        model=FakeEncoder(lambda t:[1,0,0] if 'cardíaco' in t else [0,1,0] if 'anillos' in t else [0,0,1])
        self.assertEqual(SemanticRecovery(self.idx,self.d.name,model).find(self.q,'A',self.prev).state,'review')
    def test_single_scope_is_not_positive_evidence(self):
        idx=TopicIndex([('a','1','Texto ajeno')],{'a':'A'},scoped=True)
        model=FakeEncoder(lambda t:[1,0]); self.assertEqual(SemanticRecovery(idx,self.d.name,model).find(self.q,'A',self.prev),self.prev); self.assertEqual(model.calls,0)
    def test_no_missing_official_answer(self):
        model=FakeEncoder(lambda t:[1,0]); self.assertEqual(SemanticRecovery(self.idx,self.d.name,model).find(self.q,'D',self.prev),self.prev); self.assertEqual(model.calls,0)
    def test_negative_does_not_encode_selected_distractor(self):
        seen=[]
        def fn(t):
            seen.append(t); return [1,0] if 'Saturno' not in t else [0,1]
        q=Question('1','¿Cuál NO es una característica del corazón?',{'A':'Saturno','B':'Bombea','C':'Sangre'},'1')
        m=SemanticRecovery(self.idx,self.d.name,FakeEncoder(fn)).find(q,'A',self.prev)
        self.assertEqual(m.candidates[0].topic_id,'a'); self.assertTrue(all('Saturno' not in t for t in seen[-2:]))
    def test_disk_cache_reuses_and_adds_only_new(self):
        model=FakeEncoder(lambda t:[1,0]); x=cached_vectors(self.d.name,['a','b'],model); self.assertEqual(model.calls,1)
        y=cached_vectors(self.d.name,['a','b'],model); self.assertEqual(model.calls,1); np.testing.assert_array_equal(x,y)
        cached_vectors(self.d.name,['a','c'],model); self.assertEqual(model.calls,2)
    def test_passages_keep_topic_boundaries(self):
        rows=passages(self.idx); self.assertEqual(len(rows),2); self.assertTrue(all('Saturno' not in text for tid,text in rows if tid=='a'))
    def test_force_refresh_removes_memory_index(self):
        from agora.storage import Storage
        from agora.topic_classifier import get_index,sync_all
        storage=Storage(self.d.name); old=get_index(storage)
        with TemporaryDirectory() as other:
            foreign=Storage(other); other_index=get_index(foreign)
            # get_index may evict other library entries by design; explicitly
            # refresh our current one and check a new object is constructed.
            old=get_index(storage); sync_all(storage,force=True)
            self.assertIsNot(old,get_index(storage))
    def test_model_failure_leaves_previous_result(self):
        from agora import semantic_recovery as sr
        class Broken:
            def encode(self,texts): raise RuntimeError('test error')
        with patch.object(sr,'_error',''):
            self.assertEqual(SemanticRecovery(self.idx,self.d.name,Broken()).find(self.q,'A',self.prev),self.prev)
            self.assertIn('test error',sr.status())

if __name__=='__main__': unittest.main()
