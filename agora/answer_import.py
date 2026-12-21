"""Strict solution-key extraction, including locally OCR-read images."""
from dataclasses import dataclass
from pathlib import Path
from io import BytesIO
import re, unicodedata, zipfile
from xml.etree import ElementTree as ET

MAX_BYTES=100*1024*1024
IMAGE_EXTENSIONS=('.jpg','.jpeg','.png','.webp')
KEY_EXTENSIONS=('.pdf','.docx',*IMAGE_EXTENSIONS)
# PDF text layers may contain invisible formatting marks or alternate dashes.
_INVISIBLE = str.maketrans('', '', '\u00ad\u200b\u200c\u200d\u200e\u200f\u2060\ufeff')
def normalize_key_text(text):
    return unicodedata.normalize('NFKC',text).translate(_INVISIBLE).replace('\xa0',' ')

PAIR=re.compile(r'(?<![\w])(?:(R(?:ESERVA)?)[ \t]*-?[ \t]*)?(\d{1,3})[ \t]*[.):|\-–—]{0,2}[ \t]*\(?(ANULAD[AO]|[A-EX])[.)]?(?=$|[\s,;|])',re.I)
TITLE=re.compile(r'^\s*(?:(?:simulacro|s)\s*\d+\s*[,.:–-]?\s*)?(?:respuestas\s+correctas|soluciones(?:\s+correctas)?|solucionario|plantilla\s+de\s+(?:respuestas|soluciones)(?:\s+correctas)?)\b',re.I)
KEY_HEADING=re.compile(r"^\s*(?:(?:simulacro|examen|test|s)\s*\d+\s*[,.:–—-]?\s*)?(?:respuestas(?:\s+correctas)?|soluciones(?:\s+correctas)?|solucionario)(?:\s*[,.:–—-]?\s*(?:(?:del?|al)\s+)?(?:simulacro|examen|test|s)\s*\d+)?\s*[:.]?\s*$",re.I)
SIMPLE_TITLE=re.compile(r'^\s*(?:respuestas|(?:simulacro|s)\s*\d+|(?:pregunta|n[úu]mero|n[.º°o]+)\s+(?:respuesta|soluci[oó]n))\s*[:.]?\s*$',re.I)
RES=re.compile(r'\b(?:preguntas?\s+(?:de\s+)?reserva|reservas?|respuestas\s+de\s+reserva)(?=\s*:|\s*$)\s*:?',re.I)

@dataclass(frozen=True)
class ImportedKey:
    ordinary: tuple
    reserves: tuple
    crossed: tuple = ()  # printed numbers with both fields crossed out; require confirmation
    method: str = "listado"  # explicit typographic marking is disclosed in review
    @property
    def key(self): return list(self.ordinary+self.reserves)
    @property
    def options(self): return max(2,max((ord(v)-64 for v in self.key if v!='X'),default=2))

