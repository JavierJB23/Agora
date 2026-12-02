"""Offline topic classifier. Passage evidence is internal only; persist topic identity, not answer references.
No external model, network or generated explanations. Explicit exam scope limits candidates only.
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
    return [intern(lexical_root(w)) for w in terms(s) if not w.isdigit() and len(w)>=3]

def lexical_grams(s):
    w=lexical_terms(s)
    return set((x,) for x in w)|set(zip(w,w[1:]))

def concepts(s):
    w=concept_terms(s)
    return (tuple(w[i:i+n]) for n in (1,2,3) for i in range(len(w)-n+1))

def phrase(s): return ' '.join(words(s))
NEG=re.compile(r'\b(?:incorrect[ao]s?|fals[ao]s?|excepto|no)\b')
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
    def __init__(self, fragments, names, scoped=False):
        self.semantic=None; self.names=names; self.scoped=scoped; self.results={}; self.docs=[]; self.postings=defaultdict(list); self.df=Counter()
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
        # Reuse the existing inverted index instead of scanning the entire
        # library again for every difficult question.
        self.doc_positions={n:i for ids in self.topic_docs.values() for i,n in enumerate(ids)}
        self.root_terms=defaultdict(set)
        for t in self.postings:
            if not t.isdigit(): self.root_terms[lexical_root(t)].add(t)

    def find(self,q,solution):
        if q is None: return self._find(q,solution)
        key=(q.stem,tuple(q.options.items()),q.review,solution)
        if key not in self.results:
            if len(self.results)>=4000: self.results.clear()
            result=self._scoped_subject(q,solution) if self.scoped else None
            if result is None: result=self._find(q,solution)
            # The legacy ranking can be dominated by a long distractor. Require
            # actual evidence from the stem or official answer before accepting it.
            if result.state in ('strong','topic') and result.candidates:
                tid=result.candidates[0].topic_id
                direct=lexical_grams(q.stem)|lexical_grams(q.options.get(solution,''))
                raw=set(concepts(q.stem))|set(concepts(q.options.get(solution,'')))
                if not any(self.lexical[tid][g] for g in direct) and not any(self.topic_counts[tid][g] for g in raw):
                    result=Match('review',result.candidates,'Coincidencia solo con alternativas no oficiales.')
            if result.state not in ('strong','topic'): result=self._lexical_fallback(q,solution,result)
            if result.state not in ('strong','topic'):
                result=self._passage_recovery(q,solution,result)
            elif result.candidates and not NEG.search(phrase(q.stem)) and not GENERIC.search(phrase(q.options.get(solution,''))):
                answer=lexical_grams(q.options.get(solution,''))
                tid=result.candidates[0].topic_id
                if any(len(g)==2 for g in answer) and sum(bool(self.lexical[tid][g]) for g in answer)<.8*len(answer):
                    # Cross-check a provisional link with incomplete official
                    # answer coverage; only override on substantially stronger
                    # direct local evidence, never merely a different title.
                    local=self._passage_recovery(q,solution,Match('review'))
                    if local.state=='topic' and local.candidates[0].answer_coverage>=.99:
                        result=local
            if result.state not in ('strong','topic'):
                from .answer_topic_recovery import recover
                result=recover(self,q,solution,result)
            if result.state not in ('strong','topic') and self.semantic is not None:
                result=self.semantic.find(q,solution,result)
            self.results[key]=result
        return self.results[key]

    def _scoped_subject(self,q,solution):
        """Recover subject matches without letting distractors choose the topic.

        Scope is an explicit exam constraint, never positive evidence. Require
        corroboration in the text, a distinct subject signal and a clear margin.
        Short questions and negative questions emphasize the subject in the stem.
        """
        if q.review or not q.stem.strip() or solution not in q.options or not self.lexical: return None
        st=lexical_grams(q.stem); at=lexical_grams(q.options[solution])
        generic=bool(GENERIC.search(phrase(q.options[solution])))
        negative=bool(re.search(r'\b(?:no|excepto|falsa|falso|incorrecta|incorrecto)\b',phrase(q.stem)))
        if generic: at=set()
        opts=set().union(*(lexical_grams(v) for v in q.options.values()))
        N=len(self.lexical)
        if N<2: return None  # a single declared topic is not evidence by itself
        def weight(g):
            df=self.lexical_df[g]
            return (log(1+(N-df+.5)/(df+.5)) if df else 0)*(2.0 if len(g)==2 else 1)
        def evidence(bag,gs):
            return sum(weight(g)*(1+.18*min(4,log(bag[g]))) for g in gs if bag[g])
        titles={tid:lexical_grams(self.names[tid]) for tid in self.lexical}
        ranked=[]
        for tid,bag in self.lexical.items():
            direct_st=evidence(bag,st); direct_at=evidence(bag,at-st)
            direct=direct_st+(0.0 if negative else .72)*direct_at
            # Only body-corroborated title expressions; common title terms receive
            # no boost if another document title also contains them.
            title_hits={g for g in st & titles[tid] if bag[g] and all(g not in t for k,t in titles.items() if k!=tid)}
            title_score=sum(weight(g)*(2.5 if len(g)==2 else 1.0) for g in title_hits)
            aux=min(direct*.15,.12*evidence(bag,opts-st-at))
            # With a generic stem, all alternatives can establish the common
            # subject, but not a single distractor. Require repeated overlap.
            shared_options=Counter(g for v in q.options.values() for g in lexical_grams(v))
            shared={g for g,c in shared_options.items() if c>=2 and g not in st and g not in at}
            context=min(direct*.25,.3*evidence(bag,shared))
            ranked.append((direct+title_score+aux+context,tid,direct_st,direct_at,title_hits))
        ranked.sort(key=lambda x:(-x[0],x[1])); score,tid,stem_score,answer_score,title_hits=ranked[0]
        runner=ranked[1][0]; bag=self.lexical[tid]; margin=score-runner
        primary=st if negative else st|at
        matched={g for g in primary if bag[g]}; exclusive={g for g in matched if self.lexical_df[g]==1}
        stem_exclusive=exclusive&st
        distinctive_phrase=any(len(g)==2 for g in stem_exclusive)
        acronyms={lexical_root(w.lower()) for w in re.findall(r'\b[A-ZÁÉÍÓÚÑ]{3,8}\b',q.stem) if w.lower() not in STOP}
        repeated_subject=any(len(g)==1 and (len(g[0])>=5 or g[0] in acronyms) and (bag[g]>=2 or self.topic_counts[tid][g]>=2) for g in stem_exclusive)
        title_phrase=any(len(g)==2 for g in title_hits)
        anchors={g for g in matched if len(g)==1}
        # Allow a very short named disorder only when repeated in one source,
        # exclusive there, and contrasted against every other declared topic.
        short_subject=repeated_subject and len({g for g in st if len(g)==1})<=5 and stem_score>=1.15 and margin>=max(1.0,.48*score)
        direct_ok=(len(anchors)>=2 and (distinctive_phrase or title_phrase or len(exclusive)>=2) and score>=2.4 and margin>=max(1.1,.30*score) and (stem_score>=1.1 or (not negative and answer_score>=2.5)))
        if not (direct_ok or short_subject): return None
        candidate=self.topic_candidate(tid,q,q.options[solution],score)
        if candidate is None: return None
        return Match('topic',(candidate,), 'Tema identificado por evidencia textual contrastada dentro del ámbito declarado.')

    def _passage_recovery(self,q,solution,previous):
        """Independent local retrieval for short, indirect or paraphrased questions.

        Use phrase/word evidence from the stem and official alternative in the
        same passage. Require contrast across topics. No subject-specific rules,
        no positive evidence from a declared scope or isolated distractor.
        """
        if q.review or not q.stem.strip() or solution not in q.options or not self.docs: return previous
        negative=bool(NEG.search(phrase(q.stem)))
        answer=q.options[solution]
        generic=bool(GENERIC.search(phrase(answer)))
        st=lexical_grams(q.stem); at=lexical_grams(answer) if not (negative or generic) else set()
        # For a negative question the non-selected options may establish a shared
        # subject, but only when both independently corroborate the stem.
        other=[lexical_grams(v) for k,v in q.options.items() if k!=solution]
        if negative and len(other)>=2:
            shared=set.intersection(*other)
            st=st|{g for g in shared if len(g)==2}
        N=len(self.lexical)
        def weight(g):
            df=self.lexical_df[g]
            return log(1+(N-df+.5)/(df+.5))*(2.2 if len(g)==2 else 1) if df else 0
        query=st|at
        # Only visit passages retrieved through at least one query token/root.
        # Reuse raw-token postings so large unrelated libraries stay practical.
        retrieved=set()
        for g in query:
            if len(g)==1:
                for token in self.root_terms.get(g[0],()): retrieved.update(self.postings[token])
        best={}
        def consider(tid,ref,chunk,cg,penalty):
            sh=st&cg; ah=at&cg; match=sh|ah
            anchors={g for g in match if len(g)==1}
            distinct={g for g in match if self.lexical_df[g]==1}
            if len(anchors)<2: return
            score=sum(weight(g) for g in sh)+.95*sum(weight(g) for g in ah-sh)
            score+=.45*min(sum(weight(g) for g in sh),sum(weight(g) for g in ah))
            # A full specific answer beside the subject is stronger than the
            # same keywords scattered over multiple chapters. No bonus for
            # generic letters, numeric answers, negatives, or an answer alone.
            if sh and any(len(g)==2 for g in at&distinct) and at<=cg:
                score+=.65*sum(weight(g) for g in at)
            score*=penalty
            if tid not in best or score>best[tid][0]:
                best[tid]=(score,ref,chunk,sh,ah,anchors,distinct)
        seen=set()
        for n in sorted(retrieved):
            tid,ref,chunk,_,_=self.docs[n]; cg=lexical_grams(chunk)
            consider(tid,ref,chunk,cg,1.0)
            # Word documents often put a heading, bullet, and definition in
            # separate paragraphs. Preserve their local context without
            # inventing a phrase across paragraph boundaries or topics.
            if len(chunk.split())>=75: continue
            ids=self.topic_docs[tid]; i=self.doc_positions[n]
            for lo,hi in ((max(0,i-1),min(len(ids),i+2)),(i,min(len(ids),i+3))):
                window=tuple(ids[lo:hi])
                if len(window)<2 or window in seen: continue
                seen.add(window)
                pieces=[self.docs[k][2] for k in window]
                if sum(len(p.split()) for p in pieces)>180: continue
                # Combine evidence sets, not concatenated token sequences.
                context=set().union(*(lexical_grams(p) for p in pieces))
                consider(tid,ref,chunk,context,.88)
        if not best: return previous
        ranked=sorted(best,key=lambda t:(-best[t][0],t)); tid=ranked[0]
        score,ref,chunk,sh,ah,anchors,distinct=best[tid]
        runner=best[ranked[1]][0] if len(ranked)>1 else 0
        # Co-occurrence of question subject and answer, or a specific phrase
        # in the stem, with distinctive document evidence. For generic answers
        # and negatives demand two stem anchors rather than the answer text.
        specific=any(len(g)==2 for g in distinct)
        both=bool(sh and ah) and len({g for g in sh|ah if len(g)==1})>=3
        subject=any(len(g)==2 for g in sh&distinct) and len({g for g in sh if len(g)==1})>=2
        # A rare answer may be a short proper noun, acronym, or named concept.
        # Require it to occur alongside at least two stem words locally.
        rare_answer=any(len(g)==1 and len(g[0])>=5 for g in ah&distinct) and len({g for g in sh if len(g)==1})>=2
        if not (specific or rare_answer): return previous
        if not (both or subject) or (negative or generic) and not subject: return previous
        if score<3.0 or score-runner<max(1.0,.30*score): return previous
        cand=Candidate(tid,self.names[tid],ref,chunk,score,False,len(anchors),len(sh)/max(1,len(st)),False,len(ah)/max(1,len(at)))
        return Match('topic',(cand,)+tuple(c for c in previous.candidates if c.topic_id!=tid)[:4],'Tema identificado por coincidencia local de conceptos y contraste con otros temas.')

    def _lexical_fallback(self,q,solution,previous):
        """Rank document-wide evidence, independently of exact passage boundaries.

        Only recover uncertain cases with distinctive stem/official-answer evidence;
        distractors may support a result but cannot determine it on their own.
        """
        if q.review or not q.stem.strip() or solution not in q.options or len(self.lexical)<2: return previous
        answer=q.options[solution]; st=lexical_grams(q.stem); at=lexical_grams(answer)
        if GENERIC.search(phrase(answer)) or NEG.search(phrase(q.stem)): at=set()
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
        negative=bool(re.search(r'\b(?:no|excepto|falsa|falso|incorrecta|incorrecto)\b',phrase(q.stem)))
        totals={tid:stem[tid]+(.10 if negative else .65)*ans[tid]+min(.15*opts[tid],.20*(stem[tid]+(.10 if negative else .65)*ans[tid])) for tid in self.topic_counts}
        ranked=sorted(totals,key=lambda tid:(-totals[tid],tid)); top=ranked[0]; value=totals[top]; margin=value-totals[ranked[1]]
        anchors=sa[top]|aa[top]|oa[top]; unique={g[0] for g in anchors if len(g)==1}; has_phrase=any(len(g)>1 for g in anchors)
        # A negative question or a short/generic answer can identify its subject,
        # but cannot establish that the official answer follows from the passage.
        generic=bool(GENERIC.search(phrase(answer))) or len(terms(answer))<=1
        answer_present=any(self.topic_counts[top].get((w,),0) for w in concept_terms(answer))
        direct_phrase=any(len(g)>=2 and self.topic_counts[top][g] and self.concept_weights(g).get(top,0)>=.85 for g in sa[top]|aa[top])
        precise_term=any(len(g)==1 and len(g[0])>=5 and self.topic_counts[top][g]>=4 and all(not c[g] for tid,c in self.topic_counts.items() if tid!=top) for g in aa[top]|sa[top])
        reliable=(value>=7 and margin>=max(2.5,value*.26) and (has_phrase or len(unique)>=3)
                  and (stem[top]>=2 or (not negative and ans[top]>=4))
                  and (answer_present or generic or stem[top]>=9))
        # Short questions often use a unique clinical/legal expression; require a
        # clear contrast plus direct phrase or repeated distinctive source term.
        reliable = reliable or (value>=4 and margin>=max(2.2,value*.42) and direct_phrase and (stem[top]>=2 or (not negative and ans[top]>=2)) and (answer_present or generic or stem[top]>=3))
        reliable = reliable or (value>=3.5 and margin>=max(2.5,value*.55) and precise_term and len(unique)>=2 and (stem[top]>=1 or (not negative and ans[top]>=1.5)))
        # Low-scoring short questions can still be attributed when the original
        # paragraph supports both sides of the query. This is classification, not
        # verification (in particular, a negative question is not a proof).
        selected=None
        if not reliable and value>=3.5 and margin>=2.0:
            selected=self.topic_candidate(top,q,answer,value)
            if selected and (not negative or stem[top]>=2) and selected.coverage>=.30 and selected.answer_coverage>=.85 and selected.anchors>=2 and len(anchors)>=2:
                reliable=True
            distinctive_stem_phrase=any(len(g)>=2 and all(not c[g] for tid,c in self.topic_counts.items() if tid!=top) for g in sa[top])
            if selected and distinctive_stem_phrase and stem[top]>=3 and stem[top]>=max((stem[k] for k in ranked[1:]),default=0)+2.5:
                reliable=True
        # A literal question match can lead to a list split across Word paragraphs.
        # Require both a distinct local reference and the official answer literally
        # present next to it, and do not infer a topic from the title of the exam.
        if not reliable and not negative and literal.candidates and value>=3.5 and margin>=1.5:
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
        rows=db.execute('SELECT t.id,t.digest,t.name,t.number,t.updated,t.status,(SELECT COALESCE(SUM(LENGTH(f.text)),0) FROM study_fragments f WHERE f.topic_id=t.id) FROM study_topics t ORDER BY t.id').fetchall()
    # Names are live in storage; changing a title also invalidates the search cache.
    return sha256(json.dumps(rows,ensure_ascii=False).encode()).hexdigest()

_CACHE={}
def get_index(storage,state=None,ids=None):
    state=state or library_state(storage); key=(str(storage.path),state,None if ids is None else tuple(sorted(ids)))
    cached=_CACHE.get(key)
    if cached is not None: return cached
    with storage.connection() as db:
        names={i:n for i,n in db.execute('SELECT id,name FROM study_topics') if ids is None or i in ids}
        rows=[r for r in db.execute('SELECT topic_id,reference,text FROM study_fragments ORDER BY topic_id,ordinal') if r[0] in names]
    idx=TopicIndex(rows,names,scoped=ids is not None)
    from .semantic_recovery import enabled, SemanticRecovery
    if enabled(): idx.semantic=SemanticRecovery(idx,storage.directory)
    # Cache only the latest library state and a bounded number of scoped indexes.
    for old in list(_CACHE):
        if old[:2]!=key[:2]: del _CACHE[old]
    if len(_CACHE)>=3: _CACHE.pop(next(iter(_CACHE)))
    _CACHE[key]=idx
    return idx


def signature(payload,state):
    from .topic_progress import source_identity
    return sha256(json.dumps(['08C12-classification',state,source_identity(payload),payload.get('key'),(payload.get('config') or {}).get('name')],ensure_ascii=False).encode()).hexdigest()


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
    filename,data,questions,warnings=QuestionnaireLibrary(storage).load(payload['questionnaire_ref'])
    qs={q.number:q for q in questions}
    from .topic_scope import resolve_scope
    scope=resolve_scope(storage,config.name,filename,data)
    links={n:l for n,l in storage.topic_links(aid).get(aid,{}).items() if l.get('method','manual')=='manual'}
    # A questionnaire from a different exam must not be used by matching its first numbers.
    valid={config.number(i) for i in range(config.size)}
    if set(qs)-valid or scope.blocked:
        storage.replace_topic_links(aid,links)
        with storage.connection() as db: db.execute('INSERT INTO topic_link_runs VALUES (?,?) ON CONFLICT(attempt_id) DO UPDATE SET signature=excluded.signature',(aid,sig))
        return len(links)
    if progress: progress(payload['config']['name'],0,len(key))
    idx=get_index(storage,state,scope.ids) if scope.ids is not None else (idx or get_index(storage,state))
    if idx.semantic is not None: idx.semantic.progress=progress
    reasons={}
    for i,solution in enumerate(key):
        if progress and i%15==0: progress(payload['config']['name'],i,len(key))
        n=config.number(i)
        if n in links or solution not in config.letters: continue
        if excluded.get(n)==exclusion_identity(payload,n):
            reasons[n]='Vínculo excluido manualmente.'; continue
        m=idx.find(qs.get(n),solution)
        if m.state in ('strong','topic'):
            c=m.candidates[0]; links[n]=dict(topic_id=c.topic_id,topic_name=c.topic_name,reference='',method='classified',answer=solution)
        else:
            reasons[n]=m.reason or 'Evidencia insuficiente para distinguir el tema.'
            if m.candidates:
                reasons[n]+=' Candidatos léxicos: '+', '.join(c.topic_name for c in m.candidates[:3])+'.'
            if idx.semantic is not None:
                from .semantic_recovery import status
                if 'no disponible' in status() or 'no incluido' in status(): reasons[n]+=' '+status()
    storage.replace_topic_links(aid,links)
    from .classification_log import write
    write(storage,aid,sig,reasons)
    with storage.connection() as db: db.execute('INSERT INTO topic_link_runs VALUES (?,?) ON CONFLICT(attempt_id) DO UPDATE SET signature=excluded.signature',(aid,sig))
    return len(links)


def sync_all(storage,force=False,progress=None):
    if force:
        # An explicit refresh must really rerun the classifier, even if the
        # library fingerprint has not changed. Embeddings on disk remain reusable.
        for k in list(_CACHE):
            if k[0]==str(storage.path): del _CACHE[k]
        from .semantic_recovery import retry
        retry()
    state=library_state(storage); idx=None; count=0
    for a in completed_attempts(storage.attempts()):
        count+=sync_attempt(storage,a.id,state,idx,force,progress)
    return count



def classification_diagnostics(storage):
    """Read-only inspection of archived inputs and text indexing, not answer justification."""
    from .topic_scope import resolve_scope, topic_number
    from .topic_progress import EVALUABLE
    with storage.connection() as db:
        rows=db.execute("SELECT t.name,t.number,t.filename,t.status,t.detail,COUNT(f.ordinal),COALESCE(SUM(LENGTH(f.text)),0),COALESCE((SELECT SUBSTR(h.text,1,300) FROM study_fragments h WHERE h.topic_id=t.id ORDER BY h.ordinal LIMIT 1),'') FROM study_topics t LEFT JOIN study_fragments f ON f.topic_id=t.id GROUP BY t.id ORDER BY t.number,t.name").fetchall()
    from .semantic_recovery import status
    lines=['MOTOR DE CLASIFICACIÓN',status(),'','LECTURA DEL TEMARIO']
    for name,num,filename,status,detail,fragments,size,heading in rows:
        n=topic_number(num,name,filename,heading)
        label=f'Tema {n} · ' if n is not None else ''
        lines.append(f'{label}{name}: {fragments} fragmentos, {size:,} caracteres · '+{'ready':'Texto disponible','partial':'Texto parcial','pending':'Sin texto'}.get(status,status)+(f' · {detail}' if detail else ''))
    if not rows: lines.append('No hay temas guardados.')
    lines.extend(['','LECTURA DE SIMULACROS'])
    links=storage.topic_links()
    for a in completed_attempts(storage.attempts()):
        p=storage.load_attempt(a.id); ref=p.get('questionnaire_ref'); lines.append(''); lines.append(a.config.name)
        if not ref:
            lines.append('Sin documento de enunciados vinculado.'); continue
        try:
            filename,data,qs,warnings=QuestionnaireLibrary(storage).load(ref)
            scope=resolve_scope(storage,a.config.name,filename,data)
            expected={a.config.number(i) for i in range(a.config.size)}; actual={q.number for q in qs}; keys=p.get('key',[])
            lines.append(f'Enunciados: {len(qs)}/{len(expected)} · Soluciones guardadas: {sum(v in a.config.letters or v=='X' for v in keys)}/{len(expected)} · Enunciados pendientes de revisión: {sum(q.review for q in qs)}')
            lines.append('Ámbito: '+scope.label)
            if scope.conflict: lines.append('El título del simulacro y el del documento indican temas diferentes. Clasificación automática suspendida.')
            if scope.missing: lines.append('Temas no encontrados: '+', '.join(map(str,scope.missing)))
            if scope.unreadable: lines.append('Temas sin texto: '+', '.join(map(str,scope.unreadable)))
            if scope.duplicate: lines.append('Numeración de temas duplicada: '+', '.join(map(str,scope.duplicate)))
            if actual-expected: lines.append('Numeración incompatible: '+', '.join(sorted(actual-expected)))
            if expected-actual: lines.append('Enunciados ausentes: '+', '.join(sorted(expected-actual)))
            if warnings: lines.extend(warnings)
            evaluable=[r for r in a.result.rows if r.status in EVALUABLE]; linked=links.get(a.id,{})
            lines.append(f'Preguntas evaluables vinculadas: {sum(r.number in linked for r in evaluable)}/{len(evaluable)}')
            by_topic=Counter(linked[r.number]['topic_name'] for r in evaluable if r.number in linked)
            if by_topic: lines.append('Distribución: '+' · '.join(f'{name}: {n}' for name,n in sorted(by_topic.items())))
            if not scope.blocked and not (actual-expected):
                by_number={q.number:q for q in qs}; causes=Counter()
                for r in evaluable:
                    if r.number in linked: continue
                    q=by_number.get(r.number)
                    if q is None: causes['Sin enunciado']+=1
                    elif q.review: causes['Enunciado pendiente de revisión']+=1
                    elif r.solution not in q.options: causes['Letra oficial no disponible entre las alternativas']+=1
                    else: causes['Sin coincidencia suficientemente fiable o vínculo excluido']+=1
                if causes: lines.append('Sin vincular: '+' · '.join(f'{name}: {n}' for name,n in causes.items()))
                pending=[r.number for r in evaluable if r.number not in linked]
                if pending:
                    lines.append('Preguntas sin tema: '+', '.join(pending))
                    from .classification_log import read
                    reasons=read(storage,a.id,signature(p,library_state(storage)))
                    if not reasons: lines.append('Sin diagnóstico reciente; pulsa Actualizar temas para recalcular.')
                    for n in pending:
                        if n in reasons: lines.append(f'Pregunta {n}: {reasons[n]}')
            if scope.blocked: lines.append('No se asignan temas automáticos hasta resolver estas incidencias. Se conservan los vínculos manuales.')
        except Exception as e: lines.append('No se pudo leer el documento archivado: '+str(e))
    return '\n'.join(lines)
