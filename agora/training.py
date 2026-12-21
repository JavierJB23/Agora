"""Local practice bank: only archived, corrected questions with verified labels.
Training snapshots are independent of the original attempts and their statistics.
"""
from dataclasses import asdict
import json, random, hashlib, unicodedata
from copy import deepcopy
from collections import Counter
from datetime import datetime
from .grading import ExamConfig, evaluate
from .progress import completed_attempts
from .questionnaires import QuestionnaireLibrary, Question
from .topic_progress import EVALUABLE
from .topics import TopicLibrary


def clean(s): return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())

def fingerprint(q):
    # Keep option order: alternatives such as 'A y B' refer to original letters.
    return hashlib.sha256(json.dumps([clean(q.stem),[(k,clean(v)) for k,v in q.options.items()]],ensure_ascii=False).encode()).hexdigest()


def bank(storage):
    attempts=storage.attempts(); records={aid:p for aid,_,p in attempts}
    links=storage.topic_links(); topics={t['id']:t['name'] for t in TopicLibrary(storage).entries()}
    lib=QuestionnaireLibrary(storage); cache={}; unique={}; conflicts=set()
    for a in reversed(completed_attempts(attempts)):
        p=records[a.id]; ref=p.get('questionnaire_ref')
        if not ref: continue
        if ref not in cache:
            try: cache[ref]={q.number:q for q in lib.load(ref)[2]}
            except (ValueError,TypeError,KeyError): cache[ref]={}
        for r in a.result.rows:
            if r.status not in EVALUABLE: continue
            q=cache[ref].get(r.number)
            if not q or q.review or q.raw_options or not q.stem.strip(): continue
            if list(q.options)!=list('ABCDE'[:len(q.options)]) or not 2<=len(q.options)<=5 or r.solution not in q.options or any(not v.strip() for v in q.options.values()): continue
            identity=fingerprint(q); answer=clean(q.options[r.solution])
            if identity in unique:
                if unique[identity]['answer_text']!=answer: conflicts.add(identity)
                continue
            tid=links.get(a.id,{}).get(r.number,{}).get('topic_id','')
            unique[identity]=dict(question=asdict(q),solution=r.solution,status=r.status,topic_id=tid if tid in topics else '',topic_name=topics.get(tid,''),source=a.config.name,source_number=r.number,source_attempt=a.id,answer_text=answer)
    return [v for k,v in unique.items() if k not in conflicts]


def topic_ids(topic):
    # Empty selection means General. Preserve compatibility with FIX01 strings.
    return frozenset([topic] if isinstance(topic,str) and topic else topic or ())


def eligible(items,topic,options,statuses):
    selected=topic_ids(topic)
    return [x for x in items if (not selected or x['topic_id'] in selected) and len(x['question']['options'])==options and x['status'] in statuses]


def topic_availability(items,options,statuses):
    """Count the same unique, eligible questions used to generate training."""
    return Counter(x['topic_id'] for x in eligible(items,'',options,statuses))


def training_date(stamp):
    """Display persisted UTC timestamps in the computer's local timezone."""
    try:
        return datetime.fromisoformat(stamp).astimezone().strftime('%d/%m/%Y · %H:%M')
    except (ValueError,TypeError,OverflowError,OSError):
        return 'Fecha no disponible'


def answer_state(value):
    return {'':'pending','-':'blank','X':'annulled'}.get(value,'answered')


def progress_groups(payload):
    config=ExamConfig(**payload['config'])
    groups={key:[] for key in ('pending','blank','answered','annulled')}
    for i,value in enumerate(payload['answers']):
        groups[answer_state(value)].append((i,config.number(i)))
    return groups


def topic_labels(payload):
    return {x['question']['number']:x.get('topic_name') or 'Sin tema vinculado' for x in payload['items']}



def generate(items,config,topic='',statuses=EVALUABLE,rng=None):
    pool=eligible(items,topic,config.options,statuses)
    if len(pool)<config.size:
        raise ValueError(f'Solo hay {len(pool)} preguntas disponibles con esos filtros. Necesitas {config.size} (incluidas las reservas).')
    rng=rng or random.SystemRandom()
    # Cover different topics in General (or different source exams in a single
    # topic) whenever the available bank and requested size permit it.
    buckets={}
    for item in pool:
        bucket=item['source_attempt'] if len(topic_ids(topic))==1 else item['topic_id']
        buckets.setdefault(bucket,[]).append(item)
    for bucket in buckets.values(): rng.shuffle(bucket)
    chosen=[]
    while len(chosen)<config.size:
        order=list(buckets); rng.shuffle(order)
        for k in order:
            if buckets[k]: chosen.append(buckets[k].pop())
            if len(chosen)==config.size: break
        buckets={k:v for k,v in buckets.items() if v}
    rng.shuffle(chosen)
    rows=[]
    for i,x in enumerate(chosen):
        q=dict(x['question'],number=config.number(i),reference=''); rows.append(dict(x,question=q))
    return dict(performed_on=datetime.now().astimezone().date().isoformat(),config=asdict(config),items=rows,key=[x['solution'] for x in rows],answers=['']*config.size,cursor=0,corrected=False,topic=topic if isinstance(topic,str) else sorted(topic_ids(topic)),statuses=list(statuses))


def questions_for(payload):
    return {x['question']['number']:Question(**x['question']) for x in payload['items']}

class TrainingStore:
    def __init__(self,storage):
        self.storage=storage
        with storage.connection() as db:
            db.execute('CREATE TABLE IF NOT EXISTS training_sessions (id INTEGER PRIMARY KEY, updated TEXT NOT NULL, payload TEXT NOT NULL)')
    def save(self,payload,sid=None):
        stamp=self.storage.timestamp(); encoded=json.dumps(payload,ensure_ascii=False)
        with self.storage.connection() as db:
            if sid is None: return db.execute('INSERT INTO training_sessions(updated,payload) VALUES (?,?)',(stamp,encoded)).lastrowid
            if db.execute('UPDATE training_sessions SET updated=?,payload=? WHERE id=?',(stamp,encoded,sid)).rowcount!=1: raise ValueError('El entrenamiento ya no existe.')
        return sid
    def entries(self):
        with self.storage.connection() as db: return [(i,t,json.loads(p)) for i,t,p in db.execute('SELECT id,updated,payload FROM training_sessions ORDER BY updated DESC,id DESC')]
    def delete(self,sid):
        with self.storage.connection() as db: db.execute('DELETE FROM training_sessions WHERE id=?',(sid,))



class TrainingDraft:
    """Track a mutable live session and atomically persist each requested revision."""
    def __init__(self,store,sid,payload):
        self.store=store; self.sid=sid; self.payload=deepcopy(payload)
        self.saved=deepcopy(payload) if sid is not None else None

    @property
    def dirty(self):
        return self.saved is None or self.payload!=self.saved

    def save(self,payload=None):
        candidate=self.payload if payload is None else payload
        sid=self.store.save(candidate,self.sid)
        self.sid=sid; self.payload=candidate; self.saved=deepcopy(candidate)
        return sid


def training_limits(available,reserves=0):
    """Reserve capacity leaves at least one ordinary question; both share the bank."""
    available=max(0,int(available))
    reserve_max=min(100,max(0,available-1))
    reserves=min(reserve_max,max(0,int(reserves)))
    return min(500,max(0,available-reserves)),reserve_max

def finish(payload):
    config=ExamConfig(**payload['config']); answers=[x or '-' for x in payload['answers']]
    evaluate(config,payload['key'],answers)
    return dict(payload,answers=answers,corrected=True)
