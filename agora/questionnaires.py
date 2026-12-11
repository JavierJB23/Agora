"""Local questionnaire extraction and immutable document snapshots. No answer inference."""
from dataclasses import dataclass, asdict
from pathlib import Path
from io import BytesIO
import re, json, unicodedata, hashlib
from .topics import extract_topic
EXTENSIONS=('.pdf','.docx')
from .progress import matches
from .answer_import import MAX_BYTES, PAIR, normalize_key_text, OFFICIAL_TITLE, KEY_HEADING

@dataclass(frozen=True)
class Question:
    number: str
    stem: str
    options: dict
    reference: str
    review: bool=False
    # Only for malformed printed alternatives. Retain the source order and labels.
    raw_options: list | None=None

    def __post_init__(self):
        # RC1 snapshots stored repeated labels inside the preceding option. Decode
        # those snapshots on read without rewriting the database or losing text.
        if self.raw_options is not None or not self.review:
            return
        raw=[]; malformed=False
        for letter,text in self.options.items():
            parts=re.split(r'\s*\[([A-E]) fuera de secuencia\]\s*',text)
            raw.append([letter,parts[0].strip()])
            for i in range(1,len(parts),2):
                raw.append([parts[i],parts[i+1].strip()]); malformed=True
        if list(self.options)!=list('ABCDE'[:len(self.options)]): malformed=True
        if malformed:
            unique={}
            for letter,text in raw: unique.setdefault(letter,text)
            object.__setattr__(self,'options',unique)
            object.__setattr__(self,'raw_options',raw)

    def ordered_options(self):
        """Explicit editor proposal only; never used to determine a solution."""
        raw=self.raw_options
        if not raw or len(raw)>5: return None
        return {letter:pair[1] for letter,pair in zip('ABCDE',raw)}

Q=re.compile(r'^\s*(?:(R\s*[-–]?\s*)?([1-9]\d{0,2})\s*(?:[.,)](?:\s*[-–—])?|[-–—:])\s*)(\D.*)$',re.I)
OPT=re.compile(r'^\s*([A-Ea-e])\s*(?:[.)](?:\s*[-–—])?|[-–—:])\s*(.+)$')
RES=re.compile(r'^\s*(?:preguntas?\s+(?:de\s+)?(?:reserva|repuesto)|reservas?)\s*[:.]?\s*$',re.I)
KEY=re.compile(r'^\s*(?:simulacro\s+\d+\s*[,.:–-]?\s*)?(?:(?:plantilla|tabla|listado)\s+(?:de\s+)?)?(?:soluciones(?:\s+correctas)?|respuestas\s+correctas|solucionario)(?:\s+(?:del?\s+)?simulacro\s+\d+)?\s*[:.]?\s*$',re.I)
NOTE=re.compile(r'^\s*(?:respuesta\s+correcta|soluci[oó]n|explicaci[oó]n|justificaci[oó]n|comentario)\s*[:.\-]',re.I)
def clean(s): return ' '.join(normalize_key_text(s).split())