def parse_pages(pages):
    pages=[normalize_key_text(p) for p in pages]
    lines=[line for page in pages for line in page.splitlines()]
    headings=[i for i,line in enumerate(lines) if TITLE.match(line) or (
        KEY_HEADING.fullmatch(line) and any(PAIR.search(l) and not PAIR.sub('',l).strip(' \t,;|') for l in lines[i+1:i+12])
    )]
    # A questionnaire may precede its explicit answer section. Never discard
    # already complete answer rows when the header is repeated on later pages.
    if headings:
        before=lines[:headings[-1]]
        earlier_rows=any(PAIR.search(l) and not PAIR.sub('',l).strip(' \t,;|') for l in before)
        if earlier_rows:
            raise ValueError('Hay varias cabeceras de soluciones; comprueba el documento completo.')
        lines=lines[headings[-1]+1:]
    ordinary={}; reserves={}; reserve_x=None; global_reserve=False
    for idx,raw in enumerate(lines):
        if not raw.strip(): continue
        if TITLE.match(raw) or SIMPLE_TITLE.fullmatch(raw) or KEY_HEADING.fullmatch(raw): continue
        heading=RES.search(raw)
        if heading:
            before=raw[:heading.start()]; after=raw[heading.end():]
            # A heading in a later column applies only to that column.
            if before.strip(): reserve_x=max(0,heading.start()-5)
            elif heading.start()>20 and any(
                any(m.start()<heading.start()-5 for m in PAIR.finditer(line)) and
                any(m.start()>=heading.start()-5 for m in PAIR.finditer(line))
                for line in lines[idx+1:idx+12]
            ): reserve_x=max(0,heading.start()-5)
            else: global_reserve=True; reserve_x=None
            raw=before+' '*(heading.end()-heading.start())+after
        matches=list(PAIR.finditer(raw))
        residue=PAIR.sub('',raw).strip(' \t,;|')
        if residue:
            # Reject arbitrary prose rather than interpreting fragments of questions.
            raise ValueError('Texto no reconocido en el solucionario: '+residue[:100]+'. Usa un listado de número y letra o un apartado «Respuestas correctas».')
        for m in matches:
            n=int(m[2]); v=m[3].upper(); v='X' if v.startswith('ANULAD') else v
            target=reserves if m[1] or global_reserve or (reserve_x is not None and m.start()>=reserve_x) else ordinary
            if n<1 or n>(100 if target is reserves else 500): raise ValueError('Numeración fuera de rango: '+str(n))
            if n in target: raise ValueError(f'Numeración duplicada: {"R" if target is reserves else ""}{n}. Revisa el documento.')
            target[n]=v
    if not ordinary: raise ValueError('No se han encontrado soluciones de preguntas ordinarias. Comprueba que el listado de números y letras sea legible.')
    for d,prefix in [(ordinary,''),(reserves,'R')]:
        missing=[prefix+str(n) for n in range(1,max(d,default=0)+1) if n not in d]
        if missing: raise ValueError('Faltan soluciones: '+', '.join(missing[:25])+'. No se ha importado ninguna respuesta.')
    return ImportedKey(tuple(ordinary[n] for n in sorted(ordinary)),tuple(reserves[n] for n in sorted(reserves)))

# Accept official tables with institutional headings without treating arbitrary prose
# as answers. A row is accepted only when all its content is number/letter pairs.
OFFICIAL_TITLE=re.compile(r'\b(?:plantilla\s+(?:de\s+)?(?:respuestas?|soluciones)|respuestas\s+(?:del?\s+)?ejercicio|respuestas\s+correctas|solucionario|preguntas?\s+respuestas?)\b',re.I)
ROW_START=re.compile(r'^\s*(?:R(?:ESERVA)?\s*)?\d{1,3}(?:\s|[.):\-]|[A-EX])',re.I)
# Numeric rows outside a recognized table are not silently dropped if they look
# like damaged answers. Permit known numeric exam headings/dates, not arbitrary
# malformed entries at the end of the last table.
NUMBERED_CONTENT=re.compile(r'^\s*(?:R(?:ESERVA)?\s*)?\d{1,3}\s*[.):\-]?\s*[^\d\s].*$',re.I)
NUMERIC_HEADER=re.compile(r'^\s*(?:\d{1,3}\s*(?:[.ºª]\s*)?(?:ejercicio|prueba|plazas?)\b|\d{1,2}\s+de\s+[a-záéíóúñ]+\s+de\s+\d{4}\b)',re.I)

