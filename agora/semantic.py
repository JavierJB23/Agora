"""Local multilingual retrieval. No network, no generated answers, no confidence percentages.
The model is downloaded and integrity checked at build time, not on the user's PC.
"""
import os, sys, json, hashlib, re
from pathlib import Path
from collections import defaultdict
from dataclasses import dataclass
import numpy as np

REVISION='761b726dd34fb83930e26aab4e9ac3899aa1fa78'
CACHE_VERSION='e5-small-int8-v1-160w'
FILES={'model_quantized.onnx':('onnx/model_quantized.onnx','f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193'), 'tokenizer.json':('tokenizer.json','0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39')}

def model_dir():
    return Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parents[1]))/'assets'/'semantic'

def available():
    return not os.environ.get('AGORA_DISABLE_SEMANTIC') and all((model_dir()/f).is_file() for f in FILES)

class Encoder:
    def __init__(self, directory=None):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        path=Path(directory or model_dir()); self.tokenizer=Tokenizer.from_file(str(path/'tokenizer.json'))
        self.tokenizer.enable_truncation(max_length=384); self.tokenizer.enable_padding(pad_id=1,pad_token='<pad>')
        options=ort.SessionOptions(); options.intra_op_num_threads=min(4,os.cpu_count() or 1); options.inter_op_num_threads=1
        self.session=ort.InferenceSession(str(path/'model_quantized.onnx'),sess_options=options,providers=['CPUExecutionProvider'])
        self.inputs={x.name for x in self.session.get_inputs()}; self.outputs={x.name for x in self.session.get_outputs()}
        if 'last_hidden_state' not in self.outputs: raise RuntimeError('Salida del modelo E5 incompatible.')
    def encode(self,texts,kind):
        if not texts: return np.empty((0,384),dtype=np.float32)
        all_vectors=[]
        for start in range(0,len(texts),8):
            tokens=self.tokenizer.encode_batch([kind+': '+t for t in texts[start:start+8]])
            mask=np.asarray([t.attention_mask for t in tokens],dtype=np.int64)
            feed={'input_ids':np.asarray([t.ids for t in tokens],dtype=np.int64),'attention_mask':mask,'token_type_ids':np.asarray([t.type_ids for t in tokens],dtype=np.int64)}
            hidden=self.session.run(['last_hidden_state'],{k:v for k,v in feed.items() if k in self.inputs})[0]
            v=(hidden*mask[...,None]).sum(1)/np.maximum(mask.sum(1,keepdims=True),1)
            v=np.asarray(v,dtype=np.float32); v/=np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-12)
            if v.shape[1]!=384 or not np.isfinite(v).all(): raise RuntimeError('Vectores E5 inválidos.')
            all_vectors.append(v)
        return np.concatenate(all_vectors)

@dataclass(frozen=True)
class Window:
    topic_id:str
    parts:tuple
    @property
    def body(self): return '\n'.join(t for _,t in self.parts)

def windows(fragments):
    """Preserve real references and original excerpts. Never mix documents."""
    grouped=defaultdict(list)
    for tid,ref,body in fragments:
        tokens=list(re.finditer(r'\S+',body))
        if not tokens: continue
        for i in range(0,len(tokens),120):
            grouped[tid].append((ref,body[tokens[i].start():tokens[min(i+159,len(tokens)-1)].end()]))
            if i+160>=len(tokens): break
    result={}
    for tid,parts in grouped.items():
        out=[]; i=0
        while i<len(parts):
            j=i; count=0
            while j<len(parts):
                n=len(parts[j][1].split())
                if j>i and count+n>160: break
                count+=n; j+=1
            out.append(Window(tid,tuple(parts[i:j])))
            if j==len(parts): break
            i=max(i+1,j-1) # one overlapping paragraph, but always advance
        result[tid]=out
    return result