def parse_fragments(fragments):
    lines=[]
    for ref,body in fragments:
        lines.extend((ref,normalize_key_text(l)) for l in body.splitlines())
    result=[]; warnings=[]; current=None; reserved=False; count={False:0,True:0}; skipped=False; blank=False; last_ref=''
    def finish():
        nonlocal current
        if current is None:return
        number,stem,opts,ref,review=current
        letters=list(opts)
        if not stem or len(opts)<2 or letters!=list('ABCDE'[:len(letters)]) or any(not v for v in opts.values()): review=True
        result.append(Question(number,clean(' '.join(stem)),{k:clean(' '.join(v)) for k,v in opts.items()},ref,review))
        current=None
    for idx,(ref,line) in enumerate(lines):
        s=clean(line); indent=len(line)-len(line.lstrip()); page_change=ref!=last_ref; last_ref=ref
        if not s: blank=True; continue
        if KEY.fullmatch(s) or ((OFFICIAL_TITLE.search(s) or KEY_HEADING.fullmatch(s)) and not Q.match(s) and not OPT.match(s) and any(
            PAIR.search(clean(future)) and not PAIR.sub('',clean(future)).strip(' \t,;|')
            for _,future in lines[idx+1:idx+12]
        )): finish(); break
        if current and len(current[2])>=2 and PAIR.search(s) and not PAIR.sub('',s).strip(' \t,;|'):
            finish(); break
        if RES.fullmatch(s): finish(); reserved=True; skipped=False; blank=False; continue
        m=Q.match(s)
        if m and not re.fullmatch(r'[A-Ea-eXx]',m[3].strip()):
            isres=reserved or bool(m[1]); n=int(m[2]); expected=count[isres]+1
            # Numbered prose in annotations is not a new question. Only accept forward progression;
            # a jump is reported and never renumbers subsequent questions.
            if n==expected or (n>expected and indent<=2 and current and len(current[2])>=2 and not skipped):
                # A numbered note may repeat the upcoming question number. When another
                # candidate for that same number appears before its first alternative,
                # keep the later candidate, not the numbered annotation.
                if current and len(current[2])>=2:
                    repeated=False
                    for _,future in lines[idx+1:]:
                        future=clean(future)
                        if OPT.match(future) or RES.fullmatch(future) or KEY.fullmatch(future): break
                        again=Q.match(future)
                        if again and int(again[2])==n and (reserved or bool(again[1]))==isres:
                            repeated=True; break
                    if repeated: skipped=True; continue
                if n!=expected: warnings.append(f'Numeración incompleta antes de {"R" if isres else ""}{n}.')
                finish(); count[isres]=n; current=[('R' if isres else '')+str(n),[m[3]],{},ref,False]; reserved=isres; skipped=False; blank=False; continue
        if current is None: continue
        if current[2] and NOTE.match(s): skipped=True; blank=False; continue
        if skipped: continue
        a=OPT.match(s)
        if a:
            letter=a[1].upper(); opts=current[2]
            if len(opts)<5 and letter=='ABCDE'[len(opts)]:
                opts[letter]=[a[2]]; blank=False; continue
            # Repeated letters in an explanation are not alternatives.
            if len(opts)>=3 and letter in opts: skipped=True; blank=False; continue
            current[4]=True
            # Keep malformed printed labels visible rather than silently renumbering.
            if opts: opts[next(reversed(opts))].append('['+letter+' fuera de secuencia] '+a[2])
            else: opts[letter]=[a[2]]
            blank=False; continue
        if not current[2]: current[1].append(s)
        else:
            # Layout PDFs: alternatives use indentation; free paragraphs after options are notes.
            # Plain text/Word: blank paragraph or explicit marker delimits annotations.
            if len(current[2])>=2 and ((blank and not page_change) or (indent<=2 and not ref.startswith('Párrafo'))):
                skipped=True; blank=False; continue
            current[2][next(reversed(current[2]))].append(s)
        blank=False
    finish()
    if not result or not any(len(q.options)>=2 for q in result): raise ValueError('No se han encontrado enunciados numerados con alternativas.')
    if any(q.review for q in result): warnings.append('Hay preguntas que requieren revisar sus alternativas.')
    return result,warnings

def extract_questions(name,data):
    try:
        return _extract_questions(name,data)
    except (ValueError,RuntimeError,TypeError,KeyError,IndexError,AttributeError,OSError) as exc:
        from . import VERSION
        raise ValueError(f'{exc}\n\nLector de enunciados · Ágora v{VERSION}\nArchivo: {Path(name).name}') from exc


