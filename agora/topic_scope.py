"""Explicit exam scope and text availability. Never infer a question's topic from its number.
An explicit list restricts candidates, but does not itself assign any question.
"""
from dataclasses import dataclass
from pathlib import Path
from io import BytesIO
import re
from .progress import normalize

_LIST=r'\d{1,4}(?:\s*(?:[,;/&]|\by\b|\be\b|[-–—]|\ba\b)\s*\d{1,4})*'
_SEP=re.compile(r'\s*([,;/&]|\by\b|\be\b|[-–—]|\ba\b)\s*')


def declared_numbers(text, *, bare=False):
    s=normalize(text).strip()
    m=re.search(r'\btemas?\s*(?:n[ºo°.]\s*)?[:#]?\s*('+_LIST+r')',s)
    if m: raw=m[1]
    elif bare and re.fullmatch(r'\d{1,4}(?:\s*[/,;]\s*\d{1,4}){2,}',s):
        # Do not interpret a plausible date such as 2/12/26 as a syllabus.
        bits=[int(x) for x in re.findall(r'\d+',s)]
        if '/' in s and len(bits)==3 and 1<=bits[0]<=31 and 1<=bits[1]<=12: return frozenset()
        raw=s
    else: return frozenset()
    parts=_SEP.split(raw); values={int(parts[0])}; prev=int(parts[0])
    for op,n in zip(parts[1::2],parts[2::2]):
        n=int(n)
        if op in ('-','–','—','a'):
            if n<prev or n-prev>200: return frozenset()
            values.update(range(prev,n+1))
        else: values.add(n)
        prev=n
    return frozenset(values) if all(0<n<=9999 for n in values) else frozenset()


def document_scope(filename,data):
    """Only a heading before the first question, or an explicit filename label."""
    from .questionnaires import Q
    scope=declared_numbers(Path(filename).stem.replace('_',' '))
    try:
        if Path(filename).suffix.lower()=='.pdf':
            if not data.startswith(b'%PDF'): return scope
            from pypdf import PdfReader
            reader=PdfReader(BytesIO(data))
            if reader.is_encrypted and not reader.decrypt(''): return scope
            lines=(reader.pages[0].extract_text(extraction_mode='layout') or '').splitlines()
        elif Path(filename).suffix.lower()=='.docx':
            from .answer_import import read_docx
            lines='\n'.join(read_docx(data)).splitlines()
        else: return scope
        for line in lines[:30]:
            if Q.match(line): break
            found=declared_numbers(line)
            if found: return found
    except Exception:
        pass
    return scope


def topic_number(number,name,filename,heading=""):
    if re.fullmatch(r'\s*\d{1,4}\s*',str(number)): return int(number)
    for s in (str(number),name,Path(filename).stem.replace('_',' '),heading.splitlines()[0] if heading else ""):
        m=re.match(r'^\s*(?:tema\s*|t\s*)(\d{1,4})(?!\d)',normalize(s)) or re.match(r'^\s*(\d{1,4})\s*[.·:–—-]\s*\D',normalize(s))
        if m: return int(m[1])
    return None


@dataclass(frozen=True)
class Scope:
    numbers: frozenset
    ids: frozenset|None
    missing: tuple=()
    unreadable: tuple=()
    duplicate: tuple=()
    conflict: bool=False
    @property
    def blocked(self): return self.conflict or bool(self.missing or self.unreadable or self.duplicate)
    @property
    def label(self): return ', '.join(map(str,sorted(self.numbers))) if self.numbers else 'Temario completo'


def resolve_scope(storage,exam_name,filename='',data=b''):
    a=declared_numbers(exam_name,bare=True); b=document_scope(filename,data) if filename else frozenset()
    if a and b and a!=b: return Scope(a|b,frozenset(),conflict=True)
    nums=a or b
    if not nums: return Scope(frozenset(),None)
    with storage.connection() as db:
        rows=db.execute('''SELECT t.id,t.number,t.name,t.filename,t.status,
            COALESCE(SUM(LENGTH(f.text)),0),COALESCE((SELECT SUBSTR(h.text,1,300) FROM study_fragments h WHERE h.topic_id=t.id ORDER BY h.ordinal LIMIT 1),'') FROM study_topics t LEFT JOIN study_fragments f ON f.topic_id=t.id GROUP BY t.id''').fetchall()
    groups={n:[] for n in nums}
    for tid,number,name,filename,status,size,heading in rows:
        n=topic_number(number,name,filename,heading)
        if n in groups: groups[n].append((tid,size))
    missing=tuple(sorted(n for n,v in groups.items() if not v)); dup=tuple(sorted(n for n,v in groups.items() if len(v)>1))
    unreadable=tuple(sorted(n for n,v in groups.items() if v and not any(size>0 for _,size in v)))
    ids=frozenset(tid for v in groups.values() for tid,size in v if size>0)
    return Scope(nums,ids,missing,unreadable,dup)