def _cached_vectors(encoder,items,cache,notify=None):
    signature=hashlib.sha256(json.dumps([CACHE_VERSION,REVISION,[(w.topic_id,w.parts) for w in items]],ensure_ascii=False).encode()).hexdigest()
    path=cache/(signature+'.npy') if cache else None
    if path and path.is_file():
        try:
            v=np.load(path,allow_pickle=False)
            if v.shape==(len(items),384) and v.dtype==np.float32 and np.isfinite(v).all() and np.allclose(np.linalg.norm(v,axis=1),1,atol=.01): return v
        except (ValueError,OSError): pass
    vectors=[]
    for i in range(0,len(items),32):
        if notify: notify(i,len(items))
        vectors.append(encoder.encode([w.body for w in items[i:i+32]],'passage'))
    v=np.concatenate(vectors)
    if path:
        try:
            cache.mkdir(parents=True,exist_ok=True); tmp=path.with_suffix('.tmp')
            with tmp.open('wb') as f: np.save(f,v,allow_pickle=False)
            tmp.replace(path)
        except OSError: pass # cache is an optimization, not user data
    return v

class SemanticIndex:
    def __init__(self,fragments,names,cache=None,progress=None,encoder=None):
        self.encoder=encoder or Encoder(); self.windows=[]; self.names=names; vectors=[]; self.cache=Path(cache) if cache else None
        groups=windows(fragments); total=sum(map(len,groups.values())); done=0
        for tid,items in groups.items():
            if progress: progress('Indexando temario: '+names[tid],done,total)
            v=_cached_vectors(self.encoder,items,self.cache,lambda i,n:progress('Indexando temario: '+names[tid],done+i,total) if progress else None)
            self.windows.extend(items); vectors.append(v); done+=len(items)
        self.matrix=np.concatenate(vectors) if vectors else np.empty((0,384),dtype=np.float32)
        if progress: progress('Índice semántico preparado',total,total)
    def search(self,stem,answer,options,negative=False):
        if not len(self.windows): return []
        # Two independent query views; the official answer is context, never a new answer.
        full=stem+' '+(' '.join(options) if negative else answer)
        v=self.encoder.encode([stem,full],'query'); scores=self.matrix@v.T
        combined=.45*scores[:,0]+.55*scores[:,1]
        # return the strongest few windows per topic, not a single forced nearest neighbour
        order=np.argsort(-combined,kind='stable'); result=[]; counts=defaultdict(int)
        for i in order:
            w=self.windows[int(i)]
            if counts[w.topic_id]>=3: continue
            counts[w.topic_id]+=1; result.append((w,float(combined[i]),float(scores[i,0])))
            if len(result)>=24: break
        return result

_ENCODER=None
def build(fragments,names,cache,progress=None):
    global _ENCODER
    if not fragments: return None
    if not available():
        if getattr(sys,'frozen',False) and not os.environ.get('AGORA_DISABLE_SEMANTIC'):
            raise RuntimeError('Faltan los archivos del motor semántico incluido. Reinstala esta versión de Ágora.')
        return None
    if _ENCODER is None: _ENCODER=Encoder()
    return SemanticIndex(fragments,names,cache,progress,_ENCODER)

def smoke():
    e=Encoder(); passages=['La exposición con prevención de respuesta es un tratamiento del trastorno obsesivo compulsivo.', 'El impuesto sobre bienes inmuebles grava la titularidad de los inmuebles.', 'La fotosíntesis convierte energía lumínica en energía química.']
    v=e.encode(passages,'passage'); q=e.encode(['¿Qué intervención ayuda a afrontar obsesiones sin realizar rituales?'],'query')[0]
    if int(np.argmax(v@q))!=0: raise RuntimeError('E5 no supera la prueba semántica en español.')
    from .topic_match import TopicIndex
    from .questionnaires import Question
    fragments=[(str(i),'Párrafo 1',t) for i,t in enumerate(passages)]
    names={str(i):str(i) for i in range(len(passages))}
    index=TopicIndex(fragments,names); index.semantic=SemanticIndex(fragments,names,encoder=e)
    q=Question('1','¿Qué intervención ayuda a afrontar obsesiones sin realizar rituales?',{'A':'Exposición con prevención de respuesta','B':'Relajación muscular'},'Página 1')
    m=index.find(q,'A')
    if not m.candidates or m.candidates[0].topic_id!='0' or m.candidates[0].excerpt not in passages[0]: raise RuntimeError('La integración E5 no recuperó la fuente esperada.')
    q=Question('2','¿Cuál es la masa de Júpiter?',{'A':'1,9 × 10^27 kg','B':'5,9 × 10^24 kg'},'Página 1')
    if index.find(q,'A').state in ('strong','topic'): raise RuntimeError('E5 asignó una pregunta sin información documental.')
    return True