def _extract_questions(name,data):
    suffix=Path(name).suffix.lower()
    if suffix not in EXTENSIONS or not data or len(data)>MAX_BYTES: raise ValueError('Formato o tamaño no válido.')
    fragments=[]; extraction_warnings=[]
    if suffix=='.pdf':
        from pypdf import PdfReader
        reader=PdfReader(BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(''): raise ValueError('PDF protegido.')
        if len(reader.pages)>300: raise ValueError('El PDF supera 300 páginas.')
        from .pdf_pages import layout_text
        for i,p in enumerate(reader.pages,1):
            text=layout_text(p)
            if not text.strip():
                from .pdf_pages import textless_page_image
                im=textless_page_image(data,i-1)
                if im is None: continue
                from .topic_ocr import printed_text
                from PIL import Image
                text=printed_text(Image.fromarray(im))
                if not text.strip():
                    extraction_warnings.append(f'Página {i} sin texto legible: comprueba que no contenga preguntas.')
                    continue
                extraction_warnings.append(f'Página {i} leída mediante OCR: revisa los enunciados y alternativas.')
            # Before the first question, discard covers / instruction pages with
            # no numbered question and alternatives. Do not discard continuation
            # pages after the first question: they can contain split alternatives.
            ls=[clean(l) for l in text.splitlines() if clean(l)]
            anchors=any(Q.match(l) or OPT.match(l) or RES.fullmatch(l) or KEY.fullmatch(l) for l in ls)
            if not fragments and not anchors: continue
            # Standalone covers, instructions and page-number-only sheets are
            # not continuations of the last alternative. Keep unmarked prose
            # when it could be a genuine split question across pages.
            if not anchors and (all(re.fullmatch(r'(?:p[aá]gina\s*)?\d+(?:\s*/\s*\d+)?',l,re.I) for l in ls) or (ls and re.match(r'^[«“\"]?(?:pruebas? selectivas?|instrucciones(?: generales)?|portada|cuadernillo de examen|fin del examen)\b',ls[0],re.I))): continue
            fragments.append((f'Página {i}',text))
    elif suffix=='.docx':
        doc=extract_topic(name,data)
        # Preserve paragraph separation; references point to paragraph where question begins.
        fragments=[(f.reference,f.text) for f in doc.fragments]
    else:
        raise ValueError('La lectura de enunciados desde imágenes queda pendiente; utiliza PDF con texto o Word.')
    questions,warnings=parse_fragments(fragments)
    # OCR is approximate; flag all questions beginning on an OCR page.
    from dataclasses import replace
    ocr_refs={w.split(" leída",1)[0] for w in extraction_warnings if " leída" in w}
    if ocr_refs:
        flagged=set()
        for i,q in enumerate(questions):
            if q.reference in ocr_refs:
                flagged.add(i)
                if i and questions[i-1].reference!=q.reference: flagged.add(i-1)
        questions=[replace(q,review=True) if i in flagged else q for i,q in enumerate(questions)]
    return questions,extraction_warnings+warnings

def counts(questions): return (sum(not q.number.startswith('R') for q in questions),sum(q.number.startswith('R') for q in questions))

class QuestionnaireLibrary:
    def __init__(self,storage):
        self.storage=storage
        with storage.connection() as db:
            db.execute('CREATE TABLE IF NOT EXISTS question_documents (id TEXT PRIMARY KEY, filename TEXT NOT NULL, data BLOB NOT NULL, questions TEXT NOT NULL, warnings TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS question_library (id TEXT PRIMARY KEY REFERENCES question_documents(id), name TEXT NOT NULL, created TEXT NOT NULL)')
    def archive(self,name,data,questions,warnings):
        if not questions: raise ValueError('No hay enunciados.')
        ids=[q.number for q in questions]
        if len(set(ids))!=len(ids) or any(not re.fullmatch(r'R?[1-9]\d{0,2}',v) for v in ids): raise ValueError('Numeración duplicada o no válida.')
        records=[asdict(q) for q in questions]
        # Preserve the same snapshot hashes for already-valid RC1 documents.
        for record in records:
            if record['raw_options'] is None: del record['raw_options']
        body=json.dumps(records,ensure_ascii=False,sort_keys=True)
        ref=hashlib.sha256(Path(name).suffix.lower().encode()+b'\0'+data+b'\0'+body.encode()).hexdigest()
        with self.storage.connection() as db: db.execute('INSERT OR IGNORE INTO question_documents VALUES (?,?,?,?,?)',(ref,Path(name).name,data,body,json.dumps(warnings,ensure_ascii=False)))
        return ref
    def load(self,ref):
        with self.storage.connection() as db: row=db.execute('SELECT filename,data,questions,warnings FROM question_documents WHERE id=?',(ref,)).fetchone()
        if not row: raise ValueError('Documento no disponible.')
        return row[0],row[1],[Question(**q) for q in json.loads(row[2])],json.loads(row[3])
    def register(self,ref,name):
        name=name.strip()
        if not name: raise ValueError('Introduce un nombre.')
        with self.storage.connection() as db:
            old=db.execute('SELECT name FROM question_library WHERE id=?',(ref,)).fetchone()
            if old: raise ValueError('Ya existe con el nombre '+old[0])
            db.execute('INSERT INTO question_library VALUES (?,?,?)',(ref,name,self.storage.timestamp()))
    def entries(self,query=''):
        with self.storage.connection() as db: rows=db.execute('SELECT l.id,l.name,l.created,d.filename,d.questions FROM question_library l JOIN question_documents d ON d.id=l.id ORDER BY l.name COLLATE NOCASE').fetchall()
        return [(r,n,stamp,f,counts([Question(**q) for q in json.loads(raw)])) for r,n,stamp,f,raw in rows if matches(query,n,f)]
    def rename(self,ref,name):
        name=name.strip()
        if not name: raise ValueError('Introduce un nombre.')
        with self.storage.connection() as db: db.execute('UPDATE question_library SET name=? WHERE id=?',(name,ref))
    def delete(self,ref):
        # Only remove library listing. Existing attempts retain immutable snapshot.
        with self.storage.connection() as db: db.execute('DELETE FROM question_library WHERE id=?',(ref,))
