"""Local multilingual embeddings, used only to recover uncertain topic links.
No network access at runtime. Derived vectors are disposable and cached locally.
"""
from pathlib import Path
from hashlib import sha256
import os, sqlite3, sys
import numpy as np

REVISION='a2817895426db05d2c8baa424e48042c723c8ba2'
MODEL_DIR=Path(__file__).resolve().parent.parent/'assets'/'semantic_v8'
DIM=384
_error=''
_encoder=None


def enabled():
    # Normal source tests keep their deterministic lexical baseline; packaged
    # releases enable the real engine automatically. Dedicated CI tests opt in.
    return bool(getattr(sys,'frozen',False) or os.environ.get('AGORA_TEST_SEMANTIC')=='1')


def retry():
    global _error
    _error=''


def status():
    if _error: return 'Motor semántico no disponible: '+_error
    if not (MODEL_DIR/'model.onnx').is_file() or not (MODEL_DIR/'tokenizer.json').is_file(): return 'Motor semántico no incluido en esta ejecución.'
    return 'MiniLM multilingüe local · '+('cargado' if _encoder is not None else 'disponible, carga bajo demanda')


class Encoder:
    def __init__(self, directory=MODEL_DIR):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self.tokenizer=Tokenizer.from_file(str(directory/'tokenizer.json'))
        self.tokenizer.enable_truncation(max_length=128)
        pad=self.tokenizer.token_to_id('<pad>')
        if pad is None: raise RuntimeError('El tokenizador no contiene <pad>')
        self.tokenizer.enable_padding(pad_id=pad,pad_token='<pad>')
        options=ort.SessionOptions(); options.intra_op_num_threads=min(4,os.cpu_count() or 1); options.inter_op_num_threads=1
        self.session=ort.InferenceSession(str(directory/'model.onnx'),sess_options=options,providers=['CPUExecutionProvider'])
        self.inputs={i.name for i in self.session.get_inputs()}

    def encode(self,texts):
        if not texts: return np.empty((0,DIM),dtype=np.float32)
        encoded=self.tokenizer.encode_batch(list(texts))
        mask=np.asarray([e.attention_mask for e in encoded],dtype=np.int64)
        fields={'input_ids':np.asarray([e.ids for e in encoded],dtype=np.int64),'attention_mask':mask,'token_type_ids':np.asarray([e.type_ids for e in encoded],dtype=np.int64)}
        outputs=self.session.run(None,{k:fields[k] for k in self.inputs})
        hidden=next((x for x in outputs if x.ndim==3 and x.shape[-1]==DIM),None)
        if hidden is None: raise RuntimeError('Salida inesperada del modelo semántico')
        vectors=(hidden*mask[...,None]).sum(axis=1)/np.maximum(mask.sum(axis=1,keepdims=True),1)
        vectors=np.asarray(vectors,dtype=np.float32)
        vectors/=np.maximum(np.linalg.norm(vectors,axis=1,keepdims=True),1e-8)
        if not np.isfinite(vectors).all(): raise RuntimeError('Vectores semánticos inválidos')
        return vectors


def encoder():
    global _encoder
    if _encoder is None: _encoder=Encoder()
    return _encoder


def passages(index):
    # Group short neighboring fragments; retain separate topics and avoid
    # truncating long passages to their first sentence only.
    result=[]
    for tid,ids in index.topic_docs.items():
        pending=[]
        for n in ids:
            tokens=index.docs[n][2].split()
            if len(tokens)<38:
                pending.extend(tokens)
                if len(pending)<55: continue
                tokens=pending; pending=[]
            elif pending:
                tokens=pending+tokens; pending=[]
            for i in range(0,len(tokens),45):
                chunk=' '.join(tokens[i:i+65])
                if chunk: result.append((tid,chunk))
                if i+65>=len(tokens): break
        if pending: result.append((tid,' '.join(pending)))
    return list(dict.fromkeys(result))


