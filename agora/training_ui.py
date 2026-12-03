"""Training workflow with durable drafts and the existing result/answer viewer."""
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QLineEdit,QMessageBox,QRadioButton,QButtonGroup,QLabel,QPushButton,QDialog,QListWidget,QListWidgetItem,QAbstractItemView,QSizePolicy,QTextBrowser
from PySide6.QtCore import Qt,Signal
from .controls import SafeComboBox,SafeSpinBox,CenteredTile
from .progress_ui import text,action,panel,clear,result_summary,sync_topics_visible
from .grading import ExamConfig,evaluate,format_number
from .topics import TopicLibrary
from .training import TrainingStore,bank,eligible,generate,questions_for,finish,answer_state,progress_groups,topic_labels
from .topic_progress import EVALUABLE
from .progress import matches

class OptionLabel(QLabel):
    clicked=Signal()
    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton: self.clicked.emit(); event.accept()
        else: super().mousePressEvent(event)

# Numbered navigation never reveals correctness before grading.
CIRCLE_LIMIT=30
STATE_LABELS={'pending':'Sin responder','blank':'En blanco','answered':'Respondida','annulled':'Anulada'}
STATE_COLORS={'pending':('#FFFFFF','#795C6B'),'blank':('#F0D8A5','#65491C'),'answered':('#A55379','#FFFFFF'),'annulled':('#E3E0E2','#563D49')}

class TopicPicker(QDialog):
    def __init__(self,parent,topics,selected):
        super().__init__(parent); self.setWindowTitle('Seleccionar temas'); self.resize(650,520)
        self.topics=topics; self.selected=set(selected); self.items={}
        root=QVBoxLayout(self); root.addWidget(text('Temas del entrenamiento','heading'))
        root.addWidget(text('Selecciona uno o varios temas marcando sus casillas. General incluye todo el banco.','muted',True))
        self.query=QLineEdit(); self.query.setPlaceholderText('Buscar por número o nombre del tema…'); self.query.setClearButtonEnabled(True); root.addWidget(self.query)
        self.list=QListWidget(); self.list.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection); root.addWidget(self.list,1)
        for t in topics:
            number=t.get('number',''); name=t['name']; prefix='Tema '+number; title=name if not number or name.casefold()==prefix.casefold() or name.casefold().startswith(prefix.casefold()+' ') else prefix+' · '+name
            item=QListWidgetItem(title); item.setFlags(item.flags()|Qt.ItemFlag.ItemIsUserCheckable); item.setData(Qt.ItemDataRole.UserRole,t['id']); item.setCheckState(Qt.CheckState.Checked if t['id'] in self.selected else Qt.CheckState.Unchecked); self.list.addItem(item); self.items[t['id']]=item
        self.summary=text('','muted',True); root.addWidget(self.summary)
        row=QHBoxLayout(); row.addWidget(action('General · todos los temas',self.general,'softAction')); row.addWidget(action('Cancelar',self.reject)); row.addWidget(action('Aplicar selección',self.accept,'primary')); root.addLayout(row)
        self.list.itemChanged.connect(self.changed); self.query.textChanged.connect(self.filter); self.changed()
    def changed(self,*_):
        self.selected={tid for tid,item in self.items.items() if item.checkState()==Qt.CheckState.Checked}
        self.summary.setText(f'{len(self.selected)} temas seleccionados' if self.selected else 'General · todos los temas')
    def filter(self,value):
        for t in self.topics: self.items[t['id']].setHidden(not matches(value,t['name'],t.get('number',''),t.get('category','')))
    def general(self):
        self.selected.clear(); self.accept()

