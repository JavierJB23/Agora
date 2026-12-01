"""CI only: immutable, hash-checked public model files, never user documents."""
import sys, hashlib, time, urllib.request
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from agora.semantic import FILES,REVISION,model_dir,smoke
p=model_dir(); p.mkdir(parents=True,exist_ok=True)
def digest(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
for name,(remote,expected) in FILES.items():
    out=p/name
    if out.exists() and digest(out)==expected: continue
    for attempt in range(3):
        tmp=p/(name+'.part')
        try:
            url=f'https://huggingface.co/Xenova/multilingual-e5-small/resolve/{REVISION}/{remote}'
            with urllib.request.urlopen(url,timeout=120) as r,tmp.open('wb') as f:
                while block:=r.read(1024*1024): f.write(block)
            if digest(tmp)!=expected: raise RuntimeError('SHA256 incorrecto: '+name)
            tmp.replace(out); break
        except Exception:
            tmp.unlink(missing_ok=True)
            if attempt==2: raise
            time.sleep(3)
print('Modelo verificado por SHA256; prueba de inferencia:',smoke())
