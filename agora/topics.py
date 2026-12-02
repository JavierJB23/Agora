"""Local study library: original documents and traceable text fragments.
No question/topic inference and no dependency on the optical answer reader.
"""
from dataclasses import dataclass
from pathlib import Path
from io import BytesIO
from hashlib import sha256
from uuid import uuid4
import re, json, zipfile
from xml.etree import ElementTree as ET
from .answer_import import MAX_BYTES, KEY_EXTENSIONS
from .progress import matches, normalize

EXTENSIONS=KEY_EXTENSIONS
MAX_TEXT=4_000_000
NS='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'

@dataclass(frozen=True)
class Fragment:
    reference: str
    text: str

@dataclass(frozen=True)
class Extracted:
    fragments: tuple
    status: str
    detail: str=''


def extract_topic(name,data):
    suffix=Path(name).suffix.lower()
    if suffix not in EXTENSIONS or not data or len(data)>MAX_BYTES:
        raise ValueError('Formato no admitido o archivo vacío/demasiado grande.')
    parts=[]; size=0; missing=0; limited=False; recovered=0
    def add(ref,text):
        nonlocal size,limited
        text=(text or '').strip()
        if not text: return False
        remaining=MAX_TEXT-size
        if len(text)>remaining: limited=True
        if remaining>0:
            parts.append(Fragment(ref,text[:remaining])); size+=min(remaining,len(text))
        return True
    if suffix=='.pdf':
        from pypdf import PdfReader
        doc=PdfReader(BytesIO(data))
        if doc.is_encrypted and not doc.decrypt(''): raise ValueError('El PDF está protegido con contraseña.')
        if not len(doc.pages): raise ValueError('El PDF no tiene páginas.')
        for i,page in enumerate(doc.pages,1):
            try: value=page.extract_text() or ''
            except Exception: value=''
            # Native text is preferred: PDF highlights/comments are separate
            # annotation objects, not page text. Recover only image-dominated
            # pages or pages with no meaningful text; retain any native text if OCR fails.
            if len(re.findall(r'[^\W\d_]{2,}',value))<12:
                try:
                    from .topic_ocr import pdf_page_text
                    ocr=pdf_page_text(data,i-1)
                    if len(ocr)>len(value.strip())+20:
                        value=ocr; recovered+=1
                except Exception: pass
            if not add(f'Página {i}',value): missing+=1
            if limited: break
    elif suffix=='.docx':
        with zipfile.ZipFile(BytesIO(data)) as z:
            info=z.getinfo('word/document.xml')
            if info.file_size>MAX_BYTES: raise ValueError('Documento Word demasiado grande.')
            root=ET.fromstring(z.read(info))
        body=root.find(NS+'body')
        if body is None: raise ValueError('Documento Word sin contenido.')
        # Preserve actual order and stable paragraph references (including table cells).
        for i,p in enumerate(body.iter(NS+'p'),1):
            value=''.join((e.text or '') if e.tag==NS+'t' else '\t' if e.tag==NS+'tab' else '\n' if e.tag==NS+'br' else '' for e in p.iter())
            add(f'Párrafo {i}',value)
            if limited: break
    else:
        from PIL import Image
        from .topic_ocr import printed_text
        with Image.open(BytesIO(data)) as im: value=printed_text(im)
        if not add('Imagen 1',value):
            return Extracted((),'pending','Imagen original conservada; OCR sin texto fiable o motor no disponible.')
        recovered+=1
    if not parts: return Extracted((),'pending','No se encontró texto seleccionable; puede requerir OCR.')
    if missing or limited:
        return Extracted(tuple(parts),'partial',('Páginas sin texto: '+str(missing)+'. ' if missing else '')+('Límite de texto alcanzado. ' if limited else '')+(f'OCR local: {recovered} páginas/imágenes. ' if recovered else ''))
    return Extracted(tuple(parts),'ready',f'OCR local: {recovered} páginas/imágenes; reconocimiento aproximado.' if recovered else '')