class QuestionPicker(QDialog):
    def __init__(self,parent,payload,progress=False):
        super().__init__(parent); self.setWindowTitle('Ver avance' if progress else 'Ir a la pregunta'); self.resize(460,480); self.target=None
        root=QVBoxLayout(self); root.addWidget(text(self.windowTitle(),'heading')); root.addWidget(text('Pulsa una pregunta para ir directamente a ella.','muted',True))
        groups=progress_groups(payload)
        if progress:
            self.browser=QTextBrowser(); self.browser.setOpenLinks(False); self.browser.setOpenExternalLinks(False); root.addWidget(self.browser,1)
            captions={'pending':'Preguntas sin responder','blank':'Preguntas marcadas en blanco','answered':'Preguntas respondidas','annulled':'Preguntas anuladas'}
            parts=[]
            for key,values in groups.items():
                links=', '.join(f'<a href="q:{i}" style="color:#75405B; text-decoration:underline;">{n}</a>' for i,n in values) or 'Ninguna'
                parts.append(f'<p style="font-weight:600; color:#75405B;">{captions[key]} ({len(values)})</p><p>{links}</p>')
            self.browser.setHtml(''.join(parts)); self.browser.anchorClicked.connect(self.pick_link)
        else:
            self.query=QLineEdit(); self.query.setPlaceholderText('Buscar número de pregunta o reserva…'); self.query.setClearButtonEnabled(True); root.addWidget(self.query)
            self.list=QListWidget(); root.addWidget(self.list,1); config=ExamConfig(**payload['config'])
            for i,value in enumerate(payload['answers']): self.add(i,config.number(i),answer_state(value))
            self.query.textChanged.connect(self.filter); self.list.itemClicked.connect(self.pick); self.list.itemActivated.connect(self.pick); self.query.setFocus()
        root.addWidget(action('Cerrar',self.reject),0,Qt.AlignmentFlag.AlignRight)
    def pick_link(self,url):
        if url.scheme()=='q':
            self.target=int(url.path()); self.accept()
    def filter(self,value):
        value=value.strip().casefold()
        for i in range(self.list.count()):
            item=self.list.item(i); number=item.text().split(' · ')[0].removeprefix('Pregunta ').casefold(); item.setHidden(value not in number)
    def add(self,i,n,key):
        item=QListWidgetItem(f'Pregunta {n} · {STATE_LABELS[key]}'); item.setData(Qt.ItemDataRole.UserRole,i); self.list.addItem(item)
    def pick(self,item):
        i=item.data(Qt.ItemDataRole.UserRole)
        if i is not None: self.target=i; self.accept()

