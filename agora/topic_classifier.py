"""Offline topic classifier. Passage evidence is internal only; persist topic identity, not answer references.
No external model, network, generated explanations or inference from exam names.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
from math import log
import json, re
from sys import intern
from pathlib import Path
from io import BytesIO
from .progress import normalize, completed_attempts
from .grading import ExamConfig
from .questionnaires import QuestionnaireLibrary

STOP=set('a al algo algunas algunos ante como con contra cual cuales cuando de del desde donde durante e el ella ellas ellos en entre era es esa esas ese eso esos esta estaba estas este esto estos ha han hasta hay la las le les lo los mas me mi mientras muy ni no nos o otra otras otro otros para pero por porque que quien se segun ser si sido sin sobre son su sus te toda todas todo todos tras tu un una unas uno unos y ya siguiente siguientes respecto relacion correcta incorrecta verdadero falsa falso senale senalar indique indicar pregunta respuesta respuestas opcion opciones afirma afirmacion afirmaciones refiere considera puede pueden trata caso casos'.split())

def words(s):
    # Repair discretionary PDF line-break hyphenation and invisible soft hyphens.
    s=re.sub(r'(?<=[^\W\d_])[-\u2010]\s*\n\s*(?=[^\W\d_])','',str(s)).replace('\u00ad','')
    return re.findall(r'[a-z0-9]+',normalize(s))
def terms(s): return [w for w in words(s) if w not in STOP and (len(w)>2 or w.isdigit())]
def concept_terms(s):
    # Light plural normalization, independent of subject and document names.
    return [intern(w[:-2] if len(w)>5 and w.endswith('es') else w[:-1] if len(w)>4 and w.endswith('s') else w) for w in terms(s)]

def lexical_root(w):
    """Conservative Spanish morphology for retrieval, not a linguistic parser."""
    for suffix in ('izaciones','izacion','amientos','amiento','imientos','imiento','aciones','acion','idades','idad','mente','ativos','ativas','ativo','ativa','icos','icas','ico','ica','ivos','ivas','ivo','iva','ados','adas','ado','ada','idos','idas','ido','ida'):
        if w.endswith(suffix) and len(w)-len(suffix)>=4: return w[:-len(suffix)]
    if len(w)>5 and w.endswith('es') and w[-3] not in 'aeiou': return w[:-2]
    if len(w)>4 and w.endswith('s'): w=w[:-1]
    if len(w)>4 and w[-1] in 'aoe': w=w[:-1]
    return w

def lexical_terms(s):
    return [intern(lexical_root(w)) for w in terms(s) if not w.isdigit() and len(w)>=4]

def lexical_grams(s):
    w=lexical_terms(s)
    return set((x,) for x in w)|set(zip(w,w[1:]))

def concepts(s):
    w=concept_terms(s)
    return (tuple(w[i:i+n]) for n in (1,2,3) for i in range(len(w)-n+1))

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
        self.topic_counts=defaultdict(Counter); self.topic_lengths=Counter(); self.topic_docs=defaultdict(list); self.concept_cache={}; self.lexical=defaultdict(Counter); self.lexical_df=Counter()
        for tid,ref,body in fragments:
            self.lexical[tid].update(lexical_grams(body)); self.topic_counts[tid].update(concepts(body)); self.topic_lengths[tid]+=len(concept_terms(body))
            # Keep original text and reference. Break very long PDF pages into overlapping excerpts.
            tokens=list(re.finditer(r'\S+',body))
            for i in range(0,len(tokens),90):
                chunk=body[tokens[i].start():tokens[min(i+119,len(tokens)-1)].end()]
                bag=Counter(terms(chunk))
                if not bag: continue
                n=len(self.docs); self.docs.append((tid,ref,chunk,bag,phrase(chunk))); self.topic_docs[tid].append(n)
                for term in bag: self.postings[term].append(n); self.df[term]+=1
                if i+120>=len(tokens): break
        for bag in self.lexical.values(): self.lexical_df.update(bag.keys())
        self.idf={t:log(1+(len(self.docs)-n+.5)/(n+.5)) for t,n in self.df.items()}

    def find(self,q,solution):
        if q is None: return self._find(q,solution)
        key=(q.stem,tuple(q.options.items()),q.review,solution)
        if key not in self.results:
            if len(self.results)>=4000: self.results.clear()
            result=self._find(q,solution)
            # The legacy ranking can be dominated by a long distractor. Require
            # actual evidence from the stem or official answer before accepting it.
            if result.state in ('strong','topic') and result.candidates:
                tid=result.candidates[0].topic_id
                direct=lexical_grams(q.stem)|lexical_grams(q.options.get(solution,''))
                raw=set(concepts(q.stem))|set(concepts(q.options.get(solution,'')))
                if not any(self.lexical[tid][g] for g in direct) and not any(self.topic_counts[tid][g] for g in raw):
                    result=Match('review',result.candidates,'Coincidencia solo con alternativas no oficiales.')
            if result.state not in ('strong','topic'): result=self._lexical_fallback(q,solution,result)
            self.results[key]=result
        return self.results[key]

    def _lexical_fallback(self,q,solution,previous):
        """Rank document-wide evidence, independently of exact passage boundaries.

        Only recover uncertain cases with distinctive stem/official-answer evidence;
        distractors may support a result but cannot determine it on their own.
        """
        if q.review or not q.stem.strip() or solution not in q.options or len(self.lexical)<2: return previous
        answer=q.options[solution]; st=lexical_grams(q.stem); at=lexical_grams(answer)
        if GENERIC.search(phrase(answer)): at=set()
        opts=set().union(*(lexical_grams(v) for k,v in q.options.items() if k!=solution)) if q.options else set()
        query=st|at
        if len({g for g in query if len(g)==1})<2: return previous
        N=len(self.lexical)
        def weight(g):
            df=self.lexical_df[g]
            return (log(1+(N-df+.5)/(df+.5)) if df else 0)*(1.7 if len(g)==2 else 1)
        def evidence(bag,gs): return sum(weight(g)*(1+.12*min(3,log(bag[g]))) for g in gs if bag[g])
        scores=[]
        for tid,bag in self.lexical.items():
            direct=evidence(bag,st)+.85*evidence(bag,at-st)
            auxiliary=min(direct*.20,.15*evidence(bag,opts-query))
            scores.append((direct+auxiliary,tid,direct))
        scores.sort(key=lambda x:(-x[0],x[1])); score,tid,direct=scores[0]; runner=scores[1][0]; bag=self.lexical[tid]
        matched={g for g in query if bag[g]}; exclusive={g for g in matched if self.lexical_df[g]==1}; unigrams={g for g in matched if len(g)==1}
        unique_words={g for g in exclusive if len(g)==1}; unique_phrase=any(len(g)==2 for g in exclusive)
        denom=sum(weight(g) for g in query) or 1
        coverage=sum(weight(g) for g in matched)/denom
        # Unknown vocabulary counts against coverage as well; don't mistake a single
        # shared word in a completely unrelated question for a confident match.
        known_fraction=len(unigrams)/max(1,sum(len(g)==1 for g in query))
        if not (len(unigrams)>=2 and len(unique_words)>=2 and (unique_phrase or len(unique_words)>=3)
                and coverage>=.65 and known_fraction>=.50 and direct>=2.0
                and score-runner>=max(.8,.32*score)):
            return previous
        # Candidate is internal evidence only; never persist or display its passage.
        best=None; best_score=-1
        for n in self.topic_docs[tid]:
            _,ref,chunk,_,_=self.docs[n]; cg=lexical_grams(chunk)
            local=sum(weight(g) for g in matched&cg)
            if local>best_score:
                best_score=local; best=Candidate(tid,self.names[tid],ref,chunk,score,False,len(st&cg),coverage,False,0)
        if best is None or best_score<=0: return previous
        return Match('topic',(best,)+tuple(c for c in previous.candidates if c.topic_id!=tid)[:4],'Tema identificado por contraste léxico del enunciado y la solución oficial.')

    def concept_weights(self,g):
        if g not in self.concept_cache:
            if len(self.concept_cache)>=100000: self.concept_cache.clear()
            vals={tid:log(1+c[g]*3000/max(1,self.topic_lengths[tid])) for tid,c in self.topic_counts.items() if c[g]}
            # Repeated, distinctive expressions carry more weight than incidental mentions.
            self.concept_cache[g]={tid:max(0,v-max((x for other,x in vals.items() if other!=tid),default=0))*(1 if len(g)==1 else 1.7 if len(g)==2 else 1.9) for tid,v in vals.items()}
        return self.concept_cache[g]

    def concept_scores(self,body):
        scores=Counter(); anchors=defaultdict(set)
        for g in set(concepts(body)):
            for tid,v in self.concept_weights(g).items():
                scores[tid]+=v
                if v>=.65: anchors[tid].add(g)
        return scores,anchors

    def topic_candidate(self,tid,q,answer,score):
        # Return a real passage from the chosen topic, not a synthesized explanation.
        # Prefer passages matching the stem AND the official answer, with options as
        # supplementary context for short/negative questions.
        st=set(terms(q.stem)); at=set(terms(answer)); opts=set(terms(' '.join(q.options.values())))
        ss=set(concepts(q.stem)); aa=set(concepts(answer)); oo=set(concepts(' '.join(q.options.values())))
        query=ss|aa|oo
        weights={g:self.concept_weights(g).get(tid,0) for g in query}
        p=phrase(answer); total_st=sum(self.idf.get(t,6) for t in st) or 1; total_at=sum(self.idf.get(t,6) for t in at) or 1
        best=None; best_rank=-1
        for n in self.topic_docs[tid]:
            _,ref,chunk,bag,norm=self.docs[n]; shared=st&bag.keys(); ans=at&bag.keys()
            if not (shared or ans or opts&bag.keys()): continue
            cg=set(concepts(chunk)); matched=query&cg
            if not matched: continue
            coverage=sum(self.idf.get(t,0) for t in shared)/total_st; ac=sum(self.idf.get(t,0) for t in ans)/total_at
            exact=bool(len(at)>=2 and p and (' '+p+' ') in (' '+norm+' '))
            evidence=sum(weights[g]*(1.0 if g in ss else .85 if g in aa else .28) for g in matched)
            rank=evidence+sum(self.idf.get(t,0)*.35 for t in shared)+sum(self.idf.get(t,0)*.65 for t in ans)+(4 if exact else 0)+3*coverage+4*ac+3*min(coverage,ac)
            if rank>best_rank:
                best_rank=rank; best=Candidate(tid,self.names[tid],ref,chunk,score,exact,len(shared),coverage,any(len(g)==3 for g in ss&cg),ac)
        return best

    def context_has_answer(self,c,answer):
        if len(terms(answer))<2: return False
        p=phrase(answer); ids=self.topic_docs[c.topic_id]
        for i,n in enumerate(ids):
            if self.docs[n][1]!=c.reference: continue
            nearby=' '.join(self.docs[k][4] for k in ids[max(0,i-2):i+3])
            if (' '+p+' ') in (' '+nearby+' '): return True
        return False

    def _find(self,q,solution):
        if q is not None and solution not in q.options: return Match('review',reason='La solución oficial no aparece entre las alternativas importadas.')
        literal=self._passage_find(q,solution)
        if q is None or q.review or not q.stem.strip() or len(self.topic_counts)<2:
            return literal
        answer=q.options[solution]; stem,sa=self.concept_scores(q.stem); ans,aa=self.concept_scores(answer)
        opts=Counter(); oa=defaultdict(set)
        for text in q.options.values():
            v,a=self.concept_scores(text); opts.update(v)
            for tid,gs in a.items(): oa[tid].update(gs)
        totals={tid:stem[tid]+.65*ans[tid]+.30*opts[tid] for tid in self.topic_counts}
        ranked=sorted(totals,key=lambda tid:(-totals[tid],tid)); top=ranked[0]; value=totals[top]; margin=value-totals[ranked[1]]
        anchors=sa[top]|aa[top]|oa[top]; unique={g[0] for g in anchors if len(g)==1}; has_phrase=any(len(g)>1 for g in anchors)
        # A negative question or a short/generic answer can identify its subject,
        # but cannot establish that the official answer follows from the passage.
        generic=bool(GENERIC.search(phrase(answer))) or len(terms(answer))<=1
        answer_present=any(self.topic_counts[top].get((w,),0) for w in concept_terms(answer))
        direct_phrase=any(len(g)>=2 and self.topic_counts[top][g] and self.concept_weights(g).get(top,0)>=.85 for g in sa[top]|aa[top])
        precise_term=any(len(g)==1 and len(g[0])>=5 and self.topic_counts[top][g]>=4 and all(not c[g] for tid,c in self.topic_counts.items() if tid!=top) for g in aa[top]|sa[top])
        reliable=(value>=7 and margin>=max(2.5,value*.26) and (has_phrase or len(unique)>=3)
                  and (stem[top]>=2 or ans[top]>=4 or opts[top]>=12)
                  and (answer_present or generic or stem[top]>=9))
        # Short questions often use a unique clinical/legal expression; require a
        # clear contrast plus direct phrase or repeated distinctive source term.
        reliable = reliable or (value>=4 and margin>=max(2.2,value*.42) and direct_phrase and (stem[top]>=2 or ans[top]>=2) and (answer_present or generic or stem[top]>=3))
        reliable = reliable or (value>=3.5 and margin>=max(2.5,value*.55) and precise_term and len(unique)>=2 and (stem[top]>=1 or ans[top]>=1.5))
        # Low-scoring short questions can still be attributed when the original
        # paragraph supports both sides of the query. This is classification, not
        # verification (in particular, a negative question is not a proof).
        selected=None
        if not reliable and value>=3.5 and margin>=2.0:
            selected=self.topic_candidate(top,q,answer,value)
            if selected and selected.coverage>=.30 and selected.answer_coverage>=.85 and selected.anchors>=2 and len(anchors)>=2:
                reliable=True
            distinctive_stem_phrase=any(len(g)>=2 and all(not c[g] for tid,c in self.topic_counts.items() if tid!=top) for g in sa[top])
            if selected and distinctive_stem_phrase and stem[top]>=3 and stem[top]>=max((stem[k] for k in ranked[1:]),default=0)+2.5:
                reliable=True
        # A literal question match can lead to a list split across Word paragraphs.
        # Require both a distinct local reference and the official answer literally
        # present next to it, and do not infer a topic from the title of the exam.
        if not reliable and literal.candidates and value>=3.5 and margin>=1.5:
            c=literal.candidates[0]; local_margin=c.score-(literal.candidates[1].score if len(literal.candidates)>1 else 0)
            if c.topic_id==top and c.coverage>=.60 and c.anchors>=3 and local_margin>=6 and self.context_has_answer(c,answer) and not GENERIC.search(phrase(answer)):
                selected=c; reliable=True
        # A high-precision literal match stays authoritative as retrieval evidence,
        # except when strong document-level evidence points to another topic.
        if literal.state=='strong' and (not reliable or literal.candidates[0].topic_id==top): return literal
        if reliable:
            selected=selected or self.topic_candidate(top,q,answer,value)
            if selected:
                others=tuple(c for c in literal.candidates if c.topic_id!=top or c.reference!=selected.reference)
                return Match('topic',(selected,)+others[:4],'Tema identificado por el contenido del documento y sus expresiones distintivas. El fragmento es una referencia relacionada; la solución oficial no ha sido demostrada automáticamente.')
        if literal.state=='topic' and (not ranked or literal.candidates[0].topic_id==top or value<7): return literal
        if literal.state=='strong': return Match('review',literal.candidates,'Coincidencia textual y tema no concluyentes; revisa la referencia.')
        if value>=3.5 and (has_phrase or len(unique)>=2):
            selected=selected or self.topic_candidate(top,q,answer,value)
            if selected:
                return Match('review',(selected,)+tuple(c for c in literal.candidates if c.topic_id!=top)[:4],'Se ha localizado contenido relacionado, pero no suficiente para confirmar el tema o fundamentar la respuesta.')
        return literal

    def _passage_find(self,q,solution):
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
    return sha256(json.dumps(['08C8-classification',state,source_identity(payload),payload.get('key')],ensure_ascii=False).encode()).hexdigest()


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
    # A questionnaire from a different exam must not be used by matching its first numbers.
    valid={config.number(i) for i in range(config.size)}
    if set(qs)-valid:
        storage.replace_topic_links(aid,links)
        with storage.connection() as db: db.execute('INSERT INTO topic_link_runs VALUES (?,?) ON CONFLICT(attempt_id) DO UPDATE SET signature=excluded.signature',(aid,sig))
        return len(links)
    if progress: progress(payload['config']['name'],0,len(key))
    idx=idx or get_index(storage,state)
    for i,solution in enumerate(key):
        if progress and i%15==0: progress(payload['config']['name'],i,len(key))
        n=config.number(i)
        if n in links or excluded.get(n)==exclusion_identity(payload,n) or solution not in config.letters: continue
        m=idx.find(qs.get(n),solution)
        if m.state in ('strong','topic'):
            c=m.candidates[0]; links[n]=dict(topic_id=c.topic_id,topic_name=c.topic_name,reference='',method='classified',answer=solution)
    storage.replace_topic_links(aid,links)
    with storage.connection() as db: db.execute('INSERT INTO topic_link_runs VALUES (?,?) ON CONFLICT(attempt_id) DO UPDATE SET signature=excluded.signature',(aid,sig))
    return len(links)


def sync_all(storage,force=False,progress=None):
    state=library_state(storage); idx=None; count=0
    for a in completed_attempts(storage.attempts()):
        count+=sync_attempt(storage,a.id,state,idx,force,progress)
    return count

