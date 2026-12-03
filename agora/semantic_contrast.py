"""Independent evidence for ambiguous topics, derived solely from imported text.
Shared passages are not votes for one of the topics that contain them.
"""
from collections import defaultdict


def shingles(text):
    from .topic_classifier import words
    w=words(text)
    # Runtime-only fingerprints: no raw text or embeddings are exported.
    return {hash(tuple(w[i:i+8])) for i in range(len(w)-7)}


class PassageContrast:
    def __init__(self, rows):
        self.rows=rows
        self.by_topic=defaultdict(set)
        self.fingerprints=[]
        for tid,text in rows:
            marks=shingles(text)
            self.fingerprints.append(marks)
            self.by_topic[tid].update(marks)
        self._shared={}

    def shared_with(self,i):
        if i not in self._shared:
            tid,_=self.rows[i]; marks=self.fingerprints[i]
            # Different pagination/window boundaries do not prevent detection.
            self._shared[i]=tuple(t for t,other in self.by_topic.items()
                if t!=tid and len(marks)>=4 and len(marks & other)/len(marks)>=.80)
        return self._shared[i]

    def recover(self,index,q,answer,scores,ranked,previous,reason):
        from .topic_classifier import lexical_grams, Candidate, Match
        st=lexical_grams(q.stem); at=lexical_grams(answer)
        best={}; shared=[]
        # Compare strongest *independent* evidence. Shared passages remain in
        # the initial ranking and are explicitly reported, not silently deleted.
        for i in sorted(range(len(self.rows)),key=lambda i:-float(scores[i,0])):
            tid,body=self.rows[i]
            combined,subject=map(float,scores[i,:2]); a=float(scores[i,2]) if answer else subject
            score=.72*combined+.18*subject+.10*a
            if score<.48: continue
            peers=self.shared_with(i)
            if peers:
                if len(shared)<3 and score>=ranked[0][1][0]-.06:
                    shared.append((tid,peers))
                continue
            if tid not in best or score>best[tid][0]: best[tid]=(score,combined,subject,a,body)
        if shared:
            pairs=sorted({tuple(sorted((index.names[t],index.names[p]))) for t,peers in shared for p in peers})
            reason+=' Pasajes compartidos (≥80 % de secuencias de 8 palabras): '+ '; '.join(' / '.join(p) for p in pairs)+'.'
        order=sorted(best.items(),key=lambda x:(-x[1][0],x[0]))
        if order:
            reason+=' Evidencia independiente: '+ '; '.join(f'{index.names[t]} {v[0]:.3f}' for t,v in order[:3])+'.'
        if len(order)<2: return Match(previous.state,previous.candidates,reason+' Evidencia insuficiente.')
        tid,(score,combined,subject,a,body)=order[0]
        runner=order[1][1][0]; margin=score-runner
        cg=lexical_grams(body); sh=st&cg; ah=at&cg
        unique_s={g for g in sh if index.lexical_df[g]==1}
        unique_a={g for g in ah if index.lexical_df[g]==1}
        # No tie-breaking from arbitrary order, topic size or exam numbering.
        # A discriminative phrase in the stem, or independent answer plus
        # multiple subject anchors, must support a clear nonshared passage.
        subject_anchor=len({g for g in sh if len(g)==1})>=2
        phrase_anchor=any(len(g)==2 for g in unique_s)
        answer_anchor=bool(unique_a) and bool(unique_s)
        if (score>=.63 and combined>=.65 and subject>=.60 and margin>=.055
            and score>=ranked[0][1][0]-.045 and subject_anchor and (phrase_anchor or answer_anchor)):
            c=Candidate(tid,index.names[tid],'',body,score,False,len(sh|ah),0,False,0)
            return Match('topic',(c,),reason+' Vínculo por evidencia independiente y términos distintivos.')
        return Match(previous.state,previous.candidates,reason+' Evidencia insuficiente.')