def suggest_metadata(name,extracted):
    stem=Path(name).stem.strip()
    # Only an explicit topic heading or a topic-number filename suggests a number.
    first=extracted.fragments[0].text.splitlines()[0].strip() if extracted.fragments else ''
    match=re.match(r'^\s*(?:tema\s*|t\s*)(\d{1,5})(?:\b|$)',first,re.I) or re.match(r'^\s*(?:tema\s*|t\s*)(\d{1,5})(?:\b|$)',stem,re.I)
    number=match[1] if match else ''
    title=stem
    if number and re.fullmatch(r'(?:tema\s*|t\s*)\d+',stem,re.I):
        title=f'Tema {number}'
        if re.fullmatch(r'tema\s*\d+',first,re.I) and len(extracted.fragments)>1:
            next_text=extracted.fragments[1].text.strip()
            if 5<=len(next_text)<=170: title+=' · '+next_text.rstrip('.')
    return title[:200] or 'Nuevo tema',number


def schema(db):
    db.execute('''CREATE TABLE IF NOT EXISTS study_topics (
      id TEXT PRIMARY KEY, name TEXT NOT NULL, number TEXT NOT NULL, category TEXT NOT NULL,
      filename TEXT NOT NULL, digest TEXT NOT NULL UNIQUE, data BLOB NOT NULL,
      created TEXT NOT NULL, updated TEXT NOT NULL, status TEXT NOT NULL, detail TEXT NOT NULL)''')
    db.execute('''CREATE TABLE IF NOT EXISTS study_fragments (
      topic_id TEXT NOT NULL REFERENCES study_topics(id) ON DELETE CASCADE,
      ordinal INTEGER NOT NULL, reference TEXT NOT NULL, text TEXT NOT NULL,
      PRIMARY KEY(topic_id,ordinal))''')


class TopicLibrary:
    def __init__(self,storage): self.storage=storage
    @staticmethod
    def metadata(name,number='',category=''):
        name=name.strip(); number=number.strip(); category=category.strip()
        if not name or len(name)>200: raise ValueError('Introduce un nombre de 1 a 200 caracteres.')
        if len(number)>20 or len(category)>120: raise ValueError('Número o bloque demasiado largo.')
        return name,number,category
    @staticmethod
    def digest(data): return sha256(data).hexdigest()
    def duplicate(self,data):
        with self.storage.connection() as db:
            return db.execute('SELECT id,name FROM study_topics WHERE digest=?',(self.digest(data),)).fetchone()
    def add(self,filename,data,name,number='',category='',extracted=None):
        name,number,category=self.metadata(name,number,category)
        # Extraction failure never leaves a half-imported topic.
        extracted=extract_topic(filename,data) if extracted is None else extracted
        if Path(filename).suffix.lower() not in EXTENSIONS or not data or len(data)>MAX_BYTES: raise ValueError('Archivo no válido.')
        tid=uuid4().hex; now=self.storage.timestamp()
        with self.storage.connection() as db:
            existing=db.execute('SELECT name FROM study_topics WHERE digest=?',(self.digest(data),)).fetchone()
            if existing: raise ValueError('Este documento ya está guardado como '+existing[0]+'.')
            db.execute('INSERT INTO study_topics VALUES (?,?,?,?,?,?,?,?,?,?,?)',(tid,name,number,category,Path(filename).name,self.digest(data),data,now,now,extracted.status,extracted.detail))
            db.executemany('INSERT INTO study_fragments VALUES (?,?,?,?)',[(tid,i,f.reference,f.text) for i,f in enumerate(extracted.fragments,1)])
        return tid
    def entries(self,query='',sort='new',category=None):
        with self.storage.connection() as db:
            db.row_factory=__import__('sqlite3').Row
            rows=[dict(r) for r in db.execute('SELECT id,name,number,category,filename,length(data) AS size,created,updated,status,detail FROM study_topics')]
        rows=[r for r in rows if (category is None or r['category']==category) and matches(query,r['name'],r['number'],r['category'],r['filename'])]
        def natural(s): return tuple((0,int(p)) if p.isdigit() else (1,p) for p in re.split(r'(\d+)',normalize(s)))
        if sort in ('az','za'): return sorted(rows,key=lambda r:natural(r['name']),reverse=sort=='za')
        if sort=='number': return sorted(rows,key=lambda r:(not bool(r['number']),natural(r['number']),natural(r['name'])))
        return sorted(rows,key=lambda r:(r['created'],r['id']),reverse=sort!='old')
    def load(self,tid):
        with self.storage.connection() as db:
            row=db.execute('SELECT filename,data FROM study_topics WHERE id=?',(tid,)).fetchone()
        if not row: raise ValueError('El tema ya no existe.')
        return row
    def fragments(self,tid,query=''):
        with self.storage.connection() as db:
            rows=db.execute('SELECT reference,text FROM study_fragments WHERE topic_id=? ORDER BY ordinal',(tid,)).fetchall()
        return [Fragment(ref,body) for ref,body in rows if matches(query,body,ref)]
    def edit(self,tid,name,number='',category=''):
        name,number,category=self.metadata(name,number,category)
        with self.storage.connection() as db:
            cur=db.execute('UPDATE study_topics SET name=?,number=?,category=?,updated=? WHERE id=?',(name,number,category,self.storage.timestamp(),tid))
            if not cur.rowcount: raise ValueError('El tema ya no existe.')
            db.execute('UPDATE attempt_topic_links SET topic_name=? WHERE topic_id=?',(name,tid))
    def delete(self,tid):
        with self.storage.connection() as db:
            cur=db.execute('DELETE FROM study_topics WHERE id=?',(tid,))
            if cur.rowcount: db.execute('DELETE FROM attempt_topic_links WHERE topic_id=?',(tid,))
            return bool(cur.rowcount)


