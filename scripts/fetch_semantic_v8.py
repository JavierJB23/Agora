"""Build-time download only; fixed upstream revision and model checksum."""
from pathlib import Path
from hashlib import sha256
from urllib.request import urlopen
import shutil, time

ROOT=Path(__file__).resolve().parent.parent
DEST=ROOT/'assets'/'semantic_v8'; DEST.mkdir(parents=True,exist_ok=True)
BASE='https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/a2817895426db05d2c8baa424e48042c723c8ba2/'
for src,name,digest in [('onnx/model_quint8_avx2.onnx','model.onnx','98a01d88b7de996cdea58c32ca71208c09968d143798814b2ea09d3439dc334f'),('tokenizer.json','tokenizer.json',None)]:
    dst=DEST/name; tmp=dst.with_suffix('.tmp')
    for attempt in range(3):
        try:
            with urlopen(BASE+src,timeout=120) as r,tmp.open('wb') as w: shutil.copyfileobj(r,w)
            if digest:
                with tmp.open('rb') as f: actual=sha256(f.read()).hexdigest()
                if actual!=digest: raise RuntimeError('Checksum incorrecto: '+name)
            else:
                import json
                with tmp.open(encoding='utf-8') as f: json.load(f)
            tmp.replace(dst); break
        except Exception:
            tmp.unlink(missing_ok=True)
            if attempt==2: raise
            time.sleep(3)
    print(name,dst.stat().st_size)
