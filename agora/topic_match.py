"""Conservative, offline retrieval. A textual match is not proof of an answer.
No external knowledge, network, generated explanations or inference from exam names.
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

def words(s): return re.findall(r'[a-z0-9]+',normalize(s))
def terms(s): return [w for w in words(s) if w not in STOP and (len(w)>2 or w.isdigit())]
def concept_terms(s):
    # Light plural normalization, independent of subject and document names.
    return [intern(w[:-2] if len(w)>5 and w.endswith('es') else w[:-1] if len(w)>4 and w.endswith('s') else w) for w in terms(s)]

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
    evidence:tuple=()

@dataclass(frozen=True)
class Match:
    state:str
    candidates:tuple=()
    reason:str=''

class TopicIndex:
    def __init__(self, fragments, names):
        self.semantic=None
        self.names=names; self.results={}; self.docs=[]; self.postings=defaultdict(list); self.df=Counter()
        self.topic_counts=defaultdict(Counter); self.topic_lengths=Counter(); self.topic_docs=defaultdict(list); self.concept_cache={}
        for tid,ref,body in fragments:
            self.topic_counts[tid].update(concepts(body)); self.topic_lengths[tid]+=len(concept_terms(body))
            # Keep original text and reference. Break very long PDF pages into overlapping excerpts.
            tokens=list(re.finditer(r'\S+',body))
            for i in range(0,len(tokens),90):
                chunk=body[tokens[i].start():tokens[min(i+119,len(tokens)-1)].end()]
                bag=Counter(terms(chunk))
                if not bag: continue
                n=len(self.docs); self.docs.append((tid,ref,chunk,bag,phrase(chunk))); self.topic_docs[tid].append(n)
                for term in bag: self.postings[term].append(n); self.df[term]+=1
                if i+120>=len(tokens): break
        self.idf={t:log(1+(len(self.docs)-n+.5)/(n+.5)) for t,n in self.df.items()}

    def find(self,q,solution):
        if q is None: return self._find(q,solution)
        key=(q.stem,tuple(q.options.items()),q.review,solution)
        if key not in self.results:
            if len(self.results)>=4000: self.results.clear()
            self.results[key]=self.hybrid(q,solution,self._find(q,solution))
        return self.results[key]

    def hybrid(self,q,solution,lexical):
        # Semantic relevance is independent evidence of topic, not entailment.
        if self.semantic is None or q is None or q.review or solution not in q.options or not q.stem.strip(): return lexical
        answer=q.options[solution]; negative=bool(NEG.search(phrase(q.stem)) or GENERIC.search(phrase(answer)))
        results=self.semantic.search(q.stem,answer,list(q.options.values()),negative)
        if not results: return lexical
        st=set(terms(q.stem)); at=set(terms(answer)); p=phrase(answer)
        sw=sum(self.idf.get(t,6) for t in st) or 1; aw=sum(self.idf.get(t,6) for t in at) or 1
        def weights(ts): return sum(self.idf.get(t,0) for t in ts)
        ranked=[]
        for w,sim,stem_sim in results:
            bag=set(terms(w.body)); shared=bag&st; ans=bag&at
            cov=weights(shared)/sw; ac=weights(ans)/aw
            exact=bool(len(at)>=2 and (' '+p+' ') in (' '+phrase(w.body)+' '))
            # Rank authentic paragraphs in the semantic window by local support.
            ref,excerpt=max(w.parts,key=lambda part: weights(st&set(terms(part[1])))+1.25*weights(at&set(terms(part[1])))+(4 if len(at)>=2 and (' '+p+' ') in (' '+phrase(part[1])+' ') else 0))
            rank=sim+.025*cov+.025*ac+(.015 if exact and not negative else 0)
            c=Candidate(w.topic_id,self.names[w.topic_id],ref,excerpt,sim,exact,len(shared),cov,False,ac,w.parts)
            ranked.append((rank,stem_sim,c))
        ranked.sort(key=lambda t:(-t[0],t[2].topic_id,t[2].reference))
        top=ranked[0][2]; other=next((x for x in ranked if x[2].topic_id!=top.topic_id),None)
        margin=ranked[0][0]-other[0] if other else 1.0
        candidates=[]
        # Show multiple real passages, including multiple from the same topic.
        for _,_,c in ranked:
            if not any((c.topic_id,c.reference)==(a.topic_id,a.reference) for a in candidates): candidates.append(c)
            if len(candidates)>=6: break
        for c in lexical.candidates:
            if not any((c.topic_id,c.reference)==(a.topic_id,a.reference) for a in candidates): candidates.append(c)
        candidates=tuple(candidates[:10])
        agreement=bool(lexical.candidates and lexical.candidates[0].topic_id==top.topic_id)
        # No promotion solely on semantic similarity. Thresholds are experimental
        # retrieval gates, NOT calibrated probabilities or proof of correctness.
        if lexical.state in ('strong','topic') and agreement and top.score>=.72 and ranked[0][1]>=.70 and margin>=.012 and (top.anchors>=2 or lexical.state=='strong'):
            # Preserve a directly matching literal reference as an additional candidate.
            # Semantic result supplies the best related passage and its exact original context.
            if lexical.state=='strong' and (not top.exact or negative):
                original=lexical.candidates[0]; candidates=(original,)+tuple(c for c in candidates if (c.topic_id,c.reference)!=(original.topic_id,original.reference))
            return Match('topic',candidates,'Tema sugerido automáticamente por concordancia textual y semántica. Referencia relacionada; la solución oficial no ha sido demostrada automáticamente.')
        if lexical.state=='missing' and (top.score<.70 or (top.anchors==0 and not top.exact and top.answer_coverage<.65 and not (top.score>=.84 and margin>=.035))):
            return Match('missing',reason='No se encontró información suficiente. La similitud semántica por sí sola no acredita una respuesta.')
        return Match('review',candidates,'Propuestas de búsqueda textual y semántica. No hay concordancia suficientemente fiable para asignar el tema automáticamente. Revisa las referencias.')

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
        literal=self._passage_find(q,solution)
        if q is None or q.review or not q.stem.strip() or solution not in q.options or len(self.topic_counts)<2:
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
def get_index(storage,state=None,progress=None):
    from .semantic import build,available
    state=state or library_state(storage); key=str(storage.path); cache_key=(state,available())
    cached=_CACHE.get(key)
    if cached and cached[0]==cache_key: return cached[1]
    with storage.connection() as db:
        names={i:n for i,n in db.execute('SELECT id,name FROM study_topics')}
        rows=db.execute('SELECT topic_id,reference,text FROM study_fragments ORDER BY topic_id,ordinal').fetchall()
    idx=TopicIndex(rows,names)
    idx.semantic=build(rows,names,storage.path.parent/'semantic_cache',progress)
    _CACHE.clear(); _CACHE[key]=(cache_key,idx); return idx


def signature(payload,state):
    from .topic_progress import source_identity
    from .semantic import available,REVISION
    return sha256(json.dumps(['08C6',state,REVISION if available() else 'textual',source_identity(payload),payload.get('key')],ensure_ascii=False).encode()).hexdigest()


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
    idx=idx or get_index(storage,state,progress)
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


def recover_combined_questionnaires(storage):
    """Explicit recovery, only from the attempt's archived original with an identical key.
    No filename matching, no replacement of existing questionnaires or official letters.
    No OCR is invoked. The original attempt timestamp and grading remain unchanged.
    """
    from .questionnaires import extract_questions
    from .answer_import import parse_pages,read_docx
    from .grading import ExamConfig
    from pypdf import PdfReader
    library=QuestionnaireLibrary(storage); recovered=[]; skipped=[]
    for a in completed_attempts(storage.attempts()):
        payload=storage.load_attempt(a.id)
        if payload.get('questionnaire_ref'): continue
        try:
            if not payload.get('document_ref'): raise ValueError('No hay documento original del solucionario.')
            name,data=storage.load_solution_document(payload['document_ref']); ext=Path(name).suffix.lower()
            if ext=='.pdf':
                reader=PdfReader(BytesIO(data))
                if reader.is_encrypted or len(reader.pages)>300: raise ValueError('PDF protegido o demasiado extenso.')
                pages=[p.extract_text(extraction_mode='layout') or '' for p in reader.pages]
            elif ext=='.docx': pages=read_docx(data)
            else: raise ValueError('El original no contiene enunciados de texto.')
            if not pages or not all(p.strip() for p in pages): raise ValueError('El original no tiene texto completo.')
            official=parse_pages(pages); c=ExamConfig(**payload['config'])
            if len(official.ordinary)!=c.questions or len(official.reserves)!=c.reserves or official.key!=payload['key']:
                raise ValueError('El solucionario original no coincide exactamente con la plantilla guardada.')
            qs,warnings=extract_questions(name,data)
            if {q.number for q in qs}!={c.number(i) for i in range(c.size)}:
                raise ValueError('La numeración de los enunciados no coincide con el simulacro.')
            ref=library.archive(name,data,qs,warnings)
            with storage.connection() as db:
                db.execute('BEGIN IMMEDIATE')
                row=db.execute('SELECT payload FROM saved_attempts WHERE id=?',(a.id,)).fetchone()
                if not row or json.loads(row[0])!=payload: raise ValueError('El simulacro cambió durante la recuperación.')
                updated=dict(payload,questionnaire_ref=ref); encoded=json.dumps(updated,ensure_ascii=False)
                db.execute('UPDATE saved_attempts SET payload=? WHERE id=?',(encoded,a.id))
                # Same archived document and numbering: retain explicit decisions
                # made before the enunciados were recovered, not old automatic links.
                from .topic_progress import source_identity
                old_source=json.dumps(source_identity(payload),ensure_ascii=False)
                new_source=json.dumps(source_identity(updated),ensure_ascii=False)
                db.execute("UPDATE attempt_topic_links SET source=? WHERE attempt_id=? AND source=? AND method='manual'",(new_source,a.id,old_source))
                for number,identity in db.execute('SELECT question,identity FROM topic_link_exclusions WHERE attempt_id=?',(a.id,)).fetchall():
                    if identity==exclusion_identity(payload,number):
                        db.execute('UPDATE topic_link_exclusions SET identity=? WHERE attempt_id=? AND question=?',(exclusion_identity(updated,number),a.id,number))
                for table in ('manual_draft','automatic_draft'):
                    draft=db.execute(f'SELECT payload FROM {table} WHERE id=1').fetchone()
                    if draft and json.loads(draft[0])==payload: db.execute(f'UPDATE {table} SET payload=? WHERE id=1',(encoded,))
            recovered.append(a.id)
        except Exception as e: skipped.append((a.config.name,str(e)))
    return recovered,skipped


def missing_questionnaires(storage,attempts=None):
    attempts=completed_attempts(storage.attempts()) if attempts is None else attempts
    return [a for a in attempts if not (storage.load_attempt(a.id) or {}).get('questionnaire_ref')]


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