class TrainingPage(QWidget):
    def __init__(self,window):
        super().__init__(); self.window_ref=window; self.storage=window.storage; self.store=TrainingStore(self.storage); self.root=QVBoxLayout(self); self.root.setContentsMargins(0,0,0,0); self.payload=None; self.sid=None; self.home()
    def base(self,title,back):
        if getattr(self,'group',None) is not None: self.group.deleteLater(); self.group=None
        clear(self.root); self.root.addWidget(action('‹ Volver',back),0,Qt.AlignmentFlag.AlignLeft); self.root.addWidget(text(title,'heading'))
    def home(self):
        self.base('Entrenamiento',lambda:self.window_ref.go('home')); self.root.addWidget(text('Practica con preguntas de tus simulacros guardados. Sin generar preguntas nuevas.','muted',True))
        from .ui import icon
        row=QHBoxLayout()
        for title,symbol,callback in (('Realizar simulacro','clipboard',self.configure),('Repasar respuestas','book',self.history)):
            tile=CenteredTile(title.replace(' ','\n',1),icon(symbol)); tile.setAccessibleName(title); tile.setMinimumSize(125,180); tile.setMaximumSize(220,220); tile.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed); tile.setFixedHeight(200); tile.clicked.connect(callback); row.addWidget(tile,1)
        row.addStretch(); self.root.addLayout(row)
        for sid,stamp,p in self.store.entries():
            if not p.get('corrected'):
                box=panel(self.root); box.addWidget(text(p['config']['name']+' · En curso','tileTitle')); h=QHBoxLayout(); h.addWidget(action('Continuar',lambda checked=False,i=sid,x=p:self.open(i,x),'primary')); h.addWidget(action('Eliminar',lambda checked=False,i=sid:self.delete(i,self.home),'softAction')); box.addLayout(h)
        self.root.addStretch()
    def configure(self):
        self.base('Realizar simulacro',self.home)
        try: sync_topics_visible(self); self.pool=bank(self.storage)
        except Exception as e: self.root.addWidget(text('No se pudo preparar el banco: '+str(e),'muted',True)); return
        p=panel(self.root); grid=QGridLayout(); p.addLayout(grid)
        self.topics=TopicLibrary(self.storage).entries(sort='number'); self.selected_topics=set(); self.topic=action('General · todos los temas  ›',self.choose_topics,'softAction')
        self.topic_summary=text('','muted',True)
        self.count=SafeSpinBox(); self.count.setRange(1,500); self.count.setValue(20)
        self.reserve=SafeSpinBox(); self.reserve.setRange(0,100)
        self.options=SafeComboBox()
        for n in range(2,6): self.options.addItem(str(n),n)
        self.options.setCurrentIndex(1)
        self.penalty=SafeComboBox(); self.penalty.setEditable(True)
        for s in ('0','1/4','1/3','1/2','1'): self.penalty.addItem(s)
        self.penalty.setCurrentText('1/3')
        self.name=QLineEdit(); self.name.setMaxLength(120); self.name.setPlaceholderText('Nombre del simulacro (opcional)')
        for i,(label,w) in enumerate((('Nombre',self.name),('Ámbito',self.topic),('',self.topic_summary),('Preguntas ordinarias',self.count),('Preguntas de reserva',self.reserve),('Opciones por pregunta',self.options),('Penalización por error',self.penalty))): grid.addWidget(text(label),i,0); grid.addWidget(w,i,1)
        p.addWidget(text('Resultados del último intento original de cada pregunta','tileTitle')); h=QHBoxLayout(); self.filters={}
        for status in EVALUABLE:
            c=QPushButton({'Acierto':'Aciertos','Error':'Fallos','En blanco':'En blanco'}[status]); c.setCheckable(True); c.setChecked(True); c.setCursor(Qt.CursorShape.PointingHandCursor); c.setObjectName('trainingFilter'); c.setStyleSheet('QPushButton#trainingFilter {text-align:center; border-radius:16px; padding:10px; background:white; color:#75405B;} QPushButton#trainingFilter:checked {background:#A55379; color:white; border:1px solid #904268; font-weight:600;}'); h.addWidget(c); self.filters[status]=c; c.toggled.connect(self.availability)
        p.addLayout(h); self.available=text('','muted',True); p.addWidget(self.available); self.start=action('Generar simulacro',self.start_exam,'primary'); p.addWidget(self.start)
        self.options.currentIndexChanged.connect(self.availability)
        for w in (self.count,self.reserve): w.valueChanged.connect(self.availability)
        self.availability(); self.root.addStretch()
    def choose_topics(self):
        dlg=TopicPicker(self,self.topics,self.selected_topics)
        if dlg.exec()==QDialog.DialogCode.Accepted:
            self.selected_topics=set(dlg.selected); self.topic.setText(f'{len(self.selected_topics)} temas seleccionados  ›' if self.selected_topics else 'General · todos los temas  ›')
            self.topic_summary.setText(', '.join(t['name'] for t in self.topics if t['id'] in self.selected_topics)); self.availability()
    def scope_name(self):
        if not self.selected_topics: return 'General · todos los temas'
        return ' + '.join(('Tema '+t['number']) if t.get('number') else t['name'] for t in self.topics if t['id'] in self.selected_topics)
    def statuses(self): return [s for s,c in self.filters.items() if c.isChecked()]
    def availability(self,*_):
        n=len(eligible(self.pool,self.selected_topics,self.options.currentData(),self.statuses())); total=self.count.value()+self.reserve.value(); self.available.setText(f'{n} preguntas únicas disponibles · {total} solicitadas. Se conservan las alternativas originales. General combina temas disponibles e incluye preguntas sin tema vinculado.'); self.start.setEnabled(n>=total)
    def start_exam(self):
        try:
            c=ExamConfig(name=self.name.text().strip() or ('Entrenamiento · '+self.scope_name())[:120],questions=self.count.value(),reserves=self.reserve.value(),options=self.options.currentData(),penalty=self.penalty.currentText().strip())
            p=generate(self.pool,c,self.selected_topics,self.statuses()); sid=self.store.save(p)
        except Exception as e: QMessageBox.warning(self,'No se pudo generar',str(e)); return
        self.open(sid,p)
    def open(self,sid,p):
        self.sid=sid; self.payload=p; self.render()
    def persist(self): self.store.save(self.payload,self.sid)
    def render(self):
        p=self.payload; c=ExamConfig(**p['config']); i=p['cursor']; q=p['items'][i]['question']; self.base(c.name,self.home)
        h=QHBoxLayout(); h.addWidget(text(f'Pregunta {q["number"]} · {i+1}/{c.size}','tileTitle')); h.addStretch(); h.addWidget(text(f'{len(progress_groups(p)["answered"])}/{c.size} respondidas','muted')); self.root.addLayout(h)
        self.show_progress(p,c,i)
        box=panel(self.root); box.addWidget(text(q['stem'],'tileTitle',True)); self.group=QButtonGroup(self)
        for k,v in q['options'].items():
            r=QRadioButton(); r.setAccessibleName(k+'. '+v); row=QHBoxLayout(); row.addWidget(r); lab=OptionLabel(k+'. '+v); lab.setTextFormat(Qt.TextFormat.PlainText); lab.setWordWrap(True); lab.setCursor(Qt.CursorShape.PointingHandCursor); lab.clicked.connect(r.click); row.addWidget(lab,1); box.addLayout(row); self.group.addButton(r); r.setChecked(p['answers'][i]==k); r.clicked.connect(lambda checked=False,x=k:self.answer(x))
        h=QHBoxLayout(); h.addWidget(action('Dejar en blanco',lambda:self.answer('-'),'softAction')); h.addWidget(action('Anular pregunta',lambda:self.answer('X'),'softAction')); h.addWidget(action('Borrar selección',lambda:self.answer(''),'softAction')); box.addLayout(h)
        box.addWidget(text('Selección: '+({'-':'En blanco','X':'Anulada','':'Pendiente'}.get(p['answers'][i],p['answers'][i])),'muted'))
        nav=QHBoxLayout(); jump=action('Ir a la pregunta…',lambda:self.jump_dialog(),'softAction'); nav.addWidget(jump); nav.addStretch(); prev=action('‹ Anterior',lambda:self.move(-1),'softAction'); prev.setEnabled(i>0); nav.addWidget(prev); nxt=action('Siguiente ›',lambda:self.move(1),'primary'); nxt.setEnabled(i+1<c.size); nav.addWidget(nxt); self.root.addLayout(nav)
        self.root.addWidget(action('Corregir simulacro',self.correct,'primary')); self.root.addStretch()
    def show_progress(self,p,c,current):
        groups=progress_groups(p)
        summary=' · '.join(f'{len(groups[k])} {label}' for k,label in (('pending','sin responder'),('blank','en blanco'),('answered','respondidas'),('annulled','anuladas')))
        self.root.addWidget(text(summary,'muted',True))
        if c.size>CIRCLE_LIMIT:
            self.root.addWidget(action('Ver avance',lambda:self.jump_dialog(progress=True),'softAction'),0,Qt.AlignmentFlag.AlignLeft); return
        grid=QGridLayout(); grid.setSpacing(6); grid.setAlignment(Qt.AlignmentFlag.AlignLeft)
        for i,value in enumerate(p['answers']):
            state=answer_state(value); bg,fg=STATE_COLORS[state]; n=c.number(i)
            b=action(n,lambda checked=False,j=i:self.goto(j)); b.setObjectName('trainingCircle'); b.setFixedSize(38,38); b.setAccessibleName(f'Pregunta {n} · {STATE_LABELS[state]}'); b.setToolTip(b.accessibleName())
            border='3px solid #75405B' if i==current else '1px solid #C987A6'
            b.setStyleSheet(f'QPushButton#trainingCircle {{background:{bg}; color:{fg}; border:{border}; border-radius:19px; padding:0; text-align:center; font-weight:600;}} QPushButton#trainingCircle:focus {{border:3px solid #75405B;}}')
            grid.addWidget(b,i//10,i%10)
        self.root.addLayout(grid); self.root.addWidget(text('○ Pendiente  ·  Rosa: respondida  ·  Amarillo: blanco  ·  Gris: anulada','muted',True))
    def jump_dialog(self,progress=False):
        dlg=QuestionPicker(self,self.payload,progress)
        if dlg.exec()==QDialog.DialogCode.Accepted and dlg.target is not None: self.goto(dlg.target)
    def answer(self,value):
        self.payload['answers'][self.payload['cursor']]=value; self.persist(); self.render()
    def goto(self,i): self.payload['cursor']=i; self.persist(); self.render()
    def move(self,d): self.goto(self.payload['cursor']+d)
    def correct(self):
        pending=self.payload['answers'].count(''); msg=(f'Hay {pending} respuestas pendientes. Se contarán como blancas si son evaluables. ' if pending else '')+'¿Finalizar y corregir el entrenamiento?'
        if QMessageBox.question(self,'Corregir simulacro',msg)!=QMessageBox.StandardButton.Yes:return
        self.payload=finish(self.payload); self.persist(); self.results(self.payload)
    def results(self,p):
        self.base('Repasar respuestas · Entrenamiento',self.history); c=ExamConfig(**p['config']); result=evaluate(c,p['key'],p['answers']); result_summary(self.root,self,c,result,{},questions=questions_for(p),topic_names=topic_labels(p)); self.root.addStretch()
    def history(self):
        self.base('Repasar respuestas · Entrenamiento',self.home); found=False
        for sid,stamp,p in self.store.entries():
            if not p.get('corrected'): continue
            found=True; c=ExamConfig(**p['config']); r=evaluate(c,p['key'],p['answers']); box=panel(self.root); box.addWidget(text(c.name,'tileTitle')); box.addWidget(text(f'{stamp} · Nota {format_number(r.grade)} / {c.maximum} · {r.correct} aciertos · {r.wrong} fallos · {r.blank} blancos','muted',True)); h=QHBoxLayout(); h.addWidget(action('Abrir',lambda checked=False,x=p:self.results(x),'primary')); h.addWidget(action('Eliminar',lambda checked=False,i=sid:self.delete(i,self.history),'softAction')); box.addLayout(h)
        if not found: self.root.addWidget(text('Todavía no hay entrenamientos corregidos.','muted'))
        self.root.addStretch()
    def delete(self,sid,callback):
        if QMessageBox.question(self,'Eliminar entrenamiento','¿Eliminar este entrenamiento? No se modifican los simulacros originales.')==QMessageBox.StandardButton.Yes: self.store.delete(sid); callback()
