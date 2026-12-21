"""Training workflow with explicit progress saves and the existing answer viewer."""
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QLineEdit,QMessageBox,QRadioButton,QButtonGroup,QLabel,QPushButton,QDialog,QListWidget,QListWidgetItem,QAbstractItemView,QSizePolicy,QTextBrowser,QScrollArea
from PySide6.QtCore import Qt,Signal,QTimer
from .controls import order_combo
from .list_order import sort_records
from .controls import SafeComboBox,CenteredTile
from .models_ui import ModelSpinBox
from .progress_ui import text,action,panel,clear,result_summary,sync_topics_visible
from .grading import ExamConfig,evaluate,format_number
from .topics import TopicLibrary
from .attempt_dates import history_date,effective_stamp
from .training import TrainingStore,TrainingDraft,training_limits,bank,eligible,generate,questions_for,finish,answer_state,progress_groups,topic_labels,topic_availability
from .training_clock import TrainingClock,duration_text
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

class TrainingSpinBox(ModelSpinBox):
    """Use the same range validator as models; block generation during its warning."""
    def __init__(self,lo,hi,value):
        self.warning_pending=False
        super().__init__(lo,hi,value)
        self.warning_timer=QTimer(self); self.warning_timer.setSingleShot(True); self.warning_timer.timeout.connect(self.show_warning)
    def show_warning(self):
        try: QMessageBox.warning(self.window(),'Número fuera de rango',self.warning_message)
        finally: self.warning_pending=False
    def fixup(self,value):
        try: outside=not self.minimum()<=int(value.strip())<=self.maximum()
        except ValueError: outside=True
        if outside and not self.warning_pending:
            self.warning_pending=True; lo,hi=self.minimum(),self.maximum()
            self.warning_message=f'Introduce un número comprendido entre {lo} y {hi}.'; self.warning_timer.start(0)
        return str(self.value())
    def valid_for_generation(self):
        try: valid=self.minimum()<=int(self.lineEdit().text().strip())<=self.maximum()
        except ValueError: valid=False
        if not valid: self.lineEdit().setText(self.fixup(self.lineEdit().text()))
        return valid and not self.warning_pending

def topic_title(t):
    number=str(t.get('number','') or ''); name=t['name']; prefix='Tema '+number
    return name if not number or name.casefold()==prefix.casefold() or name.casefold().startswith(prefix.casefold()+' ') else prefix+' · '+name

class TopicChoice(QPushButton):
    """Full-width selectable card with a wrapping title and visible check state."""
    def __init__(self,title,checked,count=0):
        super().__init__(); self.setObjectName('trainingTopicCard'); self.setAccessibleName(title); self.setToolTip(title+f" · {count} preguntas disponibles")
        self.setCheckable(True); self.setChecked(checked); self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Minimum); self.setMinimumHeight(48)
        row=QHBoxLayout(self); row.setContentsMargins(12,9,12,9); row.setSpacing(12)
        self.mark=text(''); self.mark.setFixedSize(26,26); self.mark.setAlignment(Qt.AlignmentFlag.AlignCenter); row.addWidget(self.mark)
        self.title=text(title,wrap=True); self.title.setMinimumWidth(0); policy=QSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred); policy.setHeightForWidth(True); self.title.setSizePolicy(policy); row.addWidget(self.title,1)
        self.count_label=text(f'{count} pregunta' if count==1 else f'{count} preguntas'); self.count_label.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter); self.count_label.setStyleSheet('background:transparent;color:#75405B;font-weight:600;'); row.addWidget(self.count_label,0)
        for child in (self.mark,self.title,self.count_label): child.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setStyleSheet('QPushButton#trainingTopicCard {background:white;border:1px solid #E8CEDB;border-radius:12px;padding:0;} QPushButton#trainingTopicCard:hover {background:#FAEDF3;border-color:#C987A6;} QPushButton#trainingTopicCard:checked {background:#F4D6E3;border:1px solid #A55379;} QPushButton#trainingTopicCard:focus {border:2px solid #A55379;}')
        self.toggled.connect(self.refresh); self.refresh(checked)
    def refresh(self,checked):
        self.mark.setText('✓' if checked else '+'); self.mark.setStyleSheet('background:#A55379;color:white;border-radius:13px;font-weight:700;' if checked else 'background:#FAEDF3;color:#A55379;border-radius:13px;font-weight:600;')
        self.title.setStyleSheet('background:transparent;color:#75405B;'+('font-weight:600;' if checked else ''))