def parse_document_pages(pages):
    """Strict legacy parser plus a conservative layout-table fallback."""
    normalized=[normalize_key_text(p) for p in pages]
    models=set()
    for page in normalized:
        for line in page.splitlines():
            if OFFICIAL_TITLE.search(line) or re.match(r'^\s*modelo\b',line,re.I) or re.fullmatch(r'\s*(?:respuestas|soluciones|clave|plantilla|examen|simulacro)\b.{0,80}\bmodelo\s+[A-E]\s*[:.]?\s*',line,re.I):
                models.update(m.upper() for m in re.findall(r'\bmodelo\s+([A-E])\b',line,re.I))
    if len(models)>1: raise ValueError('Hay varios modelos de examen en el documento. Importa cada solucionario por separado.')
    try:
        return parse_pages(normalized)
    except ValueError as original:
        known_heading=any(OFFICIAL_TITLE.search(p) or any(SIMPLE_TITLE.fullmatch(l) or KEY_HEADING.fullmatch(l) for l in p.splitlines()) for p in normalized)
        # Some text layers place each table cell on its own line. Join only an
        # isolated number and an adjacent isolated letter, within the same page.
        # Never infer a missing number/letter or pair across page boundaries.
        def join_cells(page):
            lines=page.splitlines(); out=[]; i=0
            while i<len(lines):
                line=lines[i]
                if re.fullmatch(r'\s*(?:R\s*-?\s*)?\d{1,3}\s*[.):\-–—]{0,2}\s*',line,re.I):
                    j=i+1
                    while j<len(lines) and not lines[j].strip(): j+=1
                    if j<len(lines) and re.fullmatch(r'\s*(?:[A-EX]|ANULAD[AO])\s*',lines[j],re.I):
                        out.append(line.rstrip()+' '+lines[j].strip()); i=j+1; continue
                out.append(line); i+=1
            return '\n'.join(out)
        normalized=[join_cells(p) for p in normalized]
        if not known_heading:
            # The title is optional if the actual table dominates the document.
            # Still require every row to be well-formed and every number to be
            # present exactly once. Never treat a short list embedded in prose
            # as a solution just because it has a few number/letter pairs.
            content=[l for p in normalized for l in p.splitlines() if l.strip()]
            pure=[l for l in content if PAIR.search(l) and not PAIR.sub('',l).strip(' \t,;|')]
            if sum(len(list(PAIR.finditer(l))) for l in pure)<5 or len(pure)<.60*len(content): raise original
        rows=[]
        for page_number,page in enumerate(normalized,1):
            lines=page.splitlines()
            pure=[i for i,l in enumerate(lines) if PAIR.search(l) and not PAIR.sub('',l).strip(' \t,;|')]
            if not pure:
                # Cover / instructions without a table are not solution rows.
                if any((ROW_START.match(l) and (PAIR.search(l) or (NUMBERED_CONTENT.match(l) and not NUMERIC_HEADER.match(l)))) or (re.fullmatch(r'\s*\d{1,3}\s*',l) and int(l.strip())!=page_number) or re.fullmatch(r'\s*[A-EX]\s*',l,re.I) for l in lines): raise original
                continue
            first,last=pure[0],pure[-1]
            for i,line in enumerate(lines):
                if not line.strip(): continue
                if i in pure or RES.search(line): rows.append(line); continue
                if first<=i<=last:
                    # No silent loss of malformed answers inside the table.
                    if (OFFICIAL_TITLE.search(line) or SIMPLE_TITLE.fullmatch(line) or KEY_HEADING.fullmatch(line)) and not ROW_START.match(line): continue
                    raise original
                # A detached bare number at the end could be a truncated
                # answer, not a footer. Only tolerate the actual page number.
                if (re.fullmatch(r'\s*\d{1,3}\s*',line) and (i<last or int(line.strip())!=page_number)) or re.fullmatch(r'\s*[A-EX]\s*',line,re.I):
                    raise original
                if ROW_START.match(line) and (PAIR.search(line) or (NUMBERED_CONTENT.match(line) and not (i<first and NUMERIC_HEADER.match(line)))):
                    raise original
        if not rows: raise original
        return parse_pages(['\n'.join(rows)])


def crossed_pdf_numbers(data, key):
    """Find vector strike-through on BOTH number and its adjacent letter.
    Only a review hint: graphical marks do not prove official annulment.
    """
    import pypdfium2 as pdfium
    found=set()
    doc=pdfium.PdfDocument(data)
    try:
        for page in doc:
            try:
                tp=page.get_textpage()
                try:
                    paths=[]; fields=[]
                    for obj in page.get_objects(textpage=tp):
                        if obj.type==2:
                            l,b,r,t=obj.get_bounds()
                            if 2<=r-l<=65 and 0<=t-b<=3: paths.append((l,b,r,t))
                        elif obj.type==1:
                            text=obj.extract().strip(); bounds=obj.get_bounds()
                            if re.fullmatch(r'\d{1,3}|[A-Ea-e]',text): fields.append((text,bounds))
                    def crossed(box):
                        l,b,r,t=box; h=t-b; w=r-l
                        return h>3 and w>1 and any(b+.15*h <= (y+z)/2 <= b+.85*h and min(r,x2)-max(l,x1)>=.75*w and x2-x1<=w*2.5 for x1,y,x2,z in paths)
                    for text,box in fields:
                        if not text.isdigit() or not crossed(box): continue
                        n=int(text)
                        if not 1<=n<=len(key.ordinary): continue
                        l,b,r,t=box; h=t-b
                        right=sorted(((a,bb) for a,bb in fields if bb[0]>=r-1 and abs(bb[1]-b)<=max(3,h*.4)),key=lambda item:item[1][0])
                        if right and right[0][0].upper()==key.ordinary[n-1] and right[0][1][0]-r<100 and crossed(right[0][1]): found.add(n)
                finally: tp.close()
            finally: page.close()
    finally: doc.close()
    return tuple(sorted(found))


