"""Conservative, offline retrieval. A textual match is not proof of an answer.
No external knowledge, network, generated explanations or inference from exam names.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
from math import log
import json, re
from .progress import normalize, completed_attempts
from .grading import ExamConfig
from .questionnaires import QuestionnaireLibrary

STOP=set('a al algo algunas algunos ante como con contra cual cuales cuando de del desde donde durante e el ella ellas ellos en entre era es esa esas ese eso esos esta estaba estas este esto estos ha han hasta hay la las le les lo los mas me mi mientras muy ni no nos o otra otras otro otros para pero por porque que quien se segun ser si sido sin sobre son su sus te toda todas todo todos tras tu un una unas uno unos y ya siguiente siguientes respecto relacion correcta incorrecta verdadero falsa falso senale senalar indique indicar pregunta respuesta respuestas opcion opciones afirma afirmacion afirmaciones refiere considera puede pueden trata caso casos'.split())

def words(s): return re.findall(r'[a-z0-9]+',normalize(s))
def terms(s): return [w for w in words(s) if w not in STOP and (len(w)>2 or w.isdigit())]
def phrase(s): return ' '.join(words(s))
NEG=re.compile(r'\b(?:incorrect[ao]s?|fals[ao]s?|excepto|no es|no se|no corresponde|no pertenece|no forma|no incluye|no constituye|no esta|no seria)\b')
GENERIC=re.compile(r'\b(?:todas las anteriores|ninguna de las anteriores|ambas|a y b|b y c|a y c|todas son|ninguna es)\b')

@dataclass(frozen=True)
class Candidate:
    topic_id:str
    topic_name:str
    reference:str
    excerpt:str
    score:float
    exact:bool
    anchors:int
    coverage:float
    stem_sequence:bool
    answer_coverage:float

@dataclass(frozen=True)
class Match:
    state:str
    candidates:tuple=()
    reason:str=''

class TopicIndex:
    def __init__(self, fragments, names):
        self.names=names; self.results={}; self.docs=[]; self.postings=defaultdict(list); self.df=Counter()
        for tid,ref,body in fragments:
            # Keep original text and reference. Break very long PDF pages into overlapping excerpts.
            tokens=list(re.finditer(r'\S+',body))
            for i in range(0,len(tokens),90):
                chunk=body[tokens[i].start():tokens[min(i+119,len(tokens)-1)].end()]
                bag=Counter(terms(chunk))
                if not bag: continue
                n=len(self.docs); self.docs.append((tid,ref,chunk,bag,phrase(chunk)))
                for term in bag: self.postings[term].append(n); self.df[term]+=1
                if i+120>=len(tokens): break
        self.idf={t:log(1+(len(self.docs)-n+.5)/(n+.5)) for t,n in self.df.items()}

    def find(self,q,solution):
        if q is None: return self._find(q,solution)
        key=(q.stem,tuple(q.options.items()),q.review,solution)
        if key not in self.results:
            if len(self.results)>=4000: self.results.clear()
            self.results[key]=self._find(q,solution)
        return self.results[key]

    def _find(self,q,solution):
        if q is None or not q.stem.strip(): return Match('missing',reason='No hay enunciado importado.')
        if q.review: return Match('review',reason='El enunciado necesita revisión antes de vincularse.')
        answer=q.options.get(solution,''); stem_terms=terms(q.stem); st=set(stem_terms); at=set(terms(answer)); p=phrase(answer)
        if not st or not self.docs: return Match('missing',reason='No hay texto suficiente en el temario importado.')
        weights={t:self.idf.get(t,0)*(1.3 if t in at else 1) for t in st|at}
        scores=defaultdict(float)
        for t,w in weights.items():
            for n in self.postings.get(t,()): scores[n]+=w
        if not scores: return Match('missing',reason='No se encontró información suficiente en los temas importados.')
        # Candidates are ranked by rare shared words, not by the exam title or response letter.
        best={}; total_st=sum(self.idf.get(t,6) for t in st) or 1
        sequences={tuple(stem_terms[i:i+3]) for i in range(len(stem_terms)-2)}
        total_at=sum(self.idf.get(t,6) for t in at) or 1
        for n in sorted(scores,key=lambda x:(-scores[x],x))[:100]:
            tid,ref,chunk,bag,norm=self.docs[n]; shared=st&bag.keys(); ans=at&bag.keys()
            anchors=len(shared); coverage=sum(self.idf.get(t,0) for t in shared)/total_st
            exact=bool(p and len(at)>=2 and (' '+p+' ') in (' '+norm+' '))
            if not (anchors>=3 and coverage>=.28 or exact and anchors>=2 and coverage>=.16): continue
            chunk_terms=terms(chunk); has_sequence=any(tuple(chunk_terms[i:i+3]) in sequences for i in range(len(chunk_terms)-2))
            score=scores[n]+(4 if exact else 0)+3*coverage+(4 if has_sequence else 0)
            cand=Candidate(tid,self.names[tid],ref,chunk,score,exact,anchors,coverage,has_sequence,sum(self.idf.get(t,0) for t in ans)/total_at)
            if tid not in best or score>best[tid].score: best[tid]=cand
        ranked=tuple(sorted(best.values(),key=lambda c:(-c.score,c.topic_id))[:5])
        if not ranked: return Match('missing',reason='No se encontró información suficiente en los temas importados.')
        top=ranked[0]; margin=top.score-(ranked[1].score if len(ranked)>1 else 0)
        substantive=(len(at)>=5 and top.anchors>=2 and sum(self.idf.get(t,0)>=4 for t in at)>=3) or (len(at)>=3 and top.coverage>=.30 and top.anchors>=3) or (len(at)>=2 and top.coverage>=.48 and top.anchors>=3) or (len(at)>=2 and top.stem_sequence and top.coverage>=.43 and top.anchors>=3)
        if (top.exact and top.anchors>=2 and substantive and margin>=max(3,top.score*.15)
                and not NEG.search(phrase(q.stem)) and not GENERIC.search(p)):
            return Match('strong',ranked,'Coincidencia textual fuerte; no demuestra por sí sola la respuesta.')
        if (len(at)>=2 and top.anchors>=3 and top.coverage>=.42 and top.answer_coverage>=.80
                and (top.stem_sequence or top.coverage>=.60) and top.score>=30
                and margin>=max(7,top.score*.20) and not NEG.search(phrase(q.stem)) and not GENERIC.search(p)):
            return Match('topic',ranked,'Tema localizado por coincidencia de términos del enunciado y la solución; la respuesta no está verificada por el texto.')
        return Match('review',ranked,'Hay texto relacionado, pero no suficiente para confirmar automáticamente el tema o fundamentar la respuesta.')


def library_state(storage):
    with storage.connection() as db:
        rows=db.execute('SELECT id,digest,name,number FROM study_topics ORDER BY id').fetchall()
    # Names are live in storage; changing a title also invalidates the search cache.
    return sha256(json.dumps(rows,ensure_ascii=False).encode()).hexdigest()

_CACHE={}
def get_index(storage,state=None):
    state=state or library_state(storage); key=str(storage.path)
    cached=_CACHE.get(key)
    if cached and cached[0]==state: return cached[1]
    with storage.connection() as db:
        names={i:n for i,n in db.execute('SELECT id,name FROM study_topics')}
        rows=db.execute('SELECT topic_id,reference,text FROM study_fragments ORDER BY topic_id,ordinal').fetchall()
    idx=TopicIndex(rows,names); _CACHE.clear(); _CACHE[key]=(state,idx); return idx


def signature(payload,state):
    from .topic_progress import source_identity
    return sha256(json.dumps(['08C4',state,source_identity(payload),payload.get('key')],ensure_ascii=False).encode()).hexdigest()


def exclusion_identity(payload,number):
    from .topic_progress import source_identity
    return json.dumps([source_identity(payload),number],ensure_ascii=False)


def sync_attempt(storage,aid,state=None,idx=None,force=False,progress=None):
    payload=storage.load_attempt(aid)
    if not payload or not payload.get('questionnaire_ref') or not payload.get('key_source'): return 0
    state=state or library_state(storage); sig=signature(payload,state)
    with storage.connection() as db:
        prev=db.execute('SELECT signature FROM topic_link_runs WHERE attempt_id=?',(aid,)).fetchone()
        excluded=dict(db.execute('SELECT question,identity FROM topic_link_exclusions WHERE attempt_id=?',(aid,)))
    if prev and prev[0]==sig and not force: return 0
    config=ExamConfig(**payload['config']); key=payload.get('key',[])
    if len(key)!=config.size: return 0
    qs={q.number:q for q in QuestionnaireLibrary(storage).load(payload['questionnaire_ref'])[2]}
    links={n:l for n,l in storage.topic_links(aid).get(aid,{}).items() if l.get('method','manual')=='manual'}
    if progress: progress(payload['config']['name'],0,len(key))
    idx=idx or get_index(storage,state)
    for i,solution in enumerate(key):
        if progress and i%15==0: progress(payload['config']['name'],i,len(key))
        n=config.number(i)
        if n in links or excluded.get(n)==exclusion_identity(payload,n) or solution not in config.letters: continue
        m=idx.find(qs.get(n),solution)
        if m.state in ('strong','topic'):
            c=m.candidates[0]; links[n]=dict(topic_id=c.topic_id,topic_name=c.topic_name,reference=c.reference,method='auto' if m.state=='strong' else 'auto_topic',answer=solution)
    storage.replace_topic_links(aid,links)
    with storage.connection() as db: db.execute('INSERT INTO topic_link_runs VALUES (?,?) ON CONFLICT(attempt_id) DO UPDATE SET signature=excluded.signature',(aid,sig))
    return len(links)


def sync_all(storage,force=False,progress=None):
    state=library_state(storage); idx=None; count=0
    for a in completed_attempts(storage.attempts()):
        count+=sync_attempt(storage,a.id,state,idx,force,progress)
    return count


def assign(storage,aid,number,tid,reference=''):
    """A human-confirmed topic, optionally with a selected real reference."""
    from .topics import TopicLibrary
    entries={t['id']:t for t in TopicLibrary(storage).entries()}
    if tid not in entries: raise ValueError('El tema ya no existe.')
    if reference and reference not in {f.reference for f in TopicLibrary(storage).fragments(tid)}: raise ValueError('La referencia no existe.')
    links=storage.topic_links(aid).get(aid,{})
    links[number]=dict(topic_id=tid,topic_name=entries[tid]['name'],reference=reference,method='manual')
    storage.replace_topic_links(aid,links)
    with storage.connection() as db: db.execute('DELETE FROM topic_link_exclusions WHERE attempt_id=? AND question=?',(aid,number))


def unassign(storage,aid,number):
    links=storage.topic_links(aid).get(aid,{}); links.pop(number,None); storage.replace_topic_links(aid,links)
    payload=storage.load_attempt(aid)
    with storage.connection() as db: db.execute('INSERT INTO topic_link_exclusions VALUES (?,?,?) ON CONFLICT(attempt_id,question) DO UPDATE SET identity=excluded.identity',(aid,number,exclusion_identity(payload,number)))
    # Explicit rejection survives re-indexing until question source changes or user confirms a new link.
