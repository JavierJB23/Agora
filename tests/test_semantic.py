import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
import numpy as np
from agora.semantic import SemanticIndex,windows,Window
from agora.topic_match import TopicIndex,Match,Candidate
from agora.questionnaires import Question

BODY='El tratamiento psicológico del trastorno obsesivo compulsivo es la exposición con prevención de respuesta.'
Q=Question('1','¿Cuál es el tratamiento psicológico del trastorno obsesivo compulsivo?',{'A':'Exposición con prevención de respuesta','B':'Relajación muscular','C':'Entrenamiento físico'},'Página 1')
FRAGS=[('a','Párrafo 1',BODY),('a','Párrafo 2','La intervención permite afrontar obsesiones sin realizar rituales.'),('b','Párrafo 1','El impuesto municipal grava bienes inmuebles.')]
NAMES={'a':'Tema A','b':'Tema B'}

class FakeEncoder:
    def __init__(self): self.calls=[]
    def encode(self,texts,kind):
        self.calls.append((kind,tuple(texts))); v=np.zeros((len(texts),384),np.float32)
        for i,t in enumerate(texts): v[i,1 if 'impuesto' in t else 0]=1
        return v

class FakeSearch:
    def __init__(self,results): self.results=results
    def search(self,*args): return self.results

class SemanticTests(unittest.TestCase):
    def test_windows_are_original_and_do_not_mix_documents(self):
        groups=windows(FRAGS); self.assertEqual(len(groups['a']),1); self.assertEqual(groups['a'][0].parts,tuple((r,t) for tid,r,t in FRAGS if tid=='a')); self.assertEqual(groups['b'][0].topic_id,'b')
        body=' '.join('palabra'+str(i) for i in range(500)); items=windows([('x','Página 1',body)])['x']; self.assertGreater(len(items),1)
        for w in items:
            for ref,chunk in w.parts: self.assertEqual(ref,'Página 1'); self.assertIn(chunk,body); self.assertLessEqual(len(chunk.split()),160)
    def test_cache_survives_restart_and_changed_document_reindexed(self):
        with TemporaryDirectory() as d:
            e=FakeEncoder(); idx=SemanticIndex(FRAGS,NAMES,d,encoder=e); self.assertEqual(len(e.calls),2); self.assertEqual(idx.search(Q.stem,Q.options['A'],list(Q.options.values()))[0][0].topic_id,'a')
            e=FakeEncoder(); SemanticIndex(FRAGS,NAMES,d,encoder=e); self.assertEqual(e.calls,[])
            changed=FRAGS+[('a','Párrafo 3','Texto nuevo.')]; SemanticIndex(changed,NAMES,d,encoder=e); self.assertEqual(len(e.calls),1); self.assertIn('Texto nuevo.',' '.join(e.calls[0][1])); self.assertNotIn('impuesto',' '.join(e.calls[0][1]))
            for p in Path(d).glob('*.npy'): p.write_bytes(b'broken')
            e=FakeEncoder(); SemanticIndex(FRAGS,NAMES,d,encoder=e); self.assertEqual(len(e.calls),2)
    def test_semantic_consensus_retains_real_source_and_never_proves_answer(self):
        idx=TopicIndex(FRAGS,NAMES); idx.semantic=FakeSearch([(Window('a',(('Párrafo 1',BODY),('Párrafo 2',FRAGS[1][2]))),.90,.89),(Window('b',(('Párrafo 1',FRAGS[2][2]),)),.70,.69)])
        m=idx.find(Q,'A'); self.assertEqual(m.state,'topic'); self.assertEqual(m.candidates[0].topic_id,'a'); self.assertEqual(m.candidates[0].evidence[1],('Párrafo 2',FRAGS[1][2])); self.assertIn('no ha sido demostrada',m.reason)
    def test_disagreement_and_semantic_only_never_auto_assign(self):
        idx=TopicIndex(FRAGS,NAMES); idx.semantic=FakeSearch([(Window('b',(('Párrafo 1',FRAGS[2][2]),)),.99,.99),(Window('a',(('Párrafo 1',BODY),)),.72,.72)])
        self.assertEqual(idx.find(Q,'A').state,'review')
        q=Question('2','¿Qué es la relatividad general?',{'A':'Curvatura espaciotemporal','B':'Otra respuesta'},'Página 1')
        self.assertNotIn(idx.find(q,'A').state,('topic','strong'))
    def test_negative_and_review_pending(self):
        idx=TopicIndex(FRAGS,NAMES); idx.semantic=FakeSearch([(Window('a',(('Párrafo 1',BODY),)),.92,.91)])
        q=Question('1',Q.stem,Q.options,'Página 1',True); self.assertEqual(idx.find(q,'A').state,'review')
        self.assertEqual(idx.find(None,'A').state,'missing')
    def test_close_semantic_topics_do_not_auto_assign(self):
        idx=TopicIndex(FRAGS,NAMES); idx.semantic=FakeSearch([(Window('a',(('Párrafo 1',BODY),)),.90,.90),(Window('b',(('Párrafo 1',BODY),)),.899,.90)])
        self.assertEqual(idx.find(Q,'A').state,'review')

    def test_paraphrase_can_surface_real_reference_without_automatic_assignment(self):
        idx=TopicIndex(FRAGS,NAMES); idx.semantic=FakeSearch([(Window('a',(('Párrafo 1',BODY),)),.90,.88),(Window('b',(('Párrafo 1',FRAGS[2][2]),)),.70,.69)])
        q=Question('3','¿Qué intervención ayuda a afrontar obsesiones sin realizar rituales?',{'A':'Exposición con prevención de respuesta','B':'Relajación muscular'},'Página 1')
        m=idx.hybrid(q,'A',Match('missing')); self.assertEqual(m.state,'review'); self.assertEqual(m.candidates[0].excerpt,BODY)