def recover_incomplete_topics(storage):
    """Retry archived incomplete or sparse PDF documents on explicit update.

    Never erase existing usable text if recovery fails. Keep IDs and original bytes.
    """
    lib=TopicLibrary(storage); count=0
    for entry in lib.entries():
        tid=entry['id']
        if Path(entry['filename']).suffix.lower()=='.docx': continue
        old=lib.fragments(tid)
        sparse=any(len(re.findall(r'[^\W\d_]{2,}',f.text))<12 for f in old)
        if entry['status'] not in ('pending','partial') and not sparse: continue
        try:
            filename,data=lib.load(tid); result=extract_topic(filename,data)
            by_ref={f.reference:f for f in old}
            # Do not replace native text that was already readable. Recover
            # missing pages and sparse text layers; never drop old fragments.
            for f in result.fragments:
                prev=by_ref.get(f.reference)
                if prev is None or (len(re.findall(r'[^\W\d_]{2,}',prev.text))<12 and len(f.text)>len(prev.text)+20):
                    by_ref[f.reference]=f
            def order(f):
                n=re.search(r'(\d+)$',f.reference)
                return (int(n[1]) if n else 0,f.reference)
            merged=sorted(by_ref.values(),key=order)
            if sum(len(f.text) for f in merged)<=sum(len(f.text) for f in old): continue
            if sum(len(f.text) for f in merged)>MAX_TEXT: continue
            with storage.connection() as db:
                db.execute('DELETE FROM study_fragments WHERE topic_id=?',(tid,))
                db.executemany('INSERT INTO study_fragments VALUES (?,?,?,?)',[(tid,i,f.reference,f.text) for i,f in enumerate(merged,1)])
                db.execute('UPDATE study_topics SET status=?,detail=?,updated=? WHERE id=?',(result.status,result.detail,storage.timestamp(),tid))
            count+=1
        except Exception:
            continue
    return count