def cached_vectors(directory,texts,model,progress=None):
    keys=[sha256((REVISION+'|128|mean|'+s).encode()).hexdigest() for s in texts]
    result={}
    db=sqlite3.connect(Path(directory)/'semantic-v8-cache.sqlite3')
    try:
        db.execute('CREATE TABLE IF NOT EXISTS embeddings (key TEXT PRIMARY KEY, vector BLOB NOT NULL)')
        for i in range(0,len(keys),500):
            batch=list(set(keys[i:i+500])); placeholders=','.join('?' for _ in batch)
            if not batch: continue
            for key,blob in db.execute('SELECT key,vector FROM embeddings WHERE key IN ('+placeholders+')',batch):
                v=np.frombuffer(blob,dtype='<f4')
                if v.shape==(DIM,) and np.isfinite(v).all() and .95<np.linalg.norm(v)<1.05: result[key]=v
        missing={k:t for k,t in zip(keys,texts) if k not in result}; items=list(missing.items())
        for i in range(0,len(items),16):
            if progress: progress('Indexando significado del temario',i,len(items))
            batch=items[i:i+16]; vectors=model.encode([t for _,t in batch])
            for (key,_),v in zip(batch,vectors): result[key]=v
            db.executemany('INSERT OR REPLACE INTO embeddings VALUES (?,?)',[(k,v.astype('<f4').tobytes()) for (k,_),v in zip(batch,vectors)]); db.commit()
        return np.stack([result[k] for k in keys]) if keys else np.empty((0,DIM),dtype=np.float32)
    finally: db.close()


