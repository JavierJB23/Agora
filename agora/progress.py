"""Read-only statistics and result filters, sharing the official scoring engine."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from fractions import Fraction
import unicodedata
from .attempt_dates import performed_value,effective_stamp
from .grading import ExamConfig, evaluate


def normalize(text):
    return ''.join(c for c in unicodedata.normalize('NFKD',str(text).casefold()) if not unicodedata.combining(c))


def matches(query,*values):
    return all(t in normalize(' '.join(str(v) for v in values)) for t in normalize(query).split())


@dataclass(frozen=True)
class Completed:
    id: int
    stamp: datetime
    config: ExamConfig
    result: object
    mode: str
    originals: dict
    performed_on: str | None = None

    @property
    def date_label(self):
        return self.stamp.strftime('%d/%m/%Y') if self.performed_on else 'Sin fecha'

    @property
    def full_date_label(self):
        return self.date_label if self.performed_on else 'Sin fecha · guardado: '+self.stamp.strftime('%d/%m/%Y · %H:%M')

    @property
    def normalized_grade(self):
        return None if self.result.grade is None else self.result.grade*10/Fraction(self.config.maximum)


def completed_attempts(attempts):
    out=[]
    for aid,stamp,d in attempts:
        if not d.get('corrected',d.get('stage')==3) or not d.get('key_source') or d.get('form'): continue
        try:
            c=ExamConfig(**d['config']); r=evaluate(c,d['key'],d['answers'])
            out.append(Completed(aid,effective_stamp(stamp,d),c,r,d.get('mode','manual'),dict(d.get('annul_originals',{})),performed_value(d)))
        except (ValueError,TypeError,KeyError,ZeroDivisionError): continue
    return sorted(out,key=lambda a:(a.stamp,a.id))


def filter_attempts(attempts,days=None,mode=None,query='',today=None):
    today=today or datetime.now().astimezone().date()
    cutoff=today-timedelta(days=days-1) if days else None
    return [a for a in attempts if (not cutoff or cutoff<=a.stamp.date()<=today) and (not mode or a.mode==mode) and matches(query,a.config.name)]


def summarize(attempts):
    grades=[a.normalized_grade for a in attempts if a.normalized_grade is not None]
    counts=tuple(sum(getattr(a.result,k) for a in attempts) for k in ('correct','wrong','blank'))
    return {'count':len(attempts),'mean':sum(grades,Fraction(0))/len(grades) if grades else None,
            'best':max(grades) if grades else None,'worst':min(grades) if grades else None,
            'delta':grades[-1]-grades[0] if len(grades)>1 else None,'counts':counts}


def trend(attempts,group='attempt'):
    buckets={}
    for a in attempts:
        grade=a.normalized_grade
        if grade is None: continue
        if group=='week':
            day=a.stamp.date()-timedelta(days=a.stamp.weekday()); key=day; label=day.strftime('%d/%m')
        elif group=='month':
            key=(a.stamp.year,a.stamp.month); label=a.stamp.strftime('%m/%Y')
        else: key=(a.stamp,a.id); label=a.stamp.strftime('%d/%m')
        buckets.setdefault(key,(label,[]))[1].append(grade)
    return [(label,sum(values,Fraction(0))/len(values)) for label,values in buckets.values()]


METRICS=(('Aciertos','correct','correct'),('Errores','wrong','wrong'),('En blanco','blank','neutral'),('Anuladas ordinarias','annulled','neutral'),('Reservas utilizadas','reserve_used','neutral'),('Evaluables','effective','neutral'))


def metric_rows(result,metric):
    status={'correct':'Acierto','wrong':'Error','blank':'En blanco','annulled':'Anulada'}
    if metric in status: return [r for r in result.rows if r.status==status[metric]]
    if metric=='reserve_used': return [r for r in result.rows if r.replaces]
    if metric=='effective': return [r for r in result.rows if r.status in ('Acierto','Error','En blanco')]
    return list(result.rows)


def answer_text(config,row,originals):
    if row.answer=='-': return 'En blanco'
    if row.answer!='X': return row.answer
    index=config.questions+int(row.number[1:])-1 if row.number.startswith('R') else int(row.number)-1
    original=originals.get(str(index),'')
    return 'Anulada'+(' · '+('En blanco' if original=='-' else original) if original else '')
