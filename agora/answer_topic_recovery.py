"""Conservative, answer-centred retrieval for positive questions.
Uses the imported corpus only. No subject-specific dictionary or topic IDs.
"""
from collections import defaultdict


def answer_evidence(index, q, solution):
    """Return exact official-answer occurrences and nearby stem roots by topic.

    Distinct source references avoid counting overlapping PDF chunks as repeated
    evidence. Context is taken around the answer, not the entire topic.
    """
    from .topic_classifier import NEG, GENERIC, phrase, words, lexical_grams
    if q is None or q.review or solution not in q.options or NEG.search(phrase(q.stem)):
        return {}
    answer=q.options[solution]
    if GENERIC.search(phrase(answer)):
        return {}
    aw=words(answer)
    while aw and aw[0] in ('el','la','los','las','un','una','unos','unas'):
        aw.pop(0)
    if not aw or len(aw)>9 or (len(aw)==1 and (len(aw[0])<5 or aw[0].isdigit())):
        return {}
    st={g for g in lexical_grams(q.stem)-lexical_grams(answer) if len(g)==1}
    if not st: return {}
    needle=' '.join(aw)
    hits=defaultdict(set); local=defaultdict(set); candidates={}
    # Use exact-token postings to avoid scanning unrelated documents.
    ids=set(index.postings.get(aw[-1],()))
    # Terms intentionally omit short words; fall back to an indexed content word.
    if not ids:
        for w in aw:
            ids.update(index.postings.get(w,()))
    for n in sorted(ids):
        tid,ref,chunk,_,norm=index.docs[n]
        if ' '+needle+' ' not in ' '+norm+' ': continue
        # Count each distinct original fragment once, regardless of chunk overlap.
        hits[tid].add(ref)
        pos=index.doc_positions[n]; topic_ids=index.topic_docs[tid]
        # Neighboring paragraphs can carry the treatment/definition separately.
        context=st & set().union(*(lexical_grams(index.docs[k][2]) for k in topic_ids[max(0,pos-1):pos+2]))
        local[tid].update(context)
        rank=(len(context),sum(index.lexical_df[g]==1 for g in context))
        if tid not in candidates or rank>candidates[tid][0]: candidates[tid]=(rank,ref,chunk)
    result={}
    for tid,refs in hits.items():
        roots=local[tid]; distinct={g for g in roots if index.lexical_df[g]==1}
        result[tid]=(len(refs),roots,distinct,candidates[tid][1],candidates[tid][2])
    return result


def recover(index,q,solution,previous):
    from .topic_classifier import Candidate, Match, lexical_grams
    if len(index.topic_docs)<2: return previous
    evidence=answer_evidence(index,q,solution)
    if len(evidence)!=1: return previous
    tid,(refs,roots,distinct,ref,chunk)=next(iter(evidence.items()))
    # The answer alone is not sufficient. A specific stem root near a repeated
    # answer, or two stem roots (one exclusive) near a single answer, is required.
    if not distinct or not (refs>=2 or len(roots)>=2): return previous
    st={g for g in lexical_grams(q.stem)-lexical_grams(q.options[solution]) if len(g)==1}
    # Do not override a markedly stronger subject signal in another topic.
    scores={t:sum(2 if index.lexical_df[g]==1 else 1 for g in st if bag[g]) for t,bag in index.lexical.items()}
    if any(v>scores[tid]+1 for t,v in scores.items() if t!=tid): return previous
    cand=Candidate(tid,index.names[tid],ref,chunk,float(len(roots)+refs),False,len(roots),len(roots)/max(1,len(st)),False,1.)
    return Match('topic',(cand,),f'Solución oficial específica en un único tema, con contexto del enunciado ({refs} fragmentos; {len(roots)} términos locales).')
