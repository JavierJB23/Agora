"""Explicit recovery of archived questionnaires; no topic inference."""
import json
from pathlib import Path
from io import BytesIO
from .progress import completed_attempts
from .questionnaires import QuestionnaireLibrary

def exclusion_identity(payload,number):
    from .topic_progress import source_identity
    return json.dumps([source_identity(payload),number],ensure_ascii=False)


def recover_combined_questionnaires(storage):
    """Explicit recovery, only from the attempt's archived original with an identical key.
    No filename matching, no replacement of existing questionnaires or official letters.
    No OCR is invoked. The original attempt timestamp and grading remain unchanged.
    """
    from .questionnaires import extract_questions
    from .answer_import import parse_document_pages,parse_pdf_key,read_docx
    from .grading import ExamConfig
    from pypdf import PdfReader
    library=QuestionnaireLibrary(storage); recovered=[]; skipped=[]
    for a in completed_attempts(storage.attempts()):
        payload=storage.load_attempt(a.id)
        if payload.get('questionnaire_ref'): continue
        try:
            if not payload.get('document_ref'): raise ValueError('No hay documento original del solucionario.')
            name,data=storage.load_solution_document(payload['document_ref']); ext=Path(name).suffix.lower()
            if ext=='.pdf':
                reader=PdfReader(BytesIO(data))
                if reader.is_encrypted or len(reader.pages)>300: raise ValueError('PDF protegido o demasiado extenso.')
                from .pdf_pages import layout_text, textless_page_image
                pages=[layout_text(p) for p in reader.pages]
                # Keep the no-OCR recovery guarantee; skip only visually empty pages.
                if any(not t.strip() and textless_page_image(data,i) is not None for i,t in enumerate(pages)):
                    raise ValueError('El original tiene páginas sin texto que requieren revisión.')
                pages=[t for t in pages if t.strip()]
            elif ext=='.docx': pages=read_docx(data)
            else: raise ValueError('El original no contiene enunciados de texto.')
            if not pages or not all(p.strip() for p in pages): raise ValueError('El original no tiene texto completo.')
            official=parse_pdf_key(pages,data,name) if ext=='.pdf' else parse_document_pages(pages); c=ExamConfig(**payload['config'])
            if len(official.ordinary)!=c.questions or len(official.reserves)!=c.reserves or official.key!=payload['key']:
                raise ValueError('El solucionario original no coincide exactamente con la solución guardada.')
            qs,warnings=extract_questions(name,data)
            if {q.number for q in qs}!={c.number(i) for i in range(c.size)}:
                raise ValueError('La numeración de los enunciados no coincide con el simulacro.')
            ref=library.archive(name,data,qs,warnings)
            with storage.connection() as db:
                db.execute('BEGIN IMMEDIATE')
                row=db.execute('SELECT payload FROM saved_attempts WHERE id=?',(a.id,)).fetchone()
                if not row or json.loads(row[0])!=payload: raise ValueError('El simulacro cambió durante la recuperación.')
                updated=dict(payload,questionnaire_ref=ref); encoded=json.dumps(updated,ensure_ascii=False)
                db.execute('UPDATE saved_attempts SET payload=? WHERE id=?',(encoded,a.id))
                # Same archived document and numbering: retain explicit decisions
                # made before the enunciados were recovered, not old automatic links.
                from .topic_progress import source_identity
                old_source=json.dumps(source_identity(payload),ensure_ascii=False)
                new_source=json.dumps(source_identity(updated),ensure_ascii=False)
                db.execute("UPDATE attempt_topic_links SET source=? WHERE attempt_id=? AND source=? AND method='manual'",(new_source,a.id,old_source))
                for number,identity in db.execute('SELECT question,identity FROM topic_link_exclusions WHERE attempt_id=?',(a.id,)).fetchall():
                    if identity==exclusion_identity(payload,number):
                        db.execute('UPDATE topic_link_exclusions SET identity=? WHERE attempt_id=? AND question=?',(exclusion_identity(updated,number),a.id,number))
                for table in ('manual_draft','automatic_draft'):
                    draft=db.execute(f'SELECT payload FROM {table} WHERE id=1').fetchone()
                    if draft and json.loads(draft[0])==payload: db.execute(f'UPDATE {table} SET payload=? WHERE id=1',(encoded,))
            recovered.append(a.id)
        except Exception as e: skipped.append((a.config.name,str(e)))
    return recovered,skipped


def missing_questionnaires(storage,attempts=None):
    attempts=completed_attempts(storage.attempts()) if attempts is None else attempts
    return [a for a in attempts if not (storage.load_attempt(a.id) or {}).get('questionnaire_ref')]