class SemanticRecovery:
    def __init__(self,index,directory,model=None):
        self.index=index; self.directory=directory; self.model=model; self.rows=None; self.matrix=None; self.progress=None; self.contrast=None

    def find(self,q,solution,previous):
        global _error
        from .topic_classifier import Match, NEG, GENERIC, phrase, terms, lexical_grams
        if q.review or solution not in q.options or not q.stem.strip() or len(self.index.topic_docs)<2: return previous
        if _error and self.model is None: return previous
        try:
            model=self.model or encoder()
            if self.rows is None:
                rows=passages(self.index)
                if not rows: return previous
                matrix=cached_vectors(self.directory,[t for _,t in rows],model,self.progress)
                self.rows=rows; self.matrix=matrix
            stem=q.stem; answer=q.options[solution]
            neg=bool(NEG.search(phrase(stem))); generic=bool(GENERIC.search(phrase(answer)))
            # Generic answers do not carry a concept. Negative stems must not
            # be classified by the excluded option, or by lone distractors.
            if neg or generic: answer=''
            if len(terms(stem+' '+answer))<2: return previous
            queries=[stem+' '+answer if answer else stem,stem]
            if answer: queries.append(answer)
            scores=self.matrix @ model.encode(queries).T
            best={}
            for i,(tid,body) in enumerate(self.rows):
                combined,subject=map(float,scores[i,:2]); a=float(scores[i,2]) if answer else subject
                score=.72*combined+.18*subject+.10*a
                if tid not in best or score>best[tid][0]: best[tid]=(score,combined,subject,a,body)
            ranked=sorted(best.items(),key=lambda x:(-x[1][0],x[0]))
            if len(ranked)<2: return previous
            tid,(score,combined,subject,a,body)=ranked[0]; margin=score-ranked[1][1][0]
            reason='MiniLM: '+ '; '.join(f'{self.index.names[t]} (conjunto {v[0]:.3f}, enunciado {v[2]:.3f}, solución {v[3]:.3f})' for t,v in ranked[:3])+f'; margen {margin:.3f}.'
            # Conservative thresholds, not calibrated probabilities. A second
            # signal is required: lexical anchor or very strong paraphrase.
            anchors={g for g in lexical_grams(stem+' '+answer)&lexical_grams(body) if len(g)==1}
            corroborated=bool(anchors) or (combined>=.78 and subject>=.60 and margin>=.12)
            if score<.59 or combined<.60 or margin<.075 or not corroborated or ((neg or generic) and subject<.65):
                # An exact, discriminative answer can be lost when a short
                # answer is embedded together with a long question. Rank its
                # channel independently, then require semantic subject support.
                if answer:
                    from .answer_topic_recovery import answer_evidence
                    evidence=answer_evidence(self.index,q,solution)
                    if len(evidence)==1:
                        atid,(refs,roots,distinct,ref,chunk)=next(iter(evidence.items()))
                        own=[i for i,(t,_) in enumerate(self.rows) if t==atid]
                        other=[i for i,(t,_) in enumerate(self.rows) if t!=atid]
                        # Compare answer and question channels at topic level;
                        # the nearest answer passage need not contain the stem.
                        if own and other:
                            av=float(scores[own,2].max()); ar=float(scores[other,2].max())
                            sv=float(scores[own,1].max()); sr=float(scores[other,1].max())
                            reason+=f' Solución específica: {self.index.names[atid]}, similitud {av:.3f}/{ar:.3f}, enunciado {sv:.3f}/{sr:.3f}, {refs} fragmentos.'
                            # No recovery on an isolated mention or if the
                            # question itself points distinctly elsewhere.
                            # Exact corpus evidence is a separate signal: a one-word
                            # embedding against a full paragraph is not a calibrated
                            # measure of whether that word is present. If the unique
                            # answer recurs and both question rankings independently
                            # favor its topic, accept without demanding high cosine
                            # similarity for that short answer itself.
                            exact_convergence=(refs>=3 and atid==tid and score>=.54
                                and margin>=.035 and sv>=.58 and sv-sr>=.025)
                            reason+=f' Contraste de solución literal: {"convergente" if exact_convergence else "no concluyente"}.'
                            if ((refs>=2 or len(roots)>=2) and av>=.54 and av-ar>=.08 and sv>=.38 and sv>=sr-.035) or exact_convergence:
                                from .topic_classifier import Candidate
                                c=Candidate(atid,self.index.names[atid],ref,chunk,av,False,len(roots),0,False,1.)
                                return Match('topic',(c,),reason+' Vínculo por solución específica y contexto semántico.')
                # Two independent channels may agree even if the combined
                # ranking misses the original large margin. Require local
                # lexical corroboration from BOTH sides, not just common words.
                if answer:
                    own=[i for i,(t,_) in enumerate(self.rows) if t==tid]
                    other=[i for i,(t,_) in enumerate(self.rows) if t!=tid]
                    sg={g for g in lexical_grams(stem)&lexical_grams(body) if len(g)==1}
                    ag={g for g in lexical_grams(answer)&lexical_grams(body) if len(g)==1}
                    distinct_s={g for g in sg-ag if self.index.lexical_df[g]==1}
                    distinct_a={g for g in ag-sg if self.index.lexical_df[g]==1}
                    if own and other and distinct_s and distinct_a:
                        sm=float(scores[own,1].max()-scores[other,1].max())
                        am=float(scores[own,2].max()-scores[other,2].max())
                        reason+=f' Contraste independiente: enunciado {sm:.3f}, solución {am:.3f}.'
                        if score>=.53 and combined>=.54 and margin>=.035 and subject>=.43 and a>=.43 and sm>=.025 and am>=.025:
                            from .topic_classifier import Candidate
                            c=Candidate(tid,self.index.names[tid],'',body,score,False,len(sg|ag),0,False,0)
                            return Match('topic',(c,),reason+' Vínculo por convergencia de enunciado y solución.')
                from .semantic_contrast import PassageContrast
                if self.contrast is None: self.contrast=PassageContrast(self.rows)
                return self.contrast.recover(self.index,q,answer,scores,ranked,previous,reason)
            cand=self.index.topic_candidate(tid,q,q.options[solution],score)
            if cand is None:
                # A genuine paraphrase need not contain exact lexical matches.
                from .topic_classifier import Candidate
                cand=Candidate(tid,self.index.names[tid],'',body,score,False,len(anchors),0,False,0)
            return Match('topic',(cand,),reason+' Vínculo temático semántico.')
        except Exception as exc:
            _error=f'{type(exc).__name__}: {exc}'
            return previous
