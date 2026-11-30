"""Question-level topic statistics. A topic link is explicit, never guessed from a name."""
from dataclasses import dataclass
from fractions import Fraction
from .progress import matches

EVALUABLE = ('Acierto', 'Error', 'En blanco')


def source_identity(payload):
    """A correction or rename is not a new question source; replacing it is."""
    c = payload.get('config') or {}
    identity=[payload.get('document_ref') or '', payload.get('key_source') or '',
            c.get('questions'), c.get('reserves'), c.get('options')]
    if payload.get('questionnaire_ref'): identity.append(payload['questionnaire_ref'])
    return identity


@dataclass(frozen=True)
class TopicResponse:
    attempt: object
    row: object
    topic_id: str
    topic_name: str
    reference: str = ''


def topic_responses(attempts, links):
    """Keep one occurrence per attempt/question, even when repeated in other exams."""
    out = []
    for a in attempts:
        by_number = links.get(a.id, {})
        for r in a.result.rows:
            link = by_number.get(r.number)
            if link and r.status in EVALUABLE:
                out.append(TopicResponse(a, r, link['topic_id'], link['topic_name'], link.get('reference', '')))
    return out


def group_topics(responses, query=''):
    grouped = {}
    for r in responses:
        if matches(query, r.topic_name):
            grouped.setdefault(r.topic_id, []).append(r)
    return sorted(grouped.values(), key=lambda rows: (rows[-1].topic_name.casefold(), rows[-1].topic_id))


def topic_counts(responses):
    return tuple(sum(r.row.status == status for r in responses) for status in EVALUABLE)


def topic_accuracy(responses):
    counts = topic_counts(responses)
    return Fraction(100 * counts[0], sum(counts)) if sum(counts) else None


def topic_trend(responses):
    buckets = {}
    for r in responses:
        buckets.setdefault(r.attempt.id, []).append(r)
    return [(rows[0].attempt.stamp.strftime('%d/%m'), topic_accuracy(rows)) for rows in buckets.values()]


def review_groups(attempts,links):
    """Every evaluable attempt is shown once, including unlinked questions."""
    out={}
    for a in reversed(attempts):
        for r in a.result.rows:
            if r.status not in EVALUABLE: continue
            tid=links.get(a.id,{}).get(r.number,{}).get('topic_id','')
            out.setdefault(tid,[]).append((a,r))
    return out
