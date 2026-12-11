"""Read explicit typographical markings from text PDFs, never infer an answer.
The question parser identifies the printed alternatives; PDFium supplies font
weight for their actual glyphs. Explanations are not candidates for solutions.
"""
import ctypes
import re
from dataclasses import dataclass
from .answer_import import ImportedKey, normalize_key_text

@dataclass(frozen=True)
class StyledLine:
    text: str
    bold: tuple
    page: int


def compact(s):
    return ''.join(normalize_key_text(s).casefold().split())


def styled_lines(data):
    import pypdfium2 as pdfium
    import pypdfium2.raw as raw
    doc=pdfium.PdfDocument(data)
    try:
        for page_no,page in enumerate(doc,1):
            try:
                tp=page.get_textpage()
                try:
                    chars=[]; flags=[]; buf=ctypes.create_string_buffer(256); font_flags=ctypes.c_int()
                    for i in range(tp.count_chars()):
                        u=raw.FPDFText_GetUnicode(tp.raw,i)
                        if not u or u>0x10ffff: continue
                        ch=chr(u)
                        if ch in '\r\n':
                            if chars: yield StyledLine(''.join(chars),tuple(flags),page_no)
                            chars=[]; flags=[]; continue
                        bold=False
                        if not ch.isspace():
                            weight=raw.FPDFText_GetFontWeight(tp.raw,i)
                            if weight>=600: bold=True
                            elif weight<600:
                                length=raw.FPDFText_GetFontInfo(tp.raw,i,buf,len(buf),ctypes.byref(font_flags))
                                if 0<length<=len(buf):
                                    font=buf.value.decode('utf-8','replace').lower()
                                    bold=any(x in font for x in ('bold','black','heavy','demi','semibold'))
                        # Keep a mapping through normalization (ligatures, invisible marks).
                        normalized=normalize_key_text(ch)
                        chars.extend(normalized); flags.extend([bold]*len(normalized))
                    if chars: yield StyledLine(''.join(chars),tuple(flags),page_no)
                finally: tp.close()
            finally: page.close()
    finally: doc.close()


def extract_marked_pdf(data,filename):
    from .questionnaires import extract_questions,Q,OPT,RES
    questions,warnings=extract_questions(filename,data)
    if warnings or any(q.review for q in questions):
        raise ValueError('Hay enunciados que requieren revisión; no se puede recuperar un solucionario completo con seguridad.')
    ordinary=[q for q in questions if not q.number.startswith('R')]; reserves=[q for q in questions if q.number.startswith('R')]
    if not ordinary or [q.number for q in ordinary]!=[str(i+1) for i in range(len(ordinary))] or [q.number for q in reserves]!=['R'+str(i+1) for i in range(len(reserves))] or len(ordinary)>500 or len(reserves)>100:
        raise ValueError('Numeración incompleta o fuera de rango.')
    lines=list(styled_lines(data)); anchors=[]; start=0
    for q in questions:
        expected=int(q.number.lstrip('R')); page=int(q.reference.split()[-1]); stem=compact(q.stem)
        candidates=[]
        for i in range(start,len(lines)):
            line=lines[i]
            if line.page>page: break
            if line.page!=page: continue
            m=Q.match(line.text)
            if m and int(m[2])==expected and compact(m[3]) and stem.startswith(compact(m[3])):
                candidates.append(i)
        if len(candidates)!=1:
            raise ValueError(f'No se distingue el inicio de la pregunta {q.number}.')
        anchors.append(candidates[0]); start=candidates[0]+1
    answers=[]; uncertain=[]
    for qi,q in enumerate(questions):
        end=anchors[qi+1] if qi+1<len(anchors) else len(lines)
        scores=[]; cursor=anchors[qi]+1
        for letter,option in q.options.items():
            wanted=compact(option); hits=[]
            for i in range(cursor,end):
                line=lines[i]; m=OPT.match(line.text)
                if not m or m[1].upper()!=letter: continue
                if not wanted.startswith(compact(m[2])): continue
                # Match the ENTIRE printed alternative, not a bold phrase from a note.
                text=''; marks=[]; j=i
                while j<end:
                    ln=lines[j]
                    offset=m.start(2) if j==i else 0
                    if j!=i and (OPT.match(ln.text) or Q.match(ln.text) or RES.fullmatch(ln.text)): break
                    for ch,b in zip(ln.text[offset:],ln.bold[offset:]):
                        if not ch.isspace():
                            folded=ch.casefold(); text+=folded; marks.extend([b]*len(folded))
                    if text==wanted:
                        if marks: hits.append((i,j,sum(marks)/len(marks)))
                        break
                    if not wanted.startswith(text): break
                    j+=1
            if len(hits)!=1:
                scores=[]; break
            _,last,ratio=hits[0]; cursor=last+1; scores.append((ratio,letter))
        scores.sort(reverse=True)
        if len(scores)!=len(q.options) or len(scores)<2 or scores[0][0]<.90 or scores[0][0]-scores[1][0]<.15:
            uncertain.append(q.number); continue
        answers.append(scores[0][1])
    if uncertain: raise ValueError('No hay una única alternativa inequívocamente marcada en negrita en: '+', '.join(uncertain[:40])+'. No se ha importado ninguna solución.')
    return ImportedKey(tuple(answers[:len(ordinary)]),tuple(answers[len(ordinary):]),method="negrita")