class TopicPicker(QDialog):
    def __init__(self,parent,topics,selected,counts=None):
        super().__init__(parent); self.setWindowTitle('Seleccionar temas'); self.resize(720,580)
        self.topics=topics; self.selected=set(selected); self.items={}; self.counts=counts or {}
        root=QVBoxLayout(self); root.setContentsMargins(20,18,20,18); root.setSpacing(12); root.addWidget(text('Temas del entrenamiento','heading'))
        self.query=QLineEdit(); self.query.setPlaceholderText('Buscar por número o nombre del tema…'); self.query.setClearButtonEnabled(True); bar=QHBoxLayout(); bar.addWidget(self.query,1); bar.addWidget(text('Ordenar por')); self.sort=order_combo('number',topics=True,changed=self.reorder); bar.addWidget(self.sort); root.addLayout(bar)
        self.scroll=QScrollArea(); self.scroll.setWidgetResizable(True); self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); root.addWidget(self.scroll,1)
        content=QWidget(); self.scroll.setWidget(content); cards=QVBoxLayout(content); self.cards=cards; cards.setContentsMargins(0,0,8,0); cards.setSpacing(7)
        for t in topics:
            item=TopicChoice(topic_title(t),t['id'] in self.selected,self.counts.get(t['id'],0)); cards.addWidget(item); self.items[t['id']]=item; item.toggled.connect(self.changed)
        self.empty=text('No hay temas que coincidan.','muted'); cards.addWidget(self.empty); self.empty.setVisible(not self.items); cards.addStretch()
        self.summary=text('','tileTitle',True); root.addWidget(self.summary)
        row=QHBoxLayout(); row.addWidget(action('General · todos los temas',self.general,'softAction')); row.addStretch(); row.addWidget(action('Cancelar',self.reject)); row.addWidget(action('Aplicar selección',self.accept,'primary')); root.addLayout(row)
        self.query.textChanged.connect(self.filter); self.changed()
        for b in self.findChildren(QPushButton): b.setAutoDefault(False)
        self.query.setFocus()
    def reorder(self,*_):
        records=sort_records(self.topics,self.sort.currentData(),lambda t:t['name'],lambda t:t.get('created'))
        for item in self.items.values(): self.cards.removeWidget(item)
        for i,t in enumerate(records): self.cards.insertWidget(i,self.items[t['id']])
        self.filter(self.query.text())

    def changed(self,*_):
        self.selected={tid for tid,item in self.items.items() if item.isChecked()}
        n=len(self.selected); total=sum(self.counts.get(t,0) for t in self.selected) if n else sum(self.counts.values()); self.summary.setText((('1 tema seleccionado' if n==1 else f'{n} temas seleccionados') if n else 'General · todos los temas')+f' · {total} '+('pregunta disponible' if total==1 else 'preguntas disponibles'))
    def filter(self,value):
        found=False
        for t in self.topics:
            visible=matches(value,t['name'],t.get('number',''),t.get('category','')); self.items[t['id']].setVisible(visible); found|=visible
        self.empty.setVisible(not found); self.scroll.verticalScrollBar().setValue(0)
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
        super().__init__(); self.window_ref=window; self.storage=window.storage; self.store=TrainingStore(self.storage); self.root=QVBoxLayout(self); self.root.setContentsMargins(0,0,0,0); self.payload=None; self.sid=None; self.draft=None; self.clock=None; self.clock_label=None; self.clock_button=None; self.save_notice=None; self.clock_timer=QTimer(self); self.clock_timer.setInterval(250); self.clock_timer.timeout.connect(self.clock_tick); self.orders={'continue':'new','history':'new'}; self.home()
    def base(self,title,back):
        if getattr(self,'group',None) is not None: self.group.deleteLater(); self.group=None
        self.clock_label=None; self.clock_button=None; self.save_notice=None
        clear(self.root); self.root.addWidget(action('‹ Volver',back),0,Qt.AlignmentFlag.AlignLeft); self.root.addWidget(text(title,'heading'))
    def home(self):
        if not self.allow_leave(): return
        self.base('Entrenamiento',lambda:self.window_ref.go('home')); self.root.addWidget(text('Practica con preguntas de tus simulacros guardados.','muted',True))
        from .ui import icon
        row=QHBoxLayout(); tiles=[('Realizar simulacro','clipboard',self.configure),('Repasar respuestas','book',self.history)]
        if any(not p.get('corrected') for _,_,p in self.store.entries()): tiles.append(('Continuar simulacro','history',self.continue_list))
        for title,symbol,callback in tiles:
            tile=CenteredTile(title.replace(' ','\n',1),icon(symbol)); tile.setAccessibleName(title); tile.setMinimumSize(125,180); tile.setMaximumSize(220,220); tile.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed); tile.setFixedHeight(200); tile.clicked.connect(callback); row.addWidget(tile,1)
        row.addStretch(); self.root.addLayout(row); self.root.addStretch()
    def list_order(self,key,refresh):
        bar=QHBoxLayout(); bar.addStretch(); bar.addWidget(text('Ordenar por'))
        combo=order_combo(self.orders[key])
        self.list_sort=combo
        def reorder(*_):
            self.orders[key]=combo.currentData(); refresh()
        combo.currentIndexChanged.connect(reorder); bar.addWidget(combo); self.root.addLayout(bar)

    def sorted_entries(self,key):
        return sort_records(self.store.entries(),self.orders[key],lambda r:r[2]['config']['name'],lambda r:effective_stamp(r[1],r[2]))

    def continue_list(self):
        self.base('Continuar simulacro',self.home); self.list_order('continue',self.continue_list); found=False
        for sid,stamp,p in self.sorted_entries('continue'):
            if p.get('corrected'): continue
            found=True; box=panel(self.root); box.addWidget(text(p['config']['name'],'tileTitle'))
            done=sum(bool(a) for a in p['answers']); box.addWidget(text(f'{history_date(stamp,p)} · {done}/{len(p["answers"])} contestadas o marcadas · Tiempo: {duration_text(p)}','muted',True)); h=QHBoxLayout()
            h.addWidget(action('Continuar',lambda checked=False,i=sid,x=p:self.open(i,x),'primary')); h.addWidget(action('Eliminar',lambda checked=False,i=sid:self.delete(i,self.continue_list),'softAction')); box.addLayout(h)
        if not found: self.root.addWidget(text('No hay simulacros en curso guardados.','muted'))
        self.root.addStretch()
    def allow_leave(self):
        if self.draft is None: return True
        was_running=self.clock.running
        self.clock.suspend(); self.clock_timer.stop()
        if not self.save_progress():
            if was_running: self.clock.resume()
            self.clock_timer.start(); self.refresh_clock(); return False
        self.draft=None; self.sid=None; self.payload=None; self.clock=None; return True
    def save_progress(self,*_,silent=False):
        if self.draft is None: return False
        if self.clock:
            self.clock.snapshot(self.payload); self.last_clock_checkpoint=self.clock.elapsed_ms
        try:
            self.sid=self.draft.save() if self.draft.dirty else self.draft.sid
            if self.save_notice is not None: self.save_notice.setText('Progreso guardado automáticamente.')
            return True
        except Exception as e:
            if self.save_notice is not None: self.save_notice.setText('No se pudo guardar el progreso.')
            if not silent: QMessageBox.warning(self,'No se pudo guardar',str(e))
            return False
    def refresh_clock(self):
        if self.clock is None or self.clock_label is None: return
        self.clock_label.setText(duration_text({'elapsed_ms':self.clock.elapsed_ms}))
        self.clock_button.setText('Pausar' if self.clock.running else 'Reanudar')
        self.clock_button.setAccessibleName('Pausar cronómetro' if self.clock.running else 'Reanudar cronómetro')
    def clock_tick(self):
        if self.draft is None or self.clock is None: return
        self.refresh_clock()
        # Persist only every five seconds, plus every user action. No database
        # write for each UI tick or while the stopwatch is paused.
        if self.clock.running and self.clock.elapsed_ms-self.last_clock_checkpoint>=5000:
            self.save_progress(silent=True)
    def toggle_clock(self):
        if self.clock is None: return
        self.clock.toggle(); self.refresh_clock(); self.save_progress()
    def configure(self):
        self.base('Realizar simulacro',self.home)
        try: sync_topics_visible(self); self.pool=bank(self.storage)
        except Exception as e: self.root.addWidget(text('No se pudo preparar el banco: '+str(e),'muted',True)); return
        p=panel(self.root); grid=QGridLayout(); p.addLayout(grid)
        self.topics=TopicLibrary(self.storage).entries(sort='number'); self.selected_topics=set(); self.topic=action('General · todos los temas  ›',self.choose_topics,'softAction')
        self.topic_summary=text('','tileTitle',True); self.topic_summary.setAlignment(Qt.AlignmentFlag.AlignCenter); self.topic_summary.setStyleSheet('font-size:18px;font-weight:700;color:#75405B;'); self.topic_summary.hide()
        self.count=TrainingSpinBox(0,500,0); self.reserve=TrainingSpinBox(0,100,0); self.adjusting=False
        self.count_limit=text(''); self.reserve_limit=text('')
        def number_cell(w,limit):
            cell=QWidget(); row=QHBoxLayout(cell); row.setContentsMargins(0,0,0,0); row.setSpacing(6); w.setFixedWidth(130); row.addWidget(w); limit.setStyleSheet('color:#A55379;font-weight:700;'); limit.setFixedWidth(limit.fontMetrics().horizontalAdvance('máx.')+12); row.addWidget(limit); row.addStretch(); return cell
        self.options=SafeComboBox()
        for n in range(2,6): self.options.addItem(str(n),n)
        self.options.setCurrentIndex(1)
        self.penalty=SafeComboBox(); self.penalty.setEditable(True)
        for s in ('0','1/4','1/3','1/2','1'): self.penalty.addItem(s)
        self.penalty.setCurrentText('1/3')
        self.name=QLineEdit(); self.name.setMaxLength(2147483647); self.name.setPlaceholderText('Nombre del simulacro (opcional)')
        self.options.setFixedWidth(130); self.penalty.setFixedWidth(130)
        self.name.setMaximumWidth(650); self.topic.setMaximumWidth(650); self.topic_summary.setMaximumWidth(650)
        grid.setColumnStretch(1,1); grid.setColumnStretch(2,1); grid.setHorizontalSpacing(18); grid.setVerticalSpacing(10)
        for i,(label,w) in enumerate((('Nombre',self.name),('Ámbito',self.topic),('',self.topic_summary),('Preguntas ordinarias',number_cell(self.count,self.count_limit)),('Preguntas de reserva',number_cell(self.reserve,self.reserve_limit)),('Opciones por pregunta',self.options),('Penalización por error',self.penalty))):
            grid.addWidget(text(label),i,0); grid.addWidget(w,i,1)
            if w in (self.options,self.penalty): grid.setAlignment(w,Qt.AlignmentFlag.AlignLeft)

        p.addWidget(text('Seleccionar preguntas','tileTitle')); h=QHBoxLayout(); h.setSpacing(8); self.filters={}
        for status in EVALUABLE:
            c=QPushButton({'Acierto':'Aciertos','Error':'Fallos','En blanco':'En blanco'}[status]); c.setCheckable(True); c.setChecked(True); c.setCursor(Qt.CursorShape.PointingHandCursor); c.setObjectName('trainingFilter'); c.setSizePolicy(QSizePolicy.Policy.Fixed,QSizePolicy.Policy.Fixed); c.setMinimumWidth(112); c.setStyleSheet('QPushButton#trainingFilter {text-align:center; border-radius:14px; padding:6px 15px; background:white; color:#75405B;} QPushButton#trainingFilter:hover {border-color:#A55379;} QPushButton#trainingFilter:checked {background:#F4D6E3; color:#75405B; border:1px solid #A55379; font-weight:600;}'); h.addWidget(c); self.filters[status]=c
            def update_filter(checked,c=c,status=status):
                c.setText(('✓  ' if checked else '+  ')+{'Acierto':'Aciertos','Error':'Fallos','En blanco':'En blanco'}[status]); self.availability(reset=True)
            c.setText('✓  '+c.text()); c.toggled.connect(update_filter)
        h.addStretch(); p.addLayout(h); self.start=action('Generar simulacro',self.start_exam,'primary'); self.start.setMinimumWidth(240); self.start.setMaximumWidth(320); p.addWidget(self.start,0,Qt.AlignmentFlag.AlignLeft)
        self.options.currentIndexChanged.connect(lambda *_:self.availability(reset=True))
        self.reserve.valueChanged.connect(lambda *_:self.availability()); self.count.valueChanged.connect(lambda *_:self.availability())
        self.availability(reset=True); self.root.addStretch()
    def choose_topics(self):
        dlg=TopicPicker(self,self.topics,self.selected_topics,topic_availability(self.pool,self.options.currentData(),self.statuses()))
        if dlg.exec()==QDialog.DialogCode.Accepted:
            self.selected_topics=set(dlg.selected); n=len(self.selected_topics); self.topic.setText(('1 tema seleccionado  ›' if n==1 else f'{n} temas seleccionados  ›') if n else 'General · todos los temas  ›')
            self.topic_summary.setText('  ·  '.join(topic_title(t) for t in self.topics if t['id'] in self.selected_topics)); self.topic_summary.setVisible(bool(self.selected_topics)); self.availability(reset=True)
    def scope_name(self):
        if not self.selected_topics: return 'General · todos los temas'
        return ' + '.join(('Tema '+t['number']) if t.get('number') else t['name'] for t in self.topics if t['id'] in self.selected_topics)
    def statuses(self): return [s for s,c in self.filters.items() if c.isChecked()]
    def availability(self,reset=False):
        if self.adjusting: return
        self.adjusting=True
        try:
            n=len(eligible(self.pool,self.selected_topics,self.options.currentData(),self.statuses())); _,reserve_max=training_limits(n)
            at_max=self.count.value()==self.count.maximum()
            self.reserve.setRange(0,reserve_max); maximum,_=training_limits(n,self.reserve.value()); self.count.setRange(1 if maximum else 0,maximum)
            if reset or at_max: self.count.setValue(maximum)
            self.count_limit.setText('máx.' if maximum and self.count.value()==maximum else '')
            self.reserve_limit.setText('máx.' if reserve_max and self.reserve.value()==reserve_max else '')
            self.count.setEnabled(n>0); self.reserve.setEnabled(reserve_max>0); self.available_count=n
        finally: self.adjusting=False
    def start_exam(self):
        try:
            if not self.available_count:
                QMessageBox.warning(self,'No hay preguntas disponibles','No hay preguntas con los temas, opciones y resultados seleccionados. Cambia la selección.'); return
            if not self.count.valid_for_generation() or not self.reserve.valid_for_generation(): return
            self.count.interpretText(); self.reserve.interpretText()
            c=ExamConfig(name=self.name.text().strip() or ('Entrenamiento · '+self.scope_name()),questions=self.count.value(),reserves=self.reserve.value(),options=self.options.currentData(),penalty=self.penalty.currentText().strip())
            p=generate(self.pool,c,self.selected_topics,self.statuses())
        except Exception as e: QMessageBox.warning(self,'No se pudo generar',str(e)); return
        self.open(None,p)
    def open(self,sid,p):
        self.clock_timer.stop(); self.draft=TrainingDraft(self.store,sid,p); self.sid=sid; self.payload=self.draft.payload; self.clock=TrainingClock(self.payload); self.last_clock_checkpoint=self.clock.elapsed_ms; self.render(); self.save_progress(); self.clock_timer.start()
    def render(self):
        p=self.payload; c=ExamConfig(**p['config']); i=p['cursor']; q=p['items'][i]['question']; self.base(c.name,self.home)
        save_row=QHBoxLayout(); save_row.addWidget(action('Guardar progreso',self.save_progress,'primary')); self.save_notice=text('Cambios pendientes de guardar' if self.draft.dirty else 'Progreso guardado automáticamente.','muted'); save_row.addWidget(self.save_notice); save_row.addStretch()
        self.clock_label=text('00:00:00','tileTitle'); self.clock_label.setAccessibleName('Tiempo de entrenamiento'); self.clock_label.setAlignment(Qt.AlignmentFlag.AlignCenter); self.clock_label.setMinimumWidth(115); self.clock_label.setStyleSheet('font-size:21px;font-weight:700;color:#75405B;background:#FFFFFF;border:1px solid #E8CEDB;border-radius:10px;padding:5px 10px; font-family:Consolas,monospace;')
        self.clock_button=action('Pausar',self.toggle_clock,'softAction'); self.clock_button.setMinimumWidth(100)
        save_row.addWidget(self.clock_label); save_row.addWidget(self.clock_button); self.root.addLayout(save_row); self.refresh_clock()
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
        self.payload['answers'][self.payload['cursor']]=value; self.render(); self.save_progress()
    def goto(self,i): self.payload['cursor']=i; self.render(); self.save_progress()
    def move(self,d): self.goto(self.payload['cursor']+d)
    def correct(self):
        if self.draft is None: return
        # The clock stops at the press, not at the end of the confirmation.
        was_running=self.clock.running; self.clock.suspend(); self.clock_timer.stop(); self.clock.snapshot(self.payload); self.refresh_clock()
        pending=self.payload['answers'].count(''); msg=(f'Hay {pending} respuestas pendientes. Se contarán como blancas si son evaluables. ' if pending else '')+'¿Finalizar y corregir el entrenamiento?'
        try:
            if QMessageBox.question(self,'Corregir simulacro',msg)!=QMessageBox.StandardButton.Yes: return
            completed=finish(self.payload); self.draft.save(completed)
            self.draft=None; self.payload=None; self.sid=None; self.clock=None; self.results(completed)
        except Exception as e: QMessageBox.warning(self,'No se pudo guardar',str(e))
        finally:
            if self.draft is not None:
                if was_running: self.clock.resume()
                self.clock_timer.start(); self.refresh_clock(); self.save_progress(silent=True)
    def results(self,p):
        self.base('Repasar respuestas · Entrenamiento',self.history); self.root.addWidget(text('Tiempo empleado: '+duration_text(p),'tileTitle')); c=ExamConfig(**p['config']); result=evaluate(c,p['key'],p['answers']); result_summary(self.root,self,c,result,{},questions=questions_for(p),topic_names=topic_labels(p)); self.root.addStretch()
    def history(self):
        self.base('Repasar respuestas · Entrenamiento',self.home); self.list_order('history',self.history); found=False
        for sid,stamp,p in self.sorted_entries('history'):
            if not p.get('corrected'): continue
            found=True; c=ExamConfig(**p['config']); r=evaluate(c,p['key'],p['answers']); box=panel(self.root); box.addWidget(text(c.name,'tileTitle')); box.addWidget(text(f'{history_date(stamp,p)} · Nota {format_number(r.grade)} / {c.maximum} · {r.correct} aciertos · {r.wrong} fallos · {r.blank} blancos · Tiempo: {duration_text(p)}','muted',True)); h=QHBoxLayout(); h.addWidget(action('Abrir',lambda checked=False,x=p:self.results(x),'primary')); h.addWidget(action('Eliminar',lambda checked=False,i=sid:self.delete(i,self.history),'softAction')); box.addLayout(h)
        if not found: self.root.addWidget(text('Todavía no hay entrenamientos corregidos.','muted'))
        self.root.addStretch()
    def delete(self,sid,callback):
        if QMessageBox.question(self,'Eliminar entrenamiento','¿Eliminar este entrenamiento? No se modifican los simulacros originales.')==QMessageBox.StandardButton.Yes: self.store.delete(sid); callback()
