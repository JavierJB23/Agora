"""Training workflow with durable drafts and the existing result/answer viewer."""
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QCheckBox,QLineEdit,QMessageBox,QRadioButton,QButtonGroup,QLabel
from PySide6.QtCore import Qt,Signal
from .controls import SafeComboBox,SafeSpinBox
from .progress_ui import text,action,panel,clear,result_summary,sync_topics_visible
from .grading import ExamConfig,evaluate,format_number
from .topics import TopicLibrary
from .training import TrainingStore,bank,eligible,generate,questions_for,finish
from .topic_progress import EVALUABLE

class OptionLabel(QLabel):
    clicked=Signal()
    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton: self.clicked.emit(); event.accept()
        else: super().mousePressEvent(event)

class TrainingPage(QWidget):
    def __init__(self,window):
        super().__init__(); self.window_ref=window; self.storage=window.storage; self.store=TrainingStore(self.storage); self.root=QVBoxLayout(self); self.root.setContentsMargins(0,0,0,0); self.payload=None; self.sid=None; self.home()
    def base(self,title,back):
        if getattr(self,'group',None) is not None: self.group.deleteLater(); self.group=None
        clear(self.root); self.root.addWidget(action('‹ Volver',back),0,Qt.AlignmentFlag.AlignLeft); self.root.addWidget(text(title,'heading'))
    def home(self):
        self.base('Entrenamiento',lambda:self.window_ref.go('home')); self.root.addWidget(text('Practica con preguntas de tus simulacros guardados. Sin generar preguntas nuevas.','muted',True))
        row=QHBoxLayout(); row.addWidget(action('Realizar simulacro',self.configure,'primary')); row.addWidget(action('Repasar respuestas',self.history,'softAction')); self.root.addLayout(row)
        for sid,stamp,p in self.store.entries():
            if not p.get('corrected'):
                box=panel(self.root); box.addWidget(text(p['config']['name']+' · En curso','tileTitle')); h=QHBoxLayout(); h.addWidget(action('Continuar',lambda checked=False,i=sid,x=p:self.open(i,x),'primary')); h.addWidget(action('Eliminar',lambda checked=False,i=sid:self.delete(i,self.home),'softAction')); box.addLayout(h)
        self.root.addStretch()
    def configure(self):
        self.base('Realizar simulacro',self.home)
        try: sync_topics_visible(self); self.pool=bank(self.storage)
        except Exception as e: self.root.addWidget(text('No se pudo preparar el banco: '+str(e),'muted',True)); return
        p=panel(self.root); grid=QGridLayout(); p.addLayout(grid)
        self.topic=SafeComboBox(); self.topic.addItem('General · todos los temas','')
        for t in TopicLibrary(self.storage).entries(sort='number'): self.topic.addItem(t['name'],t['id'])
        self.count=SafeSpinBox(); self.count.setRange(1,500); self.count.setValue(20)
        self.reserve=SafeSpinBox(); self.reserve.setRange(0,100)
        self.options=SafeComboBox()
        for n in range(2,6): self.options.addItem(str(n),n)
        self.options.setCurrentIndex(1)
        self.penalty=SafeComboBox(); self.penalty.setEditable(True)
        for s in ('0','1/4','1/3','1/2','1'): self.penalty.addItem(s)
        self.penalty.setCurrentText('1/3')
        self.name=QLineEdit(); self.name.setPlaceholderText('Nombre opcional')
        for i,(label,w) in enumerate((('Ámbito',self.topic),('Preguntas ordinarias',self.count),('Preguntas de reserva',self.reserve),('Opciones por pregunta',self.options),('Penalización por error',self.penalty),('Nombre',self.name))): grid.addWidget(text(label),i,0); grid.addWidget(w,i,1)
        p.addWidget(text('Resultados del último intento original de cada pregunta','tileTitle')); h=QHBoxLayout(); self.filters={}
        for status in EVALUABLE:
            c=QCheckBox({'Acierto':'Aciertos','Error':'Fallos','En blanco':'En blanco'}[status]); c.setChecked(True); h.addWidget(c); self.filters[status]=c; c.toggled.connect(self.availability)
        p.addLayout(h); self.available=text('','muted',True); p.addWidget(self.available); self.start=action('Generar simulacro',self.start_exam,'primary'); p.addWidget(self.start)
        for w in (self.topic,self.options): w.currentIndexChanged.connect(self.availability)
        for w in (self.count,self.reserve): w.valueChanged.connect(self.availability)
        self.availability(); self.root.addStretch()
    def statuses(self): return [s for s,c in self.filters.items() if c.isChecked()]
    def availability(self,*_):
        n=len(eligible(self.pool,self.topic.currentData(),self.options.currentData(),self.statuses())); total=self.count.value()+self.reserve.value(); self.available.setText(f'{n} preguntas únicas disponibles · {total} solicitadas. Se conservan las alternativas originales. General combina temas disponibles e incluye preguntas sin tema vinculado.'); self.start.setEnabled(n>=total)
    def start_exam(self):
        try:
            c=ExamConfig(name=self.name.text().strip() or ('Entrenamiento · '+self.topic.currentText())[:120],questions=self.count.value(),reserves=self.reserve.value(),options=self.options.currentData(),penalty=self.penalty.currentText().strip())
            p=generate(self.pool,c,self.topic.currentData(),self.statuses()); sid=self.store.save(p)
        except Exception as e: QMessageBox.warning(self,'No se pudo generar',str(e)); return
        self.open(sid,p)
    def open(self,sid,p):
        self.sid=sid; self.payload=p; self.render()
    def persist(self): self.store.save(self.payload,self.sid)
    def render(self):
        p=self.payload; c=ExamConfig(**p['config']); i=p['cursor']; q=p['items'][i]['question']; self.base(c.name,self.home)
        h=QHBoxLayout(); h.addWidget(text(f'Pregunta {q["number"]} · {i+1}/{c.size}','tileTitle')); h.addStretch(); h.addWidget(text(f'{sum(bool(x) for x in p["answers"])}/{c.size} respondidas','muted')); self.root.addLayout(h)
        box=panel(self.root); box.addWidget(text(q['stem'],'tileTitle',True)); self.group=QButtonGroup(self)
        for k,v in q['options'].items():
            r=QRadioButton(); r.setAccessibleName(k+'. '+v); row=QHBoxLayout(); row.addWidget(r); lab=OptionLabel(k+'. '+v); lab.setTextFormat(Qt.TextFormat.PlainText); lab.setWordWrap(True); lab.setCursor(Qt.CursorShape.PointingHandCursor); lab.clicked.connect(r.click); row.addWidget(lab,1); box.addLayout(row); self.group.addButton(r); r.setChecked(p['answers'][i]==k); r.clicked.connect(lambda checked=False,x=k:self.answer(x))
        h=QHBoxLayout(); h.addWidget(action('Dejar en blanco',lambda:self.answer('-'),'softAction')); h.addWidget(action('Anular pregunta',lambda:self.answer('X'),'softAction')); h.addWidget(action('Borrar selección',lambda:self.answer(''),'softAction')); box.addLayout(h)
        box.addWidget(text('Selección: '+({'-':'En blanco','X':'Anulada','':'Pendiente'}.get(p['answers'][i],p['answers'][i])),'muted'))
        nav=QHBoxLayout(); prev=action('‹ Anterior',lambda:self.move(-1),'softAction'); prev.setEnabled(i>0); nav.addWidget(prev); self.jump=SafeSpinBox(); self.jump.setRange(1,c.size); self.jump.setValue(i+1); nav.addWidget(self.jump); nav.addWidget(action('Ir a pregunta',lambda:self.goto(self.jump.value()-1))); nxt=action('Siguiente ›',lambda:self.move(1),'primary'); nxt.setEnabled(i+1<c.size); nav.addWidget(nxt); self.root.addLayout(nav)
        self.root.addWidget(action('Corregir simulacro',self.correct,'primary')); self.root.addStretch()
    def answer(self,value):
        self.payload['answers'][self.payload['cursor']]=value; self.persist(); self.render()
    def goto(self,i): self.payload['cursor']=i; self.persist(); self.render()
    def move(self,d): self.goto(self.payload['cursor']+d)
    def correct(self):
        pending=self.payload['answers'].count(''); msg=(f'Hay {pending} respuestas pendientes. Se contarán como blancas si son evaluables. ' if pending else '')+'¿Finalizar y corregir el entrenamiento?'
        if QMessageBox.question(self,'Corregir simulacro',msg)!=QMessageBox.StandardButton.Yes:return
        self.payload=finish(self.payload); self.persist(); self.results(self.payload)
    def results(self,p):
        self.base('Repasar respuestas · Entrenamiento',self.history); c=ExamConfig(**p['config']); result=evaluate(c,p['key'],p['answers']); result_summary(self.root,self,c,result,{},questions=questions_for(p)); self.root.addStretch()
    def history(self):
        self.base('Repasar respuestas · Entrenamiento',self.home); found=False
        for sid,stamp,p in self.store.entries():
            if not p.get('corrected'): continue
            found=True; c=ExamConfig(**p['config']); r=evaluate(c,p['key'],p['answers']); box=panel(self.root); box.addWidget(text(c.name,'tileTitle')); box.addWidget(text(f'{stamp} · Nota {format_number(r.grade)} / {c.maximum} · {r.correct} aciertos · {r.wrong} fallos · {r.blank} blancos','muted',True)); h=QHBoxLayout(); h.addWidget(action('Abrir',lambda checked=False,x=p:self.results(x),'primary')); h.addWidget(action('Eliminar',lambda checked=False,i=sid:self.delete(i,self.history),'softAction')); box.addLayout(h)
        if not found: self.root.addWidget(text('Todavía no hay entrenamientos corregidos.','muted'))
        self.root.addStretch()
    def delete(self,sid,callback):
        if QMessageBox.question(self,'Eliminar entrenamiento','¿Eliminar este entrenamiento? No se modifican los simulacros originales.')==QMessageBox.StandardButton.Yes: self.store.delete(sid); callback()
