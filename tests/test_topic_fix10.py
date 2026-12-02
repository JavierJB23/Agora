import unittest
from tempfile import TemporaryDirectory
from math import sqrt
import numpy as np
from agora.questionnaires import Question
from agora.topic_classifier import TopicIndex,Match
from agora.semantic_recovery import SemanticRecovery,DIM
from agora.semantic_contrast import PassageContrast
from test_semantic_v8 import FakeEncoder


def vector(combined,stem,answer):
    v=np.zeros(DIM,np.float32); v[:3]=[combined,stem,answer]
    v[3]=sqrt(max(0,1-sum(v[:3]**2))); return v


class ContrastTests(unittest.TestCase):
    def run_profile(self,duplicate=False,unrelated=False):
        # Synthetic passages and controlled vectors reproduce the reported score
        # profile, not the user's private syllabus or actual neural inference.
        q=Question('81','¿Para cuál de los siguientes trastornos está más indicado el entrenamiento de reversión del hábito?',{'A':'TOC','B':'Tricotilomanía','C':'Cleptomanía'},'1')
        fragments=[('a',str(i),f'Tricotilomanía. Intervención clínica {i} y descripción del caso.') for i in range(8)]
        fragments += [('b','1','Entrenamiento de relajación y modificaciones de hábitos.'),('c','1','Tratamiento de trastornos de ansiedad.')]
        if duplicate: fragments.append(('b','2','Tricotilomanía. Otro tratamiento.'))
        idx=TopicIndex(fragments,{'a':'A','b':'B','c':'C'},scoped=True)
        def fn(t):
            if t==q.stem+' '+q.options['B']: return [1,0,0]
            if t==q.stem: return [0,1,0]
            return [0,0,1]
        with TemporaryDirectory() as d:
            sr=SemanticRecovery(idx,d,FakeEncoder(fn))
            sr.rows=[('a',fragments[0][2]),('a',fragments[1][2]),('b',fragments[8][2]),('c',fragments[9][2])]
            sr.matrix=np.stack([vector(.631,.641 if not unrelated else .4,.296),vector(.3,.4,.405),vector(.58,.539 if not unrelated else .75,.337),vector(.58,.602,.382)])
            return sr.find(q,'B',Match('review'))
    def test_reported_score_profile(self):
        m=self.run_profile(); self.assertEqual(m.state,'topic',m.reason); self.assertEqual(m.candidates[0].topic_id,'a'); self.assertIn('convergente',m.reason)
    def test_repeated_answer_shared_stays_unlinked(self):
        self.assertEqual(self.run_profile(duplicate=True).state,'review')
    def test_subject_points_elsewhere_stays_unlinked(self):
        self.assertEqual(self.run_profile(unrelated=True).state,'review')
    def test_shared_passage_different_boundaries(self):
        common='El procedimiento de inspección de la estructura se realiza mediante un examen minucioso de todos los componentes y las conexiones visibles del conjunto.'
        rows=[('a',common),('b','Introducción '+common+' Observación final.'),('c','Método de evaluación distinto sin conexión con los anteriores.')]
        contrast=PassageContrast(rows); self.assertIn('b',contrast.shared_with(0)); self.assertNotIn('c',contrast.shared_with(0))
    def test_shared_only_cannot_break_tie(self):
        common='La inspección mediante partículas magnéticas permite localizar discontinuidades superficiales en materiales ferromagnéticos de una estructura metálica.'
        rows=[('a',common),('b',common)]
        idx=TopicIndex([(t,'1',s) for t,s in rows],{'a':'A','b':'B'},scoped=True)
        q=Question('1','¿Qué técnica detecta discontinuidades superficiales?',{'A':'Partículas magnéticas','B':'Ultrasonidos'},'1')
        with TemporaryDirectory() as d:
            m=SemanticRecovery(idx,d,FakeEncoder(lambda t:[1,0])).find(q,'A',Match('review'))
        self.assertEqual(m.state,'review'); self.assertIn('Pasajes compartidos',m.reason)
    def test_independent_evidence_can_break_shared_tie(self):
        common='La evaluación de la instalación incluye diversas técnicas de inspección de todos los equipos y materiales utilizados durante el proceso de fabricación.'
        a='La inspección por partículas magnéticas detecta discontinuidades superficiales en materiales ferromagnéticos por acumulación de partículas.'
        b='El examen de la soldadura por ultrasonidos mide reflexiones de ondas acústicas en el interior del metal.'
        rows=[('a',common),('b',common),('a',a),('b',b)]
        idx=TopicIndex([(t,str(i),s) for i,(t,s) in enumerate(rows)],{'a':'A','b':'B'},scoped=True)
        q=Question('1','¿Qué técnica detecta discontinuidades superficiales?',{'A':'Partículas magnéticas','B':'Ultrasonidos'},'1')
        ranked=[('a',(.80,.80,.80,.80,common)),('b',(.80,.80,.80,.80,common))]
        scores=np.array([[.80,.80,.80],[.80,.80,.80],[.78,.78,.78],[.60,.60,.60]])
        m=PassageContrast(rows).recover(idx,q,q.options['A'],scores,ranked,Match('review'),'')
        self.assertEqual(m.state,'topic',m.reason); self.assertEqual(m.candidates[0].topic_id,'a')
    def test_independent_evidence_does_not_assign_without_anchors(self):
        rows=[('a','Texto sin relación con la pregunta de otro ámbito.'),('b','Una explicación completamente distinta.')]
        idx=TopicIndex([(t,'1',s) for t,s in rows],{'a':'A','b':'B'})
        q=Question('1','¿Qué técnica detecta discontinuidades superficiales?',{'A':'Partículas magnéticas','B':'Ultrasonidos'},'1')
        ranked=[('a',(.80,.80,.80,.80,rows[0][1])),('b',(.65,.65,.65,.65,rows[1][1]))]
        m=PassageContrast(rows).recover(idx,q,q.options['A'],np.array([[.80,.80,.80],[.65,.65,.65]]),ranked,Match('review'),'')
        self.assertEqual(m.state,'review')

if __name__=='__main__': unittest.main()
