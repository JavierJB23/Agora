"""Require real inference and a basic Spanish paraphrase ranking before build."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from agora.semantic_recovery import Encoder

def check():
    model=Encoder()
    vectors=model.encode(['El corazón bombea sangre por el organismo.', 'El músculo cardíaco impulsa la sangre por el cuerpo.', 'La órbita de Saturno alrededor del Sol.', 'El corazón bombea sangre por el organismo.'])
    if vectors.shape!=(4,384) or float(vectors[0]@vectors[3])<.98 or float(vectors[0]@vectors[1])<=float(vectors[0]@vectors[2])+.05:
        raise RuntimeError('La inferencia semántica no distingue una paráfrasis de un texto ajeno')
    from tempfile import TemporaryDirectory
    from agora.topic_classifier import TopicIndex,Match
    from agora.questionnaires import Question
    from agora.semantic_recovery import SemanticRecovery
    with TemporaryDirectory() as folder:
        idx=TopicIndex([('a','1','El corazón impulsa la sangre por el organismo. Su función es mantener la circulación sanguínea.'),('b','1','Saturno es un planeta del sistema solar rodeado de anillos de hielo.')],{'a':'Circulación','b':'Astronomía'})
        q=Question('1','¿Qué órgano bombea la sangre por el cuerpo?',{'A':'El corazón','B':'La piel','C':'El pulmón'},'1')
        m=SemanticRecovery(idx,folder,model).find(q,'A',Match('review'))
        if m.state!='topic' or m.candidates[0].topic_id!='a':
            raise RuntimeError('La recuperación semántica real no supera el caso básico: '+m.reason)
    print('MiniLM local: inferencia, contraste y recuperación semántica correctos')
if __name__=='__main__': check()
