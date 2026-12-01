"""Read-only question navigation and official-answer presentation, independent of Qt."""
from dataclasses import dataclass
from html import escape
from .progress import metric_rows, answer_text

@dataclass(frozen=True)
class ReviewItem:
    exam: str
    number: str
    question: object
    solution: str
    answer: str
    status: str
    replaces: str = ''


def item_for(config,row,originals,questions):
    return ReviewItem(config.name,row.number,(questions or {}).get(row.number),
                      'Anulada' if row.solution=='X' else row.solution,
                      answer_text(config,row,originals),row.status,row.replaces)


def items_for(config,result,originals,metric,questions=None):
    return [item_for(config,r,originals,questions) for r in metric_rows(result,metric)]


def option_styles(item):
    """Never infer a correction from text, nor paint ambiguous printed labels."""
    q=item.question
    if q is None: return []
    options=list(q.raw_options if q.review and q.raw_options else q.options.items())
    ambiguous=bool(q.review and q.raw_options)
    cancelled=item.status in ('Anulada','Reserva anulada')
    return [(k,v,'normal' if ambiguous or cancelled else 'correct' if k==item.solution else 'wrong' if k==item.answer and item.answer!=item.solution else 'normal') for k,v in options]


def question_html(item):
    q=item.question
    if q is None:
        return '<p>No hay enunciado importado para esta pregunta. Puedes añadirlo desde Mis simulacros → Enunciados.</p>'
    def safe(s): return escape(str(s)).replace('\n','<br>')
    html=['<p style="font-size:15pt;font-weight:600;white-space:pre-wrap;">'+safe(q.stem)+'</p>']
    for k,v,role in option_styles(item):
        color={'correct':'#30764D','wrong':'#A13952','normal':'#46333D'}[role]
        mark={'correct':' ✓','wrong':' ✗','normal':''}[role]
        weight='700' if role=='correct' else '400'
        html.append(f'<p style="font-size:13pt;color:{color};font-weight:{weight};white-space:pre-wrap;">{safe(k)}. {safe(v)}{mark}</p>')
    if q.review:
        html.append('<p style="color:#795C6B;">Enunciado pendiente de revisión. '+('Las letras impresas son ambiguas; no se resaltan alternativas hasta corregirlas.' if q.raw_options else '')+'</p>')
    if item.status in ('Anulada','Reserva anulada'):
        html.append('<p style="color:#795C6B;">Pregunta anulada; no cuenta en la nota.</p>')
    return ''.join(html)