def resolve_crossed(key, annul):
    ordinary=tuple('X' if annul and n in key.crossed else v for n,v in enumerate(key.ordinary,1))
    return ImportedKey(ordinary,key.reserves,method=key.method)


def read_docx(data):
    ns='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    with zipfile.ZipFile(BytesIO(data)) as z:
        info=z.getinfo('word/document.xml')
        if info.file_size>MAX_BYTES: raise ValueError('Documento Word demasiado grande.')
        root=ET.fromstring(z.read(info))
    def paragraph(p):
        return ''.join(e.text or '' if e.tag==ns+'t' else '\t' if e.tag==ns+'tab' else '\n' if e.tag==ns+'br' else '' for e in p.iter())
    lines=[]
    body=root.find(ns+'body')
    for el in body:
        if el.tag==ns+'p': lines.append(paragraph(el))
        elif el.tag==ns+'tbl':
            for row in el.findall(ns+'tr'):
                lines.append('    '.join(' '.join(paragraph(p) for p in c.iter(ns+'p')) for c in row.findall(ns+'tc')))
    return ['\n'.join(lines)]

def _ocr_image(gray, psm=6, whitelist=None):
    import os, subprocess, cv2 as cv
    from .number_ocr import engine
    exe,extra=engine()
    if not exe: raise ValueError('Motor OCR local no disponible.')
    ok,png=cv.imencode('.png',gray)
    if not ok: raise ValueError('No se pudo preparar la imagen.')
    cmd=[exe,'stdin','stdout',*extra,'-l','eng','--psm',str(psm),'-c','preserve_interword_spaces=1']
    if whitelist: cmd+=['-c','tessedit_char_whitelist='+whitelist]
    r=subprocess.run(cmd,input=png.tobytes(),capture_output=True,timeout=45,env=dict(os.environ,OMP_THREAD_LIMIT='1'),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if r.returncode: raise ValueError('No se pudo leer el texto de la imagen.')
    return r.stdout.decode('utf-8',errors='replace')


def _column_ocr(gray, initial):
    """Fallback for printed multi-column keys. Check geometry and actual digits;
    never fill missing answers from a presumed sequence or the exam configuration."""
    import cv2 as cv, numpy as np
    _,ink=cv.threshold(gray,0,255,cv.THRESH_BINARY_INV+cv.THRESH_OTSU)
    _,_,stats,_=cv.connectedComponentsWithStats(ink)
    heights=[int(h) for x,y,w,h,area in stats[1:] if 5<h<60 and 3<w<50 and area>12]
    if len(heights)<20: raise ValueError('No se distinguen las columnas del solucionario.')
    h=max(8,int(np.median(heights))); xs=np.flatnonzero((ink>0).sum(0)>3*h)
    bands=[b for b in np.split(xs,np.where(np.diff(xs)>5*h)[0]+1) if len(b)>h]
    if not 2<=len(bands)<=8: raise ValueError('No se distinguen las columnas del solucionario.')
    # A recognized global title is allowed above the answer columns, not arbitrary prose.
    title=next((v for v in initial.splitlines() if v.strip()),'')
    has_title=bool(TITLE.match(title))
    def runs(mask):
        ys=np.flatnonzero((mask>0).sum(1)>2)
        return [(int(r[0]),int(r[-1])+1) for r in np.split(ys,np.where(np.diff(ys)>max(2,h//4))[0]+1) if len(r) and r[-1]-r[0]>=h*.48]
    def prep(a):
        a=cv.resize(a,None,fx=2,fy=2,interpolation=cv.INTER_CUBIC)
        _,a=cv.threshold(a,0,255,cv.THRESH_BINARY+cv.THRESH_OTSU)
        return cv.copyMakeBorder(a,15,15,15,15,cv.BORDER_CONSTANT,value=255)
    bounds=[(max(0,int(b[0])-3*h),min(gray.shape[1],int(b[-1])+4*h)) for b in bands]
    layouts=[runs(ink[:,l:r]) for l,r in bounds]
    # All initial text above a shared first data row must be a single title line.
    starts=[]
    for rr in layouts:
        if len(rr)<4: raise ValueError('Columna incompleta.')
        if has_title and rr[1][0]-rr[0][1]>3*h: starts.append(rr[1][0])
    cutoff=min(starts)-h if starts else 0
    if cutoff and any(sum(y<cutoff for y,_ in rr)>1 for rr in layouts): raise ValueError('Texto adicional antes de las columnas.')
    ordinary=[]; reserve=[]; reserve_seen=False
    for (l,r),rr in zip(bounds,layouts):
        rr=[(y,z) for y,z in rr if y>=cutoff]
        if not rr: raise ValueError('Columna vacía.')
        segments=[]; current=[]; is_reserve=False
        for y,z in rr:
            row=ink[y:z,l:r]
            # A wide text line may be an explicit reserve heading. Verify its text.
            if np.count_nonzero(row.any(axis=0))>5*h:
                heading=_ocr_image(prep(gray[max(0,y-2):z+2,max(0,l-2*h):min(gray.shape[1],r+5*h)]),7).strip()
                if not RES.fullmatch(heading): raise ValueError('Texto no reconocido entre las respuestas: '+heading[:80])
                if current: segments.append((is_reserve,current)); current=[]
                is_reserve=True; reserve_seen=True; continue
            current.append((y,z))
        if current: segments.append((is_reserve,current))
        for is_reserve,rows in segments:
            y0,y1=rows[0][0],rows[-1][1]
            text=_ocr_image(prep(gray[max(0,y0-h//2):y1+h//2,l:r]),6,'0123456789.ABCDEXabcdeRr ')
            lines=[v.strip() for v in text.splitlines() if v.strip()]
            # Do not pair shifted OCR text with physical rows.
            if len(lines)!=len(rows): lines=['']*len(rows)
            previous=None
            for line,(y,z) in zip(lines,rows):
                m=PAIR.fullmatch(line)
                if m and (previous is None or int(m[2])==previous+1):
                    prefix,number,value=m[1],int(m[2]),m[3].upper()
                else:
                    # Recover fields from actual pixels, not the damaged OCR text.
                    row=ink[max(0,y-2):z+2,l:r]
                    xx=np.flatnonzero(row.any(axis=0))
                    pieces=[p for p in np.split(xx,np.where(np.diff(xx)>max(2,h//3))[0]+1) if len(p)]
                    if len(pieces)<2: raise ValueError('Número o letra no visibles: '+line)
                    a,b=int(pieces[-1][0]),int(pieces[-1][-1])+1
                    left,right=int(xx[0]),int(pieces[-2][-1])+1
                    def visible(a,b,min_height,min_width):
                        yy=np.flatnonzero(row[:,a:b].any(axis=1))
                        return bool(len(yy) and yy[-1]-yy[0]+1>=min_height*h and b-a>=min_width*h)
                    if not visible(a,b,.35,.22) or not visible(left,right,.55,.20):
                        raise ValueError('Número o letra no visibles: '+line)
                    def crop(a,b):
                        return gray[max(0,y-3):z+3,max(0,l+a-2):l+b+2]
                    def variants(glyph, alphabet, pattern, modes):
                        for scale in (2,4,5):
                            g=cv.resize(glyph,None,fx=scale,fy=scale,interpolation=cv.INTER_CUBIC)
                            _,binary=cv.threshold(g,0,255,cv.THRESH_BINARY+cv.THRESH_OTSU)
                            for im in (g,binary):
                                im=cv.copyMakeBorder(im,15,15,15,15,cv.BORDER_CONSTANT,value=255)
                                for mode in modes:
                                    v=_ocr_image(im,mode,alphabet).strip().upper().replace(' ','')
                                    if pattern.fullmatch(v): yield v
                    n=re.fullmatch(r'(R?)[ ]*(\d{1,3})[.]\s*(.*)',line,re.I)
                    tail=re.fullmatch(r'\s*\.?\s*([A-EX])\s*',line,re.I)
                    prefix=m[1] if m else n[1] if n else None
                    number=int(m[2]) if m else int(n[2]) if n else None
                    value=m[3].upper() if m else tail[1].upper() if tail else None
                    expected=None if previous is None else previous+1
                    if number is None or (expected is not None and number!=expected):
                        candidates=variants(crop(left,right),'0123456789.Rr-',re.compile(r'R?-?\d{1,3}\.?'),(7,8,13,10))
                        for digit_text in candidates:
                            read=int(digit_text.lstrip('R-').rstrip('.'))
                            if read>0 and (expected is None or read==expected):
                                number=read; prefix=prefix or digit_text.startswith('R'); break
                        else: raise ValueError('Numeración dudosa: '+line)
                    if value is None:
                        value=next(variants(crop(a,b),'ABCDEXabcde',re.compile(r'[A-EX]'),(10,7,13,8)),None)
                        if value is None: raise ValueError('Letra dudosa: '+line)
                previous=number
                target=reserve if is_reserve or prefix else ordinary
                target.append(('R' if target is reserve else '')+str(number)+value)
    if reserve_seen and not reserve: raise ValueError('No se han leído las reservas.')
    result='\n'.join(ordinary+reserve)
    parse_pages([result])  # verify duplicates and gaps before proposing any solution
    return result


def ocr_text(image):
    import cv2 as cv
    gray=cv.cvtColor(image,cv.COLOR_RGB2GRAY)
    if max(gray.shape)<1600: gray=cv.resize(gray,None,fx=2,fy=2,interpolation=cv.INTER_CUBIC)
    text=_ocr_image(gray)
    text=re.sub(r'(?<![\w])R[ \t]*[Il](?=[ \t]*[A-EX](?:$|[\s,;|]))','R1',text)
    try: parse_pages([text]); return text
    except ValueError:
        # A page containing only explicitly labeled reserves can be parsed with other pages.
        if re.search(r'(?im)^\s*(?:R\s*[- ]?\d|preguntas de reserva)',text) and not TITLE.search(text):
            return text
        try: return _column_ocr(gray,text)
        except ValueError: return text


def extract_key(data, filename):
    try:
        return _extract_key(data, filename)
    except (ValueError,RuntimeError,TypeError,KeyError,IndexError,AttributeError,OSError) as exc:
        from . import VERSION
        raise ValueError(f'{exc}\n\nLector de soluciones · Ágora v{VERSION}\nArchivo: {Path(filename).name}') from exc


def _extract_key(data, filename):
    if not data or len(data)>MAX_BYTES: raise ValueError('El documento está vacío o supera 100 MB.')
    ext=Path(filename).suffix.lower()
    if ext=='.pdf':
        from pypdf import PdfReader
        reader=PdfReader(BytesIO(data))
        if reader.is_encrypted: raise ValueError('El PDF está protegido. Guarda una copia sin contraseña.')
        if len(reader.pages)>300: raise ValueError('El PDF supera 300 páginas. Importa solo el solucionario.')
        from .pdf_pages import layout_text
        pages=[layout_text(p) for p in reader.pages]
        if any(not p.strip() for p in pages):
            from .pdf_pages import textless_page_image
            scanned=0
            for i,text in enumerate(pages):
                if text.strip(): continue
                im=textless_page_image(data,i)
                if im is None: continue
                scanned+=1
                if scanned>20: raise ValueError('Importa un máximo de 20 páginas escaneadas por solucionario.')
                pages[i]=ocr_text(im)
                if not pages[i].strip(): raise ValueError(f'No se pudo leer la página {i+1} del solucionario. Revisa el original.')
    elif ext=='.docx':
        pages=read_docx(data)
        if not any(p.strip() for p in pages):
            from .omr import decode
            pages=[ocr_text(im) for name,blob in docx_images(data) for im in decode(name,blob)]
    elif ext in IMAGE_EXTENSIONS:
        from .omr import decode
        pages=[ocr_text(im) for im in decode(filename,data)]
    else: raise ValueError('Usa PDF, Word .docx o una imagen JPG/PNG/WebP.')
    if ext=='.pdf': return parse_pdf_key(pages,data,filename)
    return parse_document_pages(pages)


def parse_pdf_key(pages,data,filename):
    """Shared list/marked-option dispatch for interactive imports and recovery."""
    try:
        key=parse_document_pages(pages)
    except ValueError as original:
        # Never reinterpret a conflicting model or damaged explicit table as a
        # marked questionnaire. Only try the typography path on a questionnaire.
        if str(original).startswith('Hay varios modelos') or any(
            PAIR.search(l) and not PAIR.sub('',l).strip(' \t,;|')
            for page in pages for l in normalize_key_text(page).splitlines()
        ): raise
        from .marked_key import extract_marked_pdf
        try: return extract_marked_pdf(data,filename)
        except ValueError as marked:
            if str(marked).startswith('No se han encontrado enunciados'): raise original
            raise ValueError(f'{original}\n\nLectura de alternativas marcadas: {marked}') from marked
    try: crossed=crossed_pdf_numbers(data,key)
    except (ValueError,RuntimeError,OSError): crossed=()
    if crossed: key=ImportedKey(key.ordinary,key.reserves,crossed)
    return key


def docx_images(data):
    import posixpath
    from zipfile import ZipFile
    rns='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
    ans=[]
    with ZipFile(BytesIO(data)) as z:
        for name in ('word/document.xml','word/_rels/document.xml.rels'):
            if name not in z.namelist() or z.getinfo(name).file_size>MAX_BYTES: return []
        root=ET.fromstring(z.read('word/document.xml')); rels=ET.fromstring(z.read('word/_rels/document.xml.rels'))
        targets={e.get('Id'):e.get('Target','') for e in rels if e.get('Type','').endswith('/image') and e.get('TargetMode')!='External'}
        total=0
        for e in root.iter():
            target=targets.get(e.get(rns+'embed'))
            if not target: continue
            name=posixpath.normpath(posixpath.join('word',target))
            if not name.startswith('word/media/') or name not in z.namelist() or Path(name).suffix.lower() not in IMAGE_EXTENSIONS: continue
            total+=z.getinfo(name).file_size
            if total>MAX_BYTES or len(ans)>=20: raise ValueError('Word: máximo 20 imágenes y 100 MB.')
            ans.append((name,z.read(name)))
    return ans


RESPONSE_PAIR=re.compile(r'(?<![\w])(?:(R(?:ESERVA)?)[ \t]*-?[ \t]*)?(\d{1,3})[ \t]*[.):]?[ \t]*(EN[ \t]+BLANCO|BLANCO|ANULAD[AO]|[A-EX]|[-—])(?=$|[\s,;|])',re.I)

def parse_response_list(pages, config):
    result={}; reserve_section=False
    for page in pages:
        for raw in unicodedata.normalize('NFKC',page).splitlines():
            line=raw.strip()
            if not line or re.fullmatch(r'(?:mis )?respuestas(?: del (?:examen|simulacro))?:?',line,re.I): continue
            if re.fullmatch(r'(?:preguntas (?:de )?reserva|reservas|respuestas de reserva):?',line,re.I): reserve_section=True; continue
            if RESPONSE_PAIR.sub('',line).strip(' \t,;|'): raise ValueError('El documento de respuestas debe contener números y letras, o indicar En blanco/Anulada.')
            for m in RESPONSE_PAIR.finditer(line):
                n=int(m[2]); reserve=bool(m[1]) or reserve_section
                if not reserve and config.questions<n<=config.size: n-=config.questions; reserve=True
                if not 1<=n<=(config.reserves if reserve else config.questions): raise ValueError('Pregunta fuera del examen: '+m[0])
                i=config.questions+n-1 if reserve else n-1; v=m[3].upper()
                v='-' if 'BLANCO' in v or v in ('-','—') else 'X' if v.startswith('ANULAD') else v
                if v not in (*config.letters,'-','X') or i in result: raise ValueError('Respuesta repetida o no válida: '+m[0])
                result[i]=v
    if not result: raise ValueError('No se han encontrado respuestas numeradas.')
    return result
