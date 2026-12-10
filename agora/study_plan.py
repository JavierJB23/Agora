"""Local study agenda; dates are calendar days, no external services."""
from datetime import date, timedelta
from uuid import uuid4

REVIEW_INTERVALS = (1, 3, 7, 14, 30)  # days after the initial study session

class StudyPlan:
    def __init__(self, storage):
        self.storage = storage
        with storage.connection() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS study_plan_tasks (
                id TEXT PRIMARY KEY, topic_id TEXT NOT NULL, kind TEXT NOT NULL,
                due TEXT NOT NULL, minutes INTEGER NOT NULL, completed TEXT,
                spaced INTEGER NOT NULL, series TEXT NOT NULL)''')
    def add(self, topic_id, due, minutes, spaced=False, kind='Estudiar'):
        if kind not in ('Estudiar','Repasar') or not isinstance(due,date) or type(minutes) is not int or not 1<=minutes<=1440:
            raise ValueError('Introduce una fecha y una duración válida (1–1440 minutos).')
        tid=uuid4().hex
        with self.storage.connection() as db:
            if not db.execute('SELECT 1 FROM study_topics WHERE id=?',(topic_id,)).fetchone():
                raise ValueError('Selecciona un tema guardado.')
            db.execute('INSERT INTO study_plan_tasks VALUES (?,?,?,?,?,?,?,?)',(tid,topic_id,kind,due.isoformat(),minutes,None,int(bool(spaced and kind=='Estudiar')),tid))
        return tid
    def entries(self):
        with self.storage.connection() as db:
            return [dict(zip(('id','topic_id','name','number','kind','due','minutes','completed','spaced','series'),r)) for r in db.execute('''SELECT p.id,p.topic_id,t.name,t.number,p.kind,p.due,p.minutes,p.completed,p.spaced,p.series
                FROM study_plan_tasks p LEFT JOIN study_topics t ON t.id=p.topic_id ORDER BY p.due,p.id''')]
    def complete(self, task_id, today=None):
        today=today or date.today()
        with self.storage.connection() as db:
            row=db.execute('SELECT topic_id,kind,minutes,completed,spaced,series FROM study_plan_tasks WHERE id=?',(task_id,)).fetchone()
            if not row or row[3]: return False
            topic,kind,minutes,_,spaced,series=row
            if not db.execute('SELECT 1 FROM study_topics WHERE id=?',(topic,)).fetchone(): raise ValueError('El tema ya no está en la biblioteca.')
            db.execute('UPDATE study_plan_tasks SET completed=? WHERE id=?',(today.isoformat(),task_id))
            if spaced and kind=='Estudiar':
                db.executemany('INSERT INTO study_plan_tasks VALUES (?,?,?,?,?,?,?,?)',[(uuid4().hex,topic,'Repasar',(today+timedelta(days=n)).isoformat(),minutes,None,0,series) for n in REVIEW_INTERVALS])
            return True
    def reschedule(self,task_id,due):
        if not isinstance(due,date): raise ValueError('Fecha no válida.')
        with self.storage.connection() as db:
            return bool(db.execute('UPDATE study_plan_tasks SET due=? WHERE id=? AND completed IS NULL',(due.isoformat(),task_id)).rowcount)
    def delete(self,task_id):
        with self.storage.connection() as db:
            return bool(db.execute('DELETE FROM study_plan_tasks WHERE id=?',(task_id,)).rowcount)


def groups(rows,today=None):
    key=(today or date.today()).isoformat()
    return { 'Hoy y atrasadas':[r for r in rows if not r['completed'] and r['due']<=key],
             'Próximas':[r for r in rows if not r['completed'] and r['due']>key],
             'Completadas':[r for r in rows if r['completed']] }
