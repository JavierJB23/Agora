"""Manual correction wizard; import a solution key, then enter personal answers."""
from pathlib import Path
from dataclasses import asdict, replace
from PySide6.QtCore import Qt, QStringListModel, QDate
from PySide6.QtGui import QShortcut, QKeySequence
from PySide6.QtWidgets import (QWidget,QLabel,QPushButton,QVBoxLayout,QHBoxLayout,QGridLayout,QFrame,
 QLineEdit,QCheckBox,QMessageBox,QInputDialog,QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView,QApplication,QDialog,QMenu,QCompleter,QDateEdit)
from .controls import order_combo
from .attempt_dates import performed_value
from .grading import ExamConfig, evaluate, format_number, change_answer, restore_answer
from .controls import SafeComboBox, SafeSpinBox
from .answer_import import extract_key, KEY_EXTENSIONS
from .import_ui import ImportDialog

ALIGN=Qt.AlignmentFlag

def label(text,role='',wrap=False):
    x=QLabel(text); x.setTextFormat(Qt.TextFormat.PlainText); x.setWordWrap(wrap)
    if role: x.setObjectName(role)
    return x

def btn(text,fn,role=''):
    x=QPushButton(text); x.setCursor(Qt.CursorShape.PointingHandCursor)
    if role: x.setObjectName(role)
    x.clicked.connect(fn); return x

def panel(parent, margins=18):
    f=QFrame(); f.setObjectName('panel'); l=QVBoxLayout(f); l.setContentsMargins(*([margins]*4)); l.setSpacing(10); parent.addWidget(f); return l

def confirm(parent,title,text):
    box=QMessageBox(parent); box.setWindowTitle(title); box.setText(text); box.setTextFormat(Qt.TextFormat.PlainText); box.setIcon(QMessageBox.Icon.Question)
    yes=box.addButton('Sí',QMessageBox.ButtonRole.YesRole); no=box.addButton('No',QMessageBox.ButtonRole.NoRole); box.setDefaultButton(no); box.setEscapeButton(no); box.exec(); return box.clickedButton() is yes

class ManualPage(QWidget):
    def __init__(self, storage, go_home, mode="manual"):
        super().__init__(); self.mode=mode; self.storage=storage; self.optical_cache={}; self.config=ExamConfig(); self.key=['']*self.config.size; self.answers=['']*self.config.size; self.annul_originals={}
        self.key_source=''; self.document_ref=None; self.questionnaire_ref=None; self.template_id=None; self.stage=0; self.cursor=0; self.result=None; self._template_items=[]; self.persist_failed=False; self.attempt_id=None; self.saved_snapshot=None; self.form_override=None; self.expected_counts=None; self._updating_form=False; self.performed_on=None
        self.root=QVBoxLayout(self); self.root.setContentsMargins(0,0,0,0); self.root.setSpacing(10)
        top=QHBoxLayout(); top.addWidget(btn('‹  Volver al inicio',go_home)); top.addWidget(btn('Guardar progreso',self.save_progress,'primary')); top.addStretch(); self.root.addLayout(top)
        self.root.addWidget(label('Corrector automático' if mode=='automatic' else 'Corrector manual','heading'))
        self.steps=QHBoxLayout(); self.step_labels=[]
        # Preserve persistent stage IDs (0 config, 1 key, 2 answers, 3 result) for old attempts.
        self.step_labels=[None]*5
        for i,s in ((0,'1 · Configuración'),(4,'2 · Enunciados'),(1,'3 · Soluciones'),(2,'4 · Respuestas'),(3,'5 · Resultado')):
            x=btn(s,lambda checked=False,j=i:self.navigate(j),'manualStep'); x.setAccessibleName(s); self.steps.addWidget(x,1); self.step_labels[i]=x
        self.root.addLayout(self.steps)
        self.notice=label('','muted',True); self.root.addWidget(self.notice)
        self.content=QWidget(); self.body=QVBoxLayout(self.content); self.body.setContentsMargins(0,0,0,0); self.body.setSpacing(10); self.root.addWidget(self.content); self.root.addStretch()
        self.render()

    def restore(self,d):
        c=ExamConfig(**d['config']); k=list(d['key']); a=list(d['answers']); stage=d.get('stage',0); cursor=d.get('cursor',0)
        if len(k)!=c.size or len(a)!=c.size or any(v not in (*c.letters,'X','') for v in k) or any(v not in (*c.letters,'-','X','') for v in a): raise ValueError('Borrador no válido')
        cache={}
        if self.mode=='automatic' and d.get('optical_pages'):
            from .optical_archive import unpack
            for slot,ref in d['optical_pages'].items():
                i=int(slot)
                if not 0<=i<100: raise ValueError('Página guardada no válida.')
                record=self.storage.load_optical_page(ref); original,aligned,marks=unpack(record,i)
                for kind,val in (('images',original),('aligned',aligned),('marks',marks),('records',record)):
                    cache.setdefault(kind,{})[i]=val
        if self.mode=='automatic' and d.get('response_documents'):
            cache['text_documents']={str(i):ref for i,ref in d['response_documents'].items() if str(i).isdigit() and 0<=int(i)<c.size and isinstance(ref,str)}
        self.optical_cache.clear(); self.optical_cache.update(cache); self.template_id=d.get('template_id'); self.template_id=self.template_id if any(i==self.template_id for i,_,_ in self.storage.templates()) else None; self.document_ref=d.get('document_ref'); self.questionnaire_ref=d.get('questionnaire_ref')
        self.performed_on=performed_value(d)
        self.expected_counts=tuple(d['expected_counts']) if d.get('expected_counts') else None
        self.config=c; self.key=k; self.answers=a; self.annul_originals={str(i):v for i in range(c.size) if a[i]=='X' and (v:=d.get('annul_originals',{}).get(str(i))) in (*c.letters,'-','')}; self.key_source=d.get('key_source') or ('Solución anterior' if all(k) else ''); self.stage=stage if stage in (0,1,2,3,4) else 0; self.cursor=max(0,min(int(cursor),c.size-1)); self.result=None
        self.attempt_id=d.get('attempt_id'); self.saved_snapshot=self.storage.load_attempt(self.attempt_id) if self.attempt_id is not None else None
        self.form_override=d.get('form') if self.stage==0 else None
        if self.form_override is not None:
            self.form_override=dict(self.form_override,options=c.options)
            if self.form_override==dict(asdict(c),questions=(self.expected_counts or (c.questions,c.reserves))[0],reserves=(self.expected_counts or (c.questions,c.reserves))[1]): self.form_override=None
        if self.stage in (2,3) and (not self.key_source or '' in self.key): self.stage=1
        if self.stage==3 and '' in self.answers: self.stage=2
        if (self.stage==3 or d.get('corrected')) and self.key_source and all(k) and all(a): self.result=evaluate(c,k,a)

    def form_data(self):
        return {'name':self.name.text(),'questions':self.question_count.value(),'reserves':self.reserve_count.value(),'options':self.config.options,'penalty':self.penalty.currentText(),'maximum':self.maximum.text(),'floor_zero':self.floor.isChecked()}

    def payload(self,read_form=False):
        d={'mode':self.mode,'config':asdict(self.config),'key':list(self.key),'answers':list(self.answers),'stage':self.stage,'cursor':self.cursor,'key_source':self.key_source,'attempt_id':self.attempt_id,'corrected':self.result is not None}
        if self.performed_on: d['performed_on']=self.performed_on
        if self.annul_originals: d['annul_originals']=dict(self.annul_originals)
        if self.expected_counts is not None: d['expected_counts']=list(self.expected_counts)
        if self.template_id is not None: d['template_id']=self.template_id
        if self.document_ref is not None: d['document_ref']=self.document_ref
        if self.questionnaire_ref is not None: d['questionnaire_ref']=self.questionnaire_ref
        if self.optical_cache.get('text_documents'): d['response_documents']=dict(self.optical_cache['text_documents'])
        if self.optical_cache.get('records'): d['optical_pages']={str(i):r[0] for i,r in self.optical_cache['records'].items()}
        form=self.form_data() if read_form and self.stage==0 and hasattr(self,'name') else self.form_override if self.stage==0 else None
        if form is not None and form!=dict(d['config'],questions=(self.expected_counts or (self.config.questions,self.config.reserves))[0],reserves=(self.expected_counts or (self.config.questions,self.config.reserves))[1]): d['form']=dict(form)
        return d

    @staticmethod
    def comparable(d):
        if not d: return None
        return {**{k:d.get(k) for k in ('config','key','answers','key_source','form','document_ref','template_id','expected_counts','questionnaire_ref','performed_on')},'optical_pages':d.get('optical_pages',{}),'annul_originals':d.get('annul_originals',{}),'response_documents':d.get('response_documents',{}),'corrected':bool(d.get('corrected',d.get('stage')==3))}

    def active(self):
        d=self.payload(True)
        return self.performed_on is not None or self.attempt_id is not None or self.questionnaire_ref is not None or any(self.key) or any(self.answers) or self.config!=ExamConfig() or (self.expected_counts is not None and self.expected_counts!=(ExamConfig().questions,ExamConfig().reserves)) or bool(d.get('form'))

    def dirty(self):
        return self.active() and self.comparable(self.payload(True))!=self.comparable(self.saved_snapshot)

    def commit_form(self):
        """Apply valid form values without disturbing the imported exam structure."""
        if self.stage!=0 or not hasattr(self,'name'): return
        f=self.form_data()
        self.performed_on=self.exam_date.date().toString(Qt.DateFormat.ISODate) if self.date_enabled.isChecked() else None
        c=replace(self.config,name=f['name'].strip(),penalty=f['penalty'].strip().replace(',','.'),maximum=f['maximum'].strip().replace(',','.'),floor_zero=f['floor_zero'])
        counts=(f['questions'],f['reserves'])
        if self.result is not None:
            self.result=evaluate(c,self.key,self.answers)
        self.config=c; self.expected_counts=counts; self.form_override=None

    def form_changed(self,*_):
        if not self._updating_form and self.stage==0: self.persist(True)

    def persist(self,read_form=False):
        if self._updating_form: return True
        try:
            if read_form: self.commit_form()
            if not self.active(): return True
            d=self.payload(False)
            if d!=self.saved_snapshot:
                self.attempt_id=self.storage.save_attempt(d,self.attempt_id,self.optical_cache.get('records',{}).values())
                self.saved_snapshot=dict(d,attempt_id=self.attempt_id)
            self.persist_failed=False; self.notice.setText('Progreso guardado automáticamente.')
            return True
        except Exception as e:
            self.persist_failed=True; self.notice.setText('Cambios pendientes de guardar: '+str(e)); return False

    def save_progress(self, *_):
        if not self.active():
            QMessageBox.information(self,'Guardar progreso','Configura un simulacro antes de guardarlo.'); return False
        if not self.persist(True):
            QMessageBox.warning(self,'No se pudo guardar',self.notice.text()); return False
        return True

    def allow_leave(self):
        if self.active() and not self.persist(True):
            QMessageBox.warning(self,'No se pudo guardar',self.notice.text()+'\nCorrige el problema antes de salir.')
            return False
        return self.start_new()

    def allow_enter(self):
        # Recover an older unarchived draft or the last interrupted session.
        try:
            draft=self.storage.load_draft(self.mode)
            if draft:
                aid=draft.get('attempt_id')
                archived=self.storage.load_attempt(aid) if aid is not None else None
                if draft!=archived:
                    self.restore(draft); self.render()
                    self.persist(True)  # allow correction of a recoverable invalid form
                    return True
        except Exception as e:
            QMessageBox.warning(self,'No se pudo recuperar el progreso',str(e)); return False
        return self.start_new()

    def start_new(self):
        try: self.storage.clear_draft(self.mode)
        except Exception as e: QMessageBox.warning(self,'No se pudo iniciar',str(e)); return False
        self.reset_state(); return True

    def reset_state(self):
        # In-memory reset only: caller handles database changes atomically.
        self.optical_cache.clear(); self.config=ExamConfig(); self.key=['']*self.config.size; self.answers=['']*self.config.size; self.annul_originals={}; self.key_source=''; self.document_ref=None; self.questionnaire_ref=None; self.template_id=None; self.result=None; self.stage=0; self.cursor=0; self.attempt_id=None; self.saved_snapshot=None; self.form_override=None; self.expected_counts=None; self.persist_failed=False; self.performed_on=None; self.notice.setText(''); self.render()

    def open_saved(self,attempt_id):
        if self.active() and not self.persist(True): return False
        try:
            d=self.storage.load_attempt(attempt_id)
            if not d: raise ValueError('Simulacro no encontrado.')
            self.restore(d); self.storage.save_draft(d,self.mode); self.render(); self.notice.setText('Simulacro guardado recuperado.'); return True
        except Exception as e: QMessageBox.warning(self,'No se pudo abrir',str(e)); return False

    def render(self):
        connection=getattr(self.window(),'mobile_connection',None)
        if connection: connection.invalidate()
        # Disable shortcuts immediately, including until deleteLater is processed.
        for sc in getattr(self,'shortcuts',[]): sc.setEnabled(False); sc.deleteLater()
        self.shortcuts=[]
        while self.body.count():
            it=self.body.takeAt(0); w=it.widget()
            if w: w.hide(); w.deleteLater()
        for i,x in enumerate(self.step_labels):
            x.setProperty('active',i==self.stage); x.setToolTip('Paso actual' if i==self.stage else 'Ir a '+x.text()); x.style().unpolish(x); x.style().polish(x)
        (self.show_config,self.show_key,self.show_answers,self.show_result,self.show_questions)[self.stage]()

    def move_stage(self,stage):
        self.stage=stage; self.cursor=0; self.form_override=None; self.render(); self.persist()

    def navigate(self,target):
        if target==self.stage: return
        if self.stage==0:
            self.apply_config(target=target)
            return
        self.open_stage(target)

    def open_stage(self,target):
        if target in (2,3) and (not self.key_source or '' in self.key):
            self.move_stage(1)
            self.complete_key()
            return
        if target==3:
            if not self.check_counts(): return
            candidate=list(self.answers); confirmed_reserves=False
            if '' not in candidate[:self.config.questions] and '' in candidate[self.config.questions:]:
                from .grading import missing_reserves_message
                message=missing_reserves_message(self.config,self.key,candidate)
                if not confirm(self,'Reservas pendientes',message+('\nComprueba también las marcas azules y la alineación.' if self.mode=='automatic' else '')): return
                candidate=[v or '-' for v in candidate]; confirmed_reserves=True
            if '' in candidate:
                self.move_stage(2)
                self.notice.setText('Hay preguntas ordinarias pendientes. Revisa las lecturas o carga las hojas que falten.' if self.mode=='automatic' else 'Completa las respuestas o pulsa Corregir examen para confirmar las pendientes como blancas.')
                return
            if self.mode=='automatic' and self.result is None and not confirmed_reserves and not confirm(self,'Confirmar lectura','Comprueba que la hoja estaba marcada en azul y que la alineación y las respuestas propuestas son correctas. ¿Calcular la nota?'): return
            try: result=evaluate(self.config,self.key,candidate)
            except ValueError as e:
                QMessageBox.warning(self,'No se pudo corregir',str(e)); return
            self.answers[:]=candidate; self.result=result
        self.move_stage(target)

    def check_counts(self):
        actual=(self.config.questions,self.config.reserves)
        if self.expected_counts is None or self.expected_counts==actual: return True
        q,r=self.expected_counts
        if not confirm(self,'Número de preguntas',f'Configuración: {q} ordinarias y {r} reservas.\nSolucionario: {actual[0]} ordinarias y {actual[1]} reservas.\n¿Corregir usando las cantidades del solucionario? Si no, vuelve a Configuración o importa el solucionario correcto.'): return False
        self.expected_counts=actual
        return True

    def key_summary_text(self):
        active=next((name for tid,name,_ in self._template_items if tid==self.template_id),None)
        return (f'Solución activa: {active} · ' if active else '')+f'Solucionario: {self.config.questions} preguntas · {self.config.reserves} reservas · {self.config.options} opciones'

    def show_config(self):
        p=panel(self.body); p.addWidget(label('Datos del examen','tileTitle'))
        p.addWidget(label('Nombre del simulacro')); self.name=QLineEdit(); self.name.setMaxLength(2147483647); self.name.setText(self.config.name); p.addWidget(self.name)
        date_row=QHBoxLayout(); self.date_enabled=QCheckBox('Fecha de realización'); self.date_enabled.setChecked(bool(self.performed_on))
        self.exam_date=QDateEdit(); self.exam_date.setCalendarPopup(True); self.exam_date.setDisplayFormat('dd/MM/yyyy'); self.exam_date.setMinimumDate(QDate(1900,1,1)); self.exam_date.setMaximumDate(QDate.currentDate())
        self.exam_date.setDate(QDate.fromString(self.performed_on,Qt.DateFormat.ISODate) if self.performed_on else QDate.currentDate()); self.exam_date.setEnabled(self.date_enabled.isChecked())
        date_row.addWidget(self.date_enabled); date_row.addWidget(self.exam_date); date_row.addStretch(); p.addLayout(date_row)
        self.date_enabled.toggled.connect(self.exam_date.setEnabled); self.date_enabled.toggled.connect(self.form_changed); self.exam_date.dateChanged.connect(self.form_changed)
        grid=QGridLayout(); grid.setHorizontalSpacing(18); grid.setVerticalSpacing(7)
        self.penalty=SafeComboBox(); self.penalty.setEditable(True)
        self.penalty.addItems(['0','1/4','1/3','1/2','1']); self.penalty.setCurrentText(self.config.penalty)
        self.maximum=QLineEdit(self.config.maximum); self.maximum.setMaxLength(24)
        self.question_count=SafeSpinBox(); self.question_count.setRange(1,500); self.reserve_count=SafeSpinBox(); self.reserve_count.setRange(0,100)
        q,r=self.expected_counts or (self.config.questions,self.config.reserves); self.question_count.setValue(q); self.reserve_count.setValue(r)
        for i,(title,widget) in enumerate((('Preguntas ordinarias',self.question_count),('Preguntas de reserva',self.reserve_count),('Penalización por error',self.penalty),('Nota máxima',self.maximum))):
            col=i%2; row=(i//2)*2; grid.addWidget(label(title),row,col); grid.addWidget(widget,row+1,col)
        grid.setColumnStretch(0,1); grid.setColumnStretch(1,1); p.addLayout(grid)
        self.floor=QCheckBox('Limitar la nota mínima a 0'); self.floor.setChecked(self.config.floor_zero); p.addWidget(self.floor)
        if self.form_override:
            f=self.form_override; self.name.setText(f['name']); self.penalty.setCurrentText(f['penalty']); self.maximum.setText(f['maximum']); self.floor.setChecked(f['floor_zero']); self.question_count.setValue(f.get('questions',q)); self.reserve_count.setValue(f.get('reserves',r))
        self.key_summary=label(self.key_summary_text(),'tileTitle',True); p.addWidget(self.key_summary); self.key_summary.setVisible(bool(self.key_source))
        t=panel(self.body); t.addWidget(label('Soluciones guardadas','tileTitle')); self.templates_combo=SafeComboBox(); self.templates_combo.setSizeAdjustPolicy(SafeComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon); self.templates_combo.setMinimumContentsLength(12); search_row=QHBoxLayout(); search_row.addWidget(self.templates_combo,3); self.template_search=QLineEdit(); self.template_search.setPlaceholderText('Buscar solución…'); self.template_search.setClearButtonEnabled(True); search_row.addWidget(self.template_search,2); search_row.addWidget(label('Ordenar por')); self.template_sort=order_combo(getattr(self,'template_order','new'),changed=self.reorder_templates); search_row.addWidget(self.template_sort); t.addLayout(search_row); self.template_suggestions=QStringListModel(self.template_search); self.template_completer=QCompleter(self.template_suggestions,self.template_search); self.template_completer.setCompletionMode(QCompleter.CompletionMode.UnfilteredPopupCompletion); self.template_completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive); self.template_completer.setMaxVisibleItems(8); self.template_completer.setWidget(self.template_search); popup=self.template_completer.popup(); popup.setObjectName('templateSuggestions'); popup.setMouseTracking(True); popup.viewport().setMouseTracking(True); popup.setAlternatingRowColors(True); popup.setTextElideMode(Qt.TextElideMode.ElideRight); popup.setStyleSheet("QAbstractItemView#templateSuggestions { background: #fffafd; alternate-background-color: #faedf4; color: #75405B; border: 1px solid #dfb9cc; border-radius: 8px; padding: 4px; outline: 0; selection-background-color: #a55379; selection-color: white; } QAbstractItemView#templateSuggestions::item { padding: 8px 10px; min-height: 26px; border-bottom: 1px solid #efd5e2; } QAbstractItemView#templateSuggestions::item:hover { background: #f1d0df; color: #75405B; } QAbstractItemView#templateSuggestions::item:selected { background: #a55379; color: white; }"); popup.viewport().setCursor(Qt.CursorShape.PointingHandCursor); self.template_completer.activated[str].connect(self.pick_template_suggestion); self.template_search.textChanged.connect(self.filter_templates); self.template_search.textEdited.connect(self.show_template_suggestions); self.template_search.returnPressed.connect(self.search_template_enter)
        row=QHBoxLayout(); row.addWidget(btn('Consultar solución',self.view_template)); row.addWidget(btn('Eliminar solución',self.remove_template)); row.addWidget(btn('Quitar solución',self.clear_template)); row.addStretch(); t.addLayout(row); self.refresh_templates(); self.templates_combo.activated.connect(self.template_selected)
        for signal in (self.name.textChanged,self.penalty.currentTextChanged,self.maximum.textChanged,self.floor.toggled,self.question_count.valueChanged,self.reserve_count.valueChanged): signal.connect(self.form_changed)
        p2=panel(self.body,12); row=QHBoxLayout(); row.addWidget(btn('Nuevo / limpiar borrador',self.reset)); row.addStretch(); p2.addLayout(row); p2.addWidget(btn('Continuar a enunciados  ›',lambda:self.apply_config(target=4),'primary'))

    def refresh_templates(self):
        try: self._template_items=[(r['id'],r['name'],r['payload']) for r in self.storage.library_entries(self.template_sort.currentData())]
        except Exception as e: self.notice.setText('No se pudieron cargar las soluciones: '+str(e)); self._template_items=[]
        self.filter_templates(preferred=self.template_id)
        self.key_summary.setText(self.key_summary_text())

    def reorder_templates(self,*_):
        self.template_order=self.template_sort.currentData()
        self.refresh_templates()

    def filter_templates(self,*_,preferred=None):
        import unicodedata
        def normal(s): return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if not unicodedata.combining(c))
        query=normal(self.template_search.text()).split(); selected=preferred if preferred is not None else (self.templates_combo.currentData() or self.template_id)
        previous=self.templates_combo.blockSignals(True)
        try:
            self.templates_combo.clear(); self.templates_combo.addItem('Selecciona una solución',None)
            for i,name,d in self._template_items:
                if all(t in normal(name) for t in query): self.templates_combo.addItem(name,i)
            idx=self.templates_combo.findData(selected)
            self.templates_combo.setCurrentIndex(max(0,idx))
            self.templates_combo.setToolTip(f'{self.templates_combo.count()-1} soluciones encontradas')
        finally: self.templates_combo.blockSignals(previous)
        self.update_template_action()
        matches=[(self.templates_combo.itemText(j),self.templates_combo.itemData(j)) for j in range(1,self.templates_combo.count())]
        from collections import Counter
        counts=Counter(n for n,_ in matches); self._suggested_templates={(n if counts[n]==1 else f"{n} · #{tid}"):tid for n,tid in matches}; self.template_suggestions.setStringList(list(self._suggested_templates))

    def show_template_suggestions(self,text):
        if text.strip() and self._suggested_templates:
            self.template_completer.setCompletionPrefix(''); self.template_completer.complete()
        else: self.template_completer.popup().hide()

    def pick_template_suggestion(self,text):
        tid=self._suggested_templates.get(text)
        if tid is None: return
        self.template_search.blockSignals(True); self.template_search.clear(); self.template_search.blockSignals(False)
        self.filter_templates(preferred=tid); self.template_completer.popup().hide(); self.template_selected()

    def search_template_enter(self):
        if self.templates_combo.count()==2:
            self.templates_combo.setCurrentIndex(1); self.template_selected()
        elif self.templates_combo.count()>2: self.templates_combo.showPopup()

    def update_template_action(self):
        # The combo is a selector, not a pending action. Keep the loaded identity explicit.
        active=next((name for tid,name,_ in self._template_items if tid==self.template_id),None)
        self.templates_combo.setToolTip('Solución activa: '+active if active else 'Selecciona una solución guardada')

    def template_selected(self,*_):
        tid=self.templates_combo.currentData()
        if tid is not None and tid!=self.template_id:
            if not self.load_template():
                self.templates_combo.setCurrentIndex(max(0,self.templates_combo.findData(self.template_id)))
        elif tid is None and self.template_id is not None:
            self.templates_combo.setCurrentIndex(max(0,self.templates_combo.findData(self.template_id)))
        self.update_template_action()

    def view_template(self):
        tid=self.templates_combo.currentData()
        if tid is None:
            QMessageBox.information(self,'Soluciones guardadas','Selecciona primero una solución.'); return
        from .library_ui import consult_template
        try:
            name,d=next((n,p) for i,n,p in self._template_items if i==tid)
            consult_template(self,self.storage,name,d)
        except Exception as e: QMessageBox.warning(self,'Solución no válida',str(e))

    def load_template(self):
        tid=self.templates_combo.currentData()
        if tid is None: return False
        if tid==self.template_id: return True
        try:
            d=next(p for i,n,p in self._template_items if i==tid); c=ExamConfig(**d['config']); k=list(d['key'])
            evaluate(c,k,['-']*c.size)
        except Exception as e: QMessageBox.warning(self,'Solución no válida',str(e)); return False
        # Keep the attempt, its own name, enunciados, photographs and answers.
        # Map by printed question number (ordinary/reserve), not by array offset.
        old=self.config
        old_values={old.number(i):(v,self.annul_originals.get(str(i)),self.optical_cache.get('text_documents',{}).get(str(i))) for i,v in enumerate(self.answers)}
        numbers={c.number(i) for i in range(c.size)}
        valid=(*c.letters,'-','X','')
        lost=[n for n,(v,original,_) in old_values.items() if v and (n not in numbers or v not in valid or (original is not None and original not in valid))]
        if lost and not confirm(self,'Cambiar solución',f'La nueva solución no admite {len(lost)} respuestas u originales de preguntas anuladas. Se conservarán todas las compatibles. ¿Continuar?'): return False
        try: self.commit_form()
        except ValueError as e: self.notice.setText(str(e)); return False
        old=self.config
        previous_name=next((p['config']['name'] for i,_,p in self._template_items if i==self.template_id),None)
        custom=old.name not in (ExamConfig().name,previous_name)
        name=old.name if custom else c.name
        # The user's scoring configuration is independent of the chosen key.
        # On the first selection preserve the saved solution's scoring defaults,
        # unless the user already changed those fields. Switching a loaded
        # solution must preserve the current exam's scoring settings.
        default=ExamConfig()
        scoring={k:getattr(old,k) for k in ('penalty','maximum','floor_zero') if self.key_source or getattr(old,k)!=getattr(default,k)}
        c=replace(c,name=name,**scoring)
        was_corrected=self.result is not None
        answers=[]; originals={}; documents={}
        for i in range(c.size):
            v,original,doc=old_values.get(c.number(i),('',None,None))
            answers.append(v if v in valid else '')
            if v=='X' and original is not None and original in valid: originals[str(i)]=original
            if doc and answers[-1]: documents[str(i)]=doc
        self.template_id=tid; self.document_ref=d.get('document_ref'); self.config=c; self.key=k; self.key_source=d.get('key_source') or 'Solución guardada'; self.answers=answers; self.annul_originals=originals
        if documents: self.optical_cache['text_documents']=documents
        else: self.optical_cache.pop('text_documents',None)
        self.result=evaluate(c,k,answers) if was_corrected and all(answers) else None
        self.cursor=0; self.form_override=None; self.expected_counts=(c.questions,c.reserves)
        self._updating_form=True
        try:
            self.question_count.setValue(c.questions); self.reserve_count.setValue(c.reserves)
            self.name.setText(c.name); self.penalty.setCurrentText(c.penalty); self.maximum.setText(c.maximum); self.floor.setChecked(c.floor_zero)
        finally: self._updating_form=False
        self.key_summary.setText(self.key_summary_text()); self.key_summary.show()
        self.persist(True)
        self.update_template_action(); return True

    def clear_template(self):
        if self.template_id is None and not self.key_source:
            self.templates_combo.setCurrentIndex(0); self.update_template_action(); return True
        if not confirm(self,'Quitar solución','Se quitará el solucionario de este simulacro. Se conservarán el nombre, las respuestas, las imágenes y los enunciados. ¿Continuar?'):
            self.templates_combo.setCurrentIndex(max(0,self.templates_combo.findData(self.template_id)))
            return False
        self.key=['']*self.config.size
        self.key_source=''; self.document_ref=None; self.template_id=None; self.result=None
        self.templates_combo.setCurrentIndex(0); self.update_template_action(); self.key_summary.hide()
        return self.persist(True)

    def remove_template(self):
        tid=self.templates_combo.currentData()
        if tid is None: return
        from .template_ui import delete_named_template
        try:
            active=self.template_id==tid or self.attempt_id in {i for i,_ in self.storage.template_attempts(tid)}
            if delete_named_template(self,self.storage,tid,active):
                if active: self.reset_state()
                else: self.refresh_templates()
        except Exception as e: QMessageBox.warning(self,'No se pudo eliminar',str(e))

    def reset(self):
        if not confirm(self,'Nuevo simulacro','Se iniciará un simulacro nuevo. El progreso actual, las soluciones y los simulacros guardados se conservarán. ¿Continuar?'): return
        if self.active() and not self.persist(True): return
        self.start_new()

    def apply_config(self,checked=False,*,target=1):
        try: self.commit_form()
        except ValueError as e: QMessageBox.warning(self,'Revisa la configuración',str(e)); return
        if not self.persist(): return
        self.open_stage(target)

    def show_questions(self):
        from .questionnaire_ui import build_stage
        build_stage(self)

    def import_questions(self):
        from .questionnaires import EXTENSIONS
        dialog=ImportDialog(self,EXTENSIONS); dialog.destination_label='Enunciados · '+self.config.name
        if dialog.exec()==QDialog.DialogCode.Accepted: self.receive_mobile_questions(dialog.items)

    def receive_mobile_questions(self,items):
        from .questionnaire_ui import import_one
        from .questionnaires import QuestionnaireLibrary
        if len(items)!=1:
            QMessageBox.warning(self,'Enunciados','Selecciona un documento por simulacro.'); return
        if self.questionnaire_ref and not confirm(self,'Sustituir enunciados','Ya hay un documento de preguntas. ¿Sustituirlo? Las soluciones, respuestas y nota se conservarán.'): return
        try:
            ref=import_one(self,QuestionnaireLibrary(self.storage),*items[0])
            if ref: self.questionnaire_ref=ref; self.render(); self.persist()
        except Exception as e: QMessageBox.warning(self,'No se pudo importar',str(e))

    def attach_questionnaire(self,ref):
        if not ref or ref==self.questionnaire_ref: return
        if self.questionnaire_ref and not confirm(self,'Sustituir enunciados','¿Sustituir el documento de preguntas? Las soluciones y respuestas no cambian.'): return
        from .questionnaires import QuestionnaireLibrary
        try: QuestionnaireLibrary(self.storage).load(ref)
        except Exception as e: QMessageBox.warning(self,'Enunciados',str(e)); return
        self.questionnaire_ref=ref; self.render(); self.persist()

    def edit_questions(self):
        from .questionnaires import QuestionnaireLibrary
        from .questionnaire_ui import QuestionnaireReview
        try:
            lib=QuestionnaireLibrary(self.storage); name,data,q,w=lib.load(self.questionnaire_ref)
            dialog=QuestionnaireReview(self,name,data,q,w,True)
            if dialog.exec()==QDialog.DialogCode.Accepted:
                self.questionnaire_ref=lib.archive(name,data,dialog.questions,w); self.render(); self.persist()
        except Exception as e: QMessageBox.warning(self,'Enunciados',str(e))

    def remove_questions(self):
        if self.questionnaire_ref and confirm(self,'Quitar enunciados','¿Quitar los enunciados de este simulacro? Las soluciones, respuestas y nota se conservan.'):
            self.questionnaire_ref=None; self.render(); self.persist()

    def show_key(self):
        p=panel(self.body); p.addWidget(label('Soluciones correctas','tileTitle'))
        p.addWidget(btn('Importar documento de soluciones',self.import_key,'primary'))
        if not self.key_source: p.addWidget(btn('‹ Enunciados',lambda:self.move_stage(4)))
        if self.questionnaire_ref and self.key_source:
            from .questionnaire_ui import load_questions
            questions=load_questions(self.storage,self.questionnaire_ref)
            expected={self.config.number(i) for i in range(self.config.size)}
            missing=expected-set(questions); extra=set(questions)-expected
            if missing or extra: p.addWidget(label(f'Enunciados y solucionario: {len(missing)} preguntas sin enunciado y {len(extra)} adicionales. La nota utiliza el solucionario.','muted',True))
        if self.key_source:
            p.addWidget(label('Origen: '+self.key_source,'muted',True))
            actions=QHBoxLayout()
            if self.document_ref: actions.addWidget(btn('Consultar documento original',self.view_original,'softAction'))
            actions.addWidget(btn('Guardar solución',self.save_template,'softAction')); actions.addStretch(); p.addLayout(actions)
            self.show_entry(True)
    def view_original(self):
        if self.document_ref:
            from .library_ui import consult_document
            consult_document(self,self.storage,self.document_ref)

    def import_key(self):
        dialog=ImportDialog(self,KEY_EXTENSIONS)
        if dialog.exec()!=QDialog.DialogCode.Accepted or not dialog.item: return
        self.receive_mobile_key([dialog.item])

    def receive_mobile_key(self,items):
        if len(items)!=1: return
        name,data=items[0]
        if self.key_source and not confirm(self,'Sustituir solucionario','Ya hay un solucionario cargado. Se sobreescribirá si confirmas la importación. ¿Seguro que quieres continuar?'): return
        try: imported=extract_key(data,name)
        except Exception as e:
            QMessageBox.warning(self,'No se pudo leer el solucionario',str(e)); return
        self.review_import(imported,name,data)
    def review_import(self,imported,name,data=None):
        from .template_ui import review_key,confirm_crossed_key
        imported=confirm_crossed_key(self,imported)
        if imported is None: return
        expected=self.expected_counts or (self.config.questions,self.config.reserves)
        if expected[1] and not imported.reserves and len(imported.ordinary)==sum(expected):
            if confirm(self,'Numeración de reservas',f'El documento tiene {sum(expected)} soluciones consecutivas. ¿Separar las últimas {expected[1]} como reservas?'):
                from .answer_import import ImportedKey
                imported=ImportedKey(imported.ordinary[:expected[0]],imported.ordinary[expected[0]:],method=imported.method)
        options=review_key(self,imported,name,self.config.options)
        if options is None: return
        c=replace(self.config,questions=len(imported.ordinary),reserves=len(imported.reserves),options=options)
        expected=self.expected_counts or (self.config.questions,self.config.reserves)
        if expected!=(c.questions,c.reserves):
            q,r=expected
            if not confirm(self,'Revisar cantidades',f'Configuración: {q} preguntas y {r} reservas. Solucionario: {c.questions} preguntas y {c.reserves} reservas. ¿Importar igualmente?'): return
        valid=(*c.letters,'-','X','')
        numbers={c.number(i) for i in range(c.size)}
        lost=[self.config.number(i) for i,v in enumerate(self.answers) if v and (self.config.number(i) not in numbers or v not in valid or self.annul_originals.get(str(i),'') not in valid)]
        if lost and not confirm(self,'Sustituir solucionario',f'La nueva solución no admite {len(lost)} respuestas u originales de preguntas anuladas. Se conservarán todas las compatibles. ¿Continuar?'): return
        try: ref=self.storage.archive_solution_document(name,data) if data is not None else None
        except Exception as e: QMessageBox.warning(self,'No se pudo conservar el documento',str(e)); return
        self.expected_counts=expected
        self.install_key(imported,name,c.options,document_ref=ref,preserve_expected=True)
    def install_key(self,imported,name,options,document_ref=None,preserve_expected=False):
        # Internal operation, after preview/confirmation. Preserve compatible
        # answers and their attachments by ordinary/reserve number.
        old=self.config
        c=replace(old,questions=len(imported.ordinary),reserves=len(imported.reserves),options=options)
        values={old.number(i):(v,self.annul_originals.get(str(i)),self.optical_cache.get('text_documents',{}).get(str(i))) for i,v in enumerate(self.answers)}
        valid=(*c.letters,'-','X','')
        answers=[]; originals={}; documents={}
        for i in range(c.size):
            v,original,doc=values.get(c.number(i),('',None,None))
            answers.append(v if v in valid else '')
            if v=='X' and original is not None and original in valid: originals[str(i)]=original
            if doc and answers[-1]: documents[str(i)]=doc
        self.answers=answers; self.annul_originals=originals
        if documents: self.optical_cache['text_documents']=documents
        else: self.optical_cache.pop('text_documents',None)
        if not preserve_expected: self.expected_counts=(c.questions,c.reserves)
        was_corrected=self.result is not None
        self.template_id=None; self.document_ref=document_ref; self.config=c; self.key=list(imported.key); self.key_source=name
        self.result=evaluate(c,self.key,answers) if was_corrected and all(answers) else None
        self.move_stage(1)
    def show_answers(self):
        if self.mode=='manual': self.show_entry(False); return
        from .omr_ui import OpticalPage
        self.reader=OpticalPage(self.config,self.answers,self.optical_cache,self.optical_changed,self.annul_originals,self.storage)
        self.body.addWidget(self.reader)
        bar=QWidget(); actions=QHBoxLayout(bar); actions.setContentsMargins(0,4,0,0); actions.setSpacing(14); actions.addStretch()
        from .omr_ui import compact_btn
        manage=QVBoxLayout(); manage.setSpacing(5)
        reset=compact_btn('Reiniciar lectura',self.reader.reset); reset.setFixedWidth(174); manage.addWidget(reset)
        delete=compact_btn('Eliminar página',lambda:None); delete.setFixedWidth(174); menu=QMenu(delete)
        menu.setStyleSheet('QMenu {background:#FFFFFF;border:1px solid #E8CEDB;padding:5px;border-radius:7px;} QMenu::item {padding:8px 16px;} QMenu::item:selected {background:#F4D6E3;color:#75405B;}')
        for kind,name in enumerate(('Preguntas ordinarias','Reservas')):
            item=menu.addAction(name); item.triggered.connect(lambda checked=False,k=kind:self.reader.delete_page(k))
        delete.setMenu(menu); manage.addWidget(delete); actions.addLayout(manage)
        correct=compact_btn('Corregir examen',self.correct_optical,True); correct.setFixedWidth(174); actions.addWidget(correct,0,ALIGN.AlignVCenter); actions.addStretch(); self.body.addWidget(bar)
    def correct_optical(self): self.open_stage(3)
    def optical_changed(self):
        self.result=evaluate(self.config,self.key,self.answers) if self.result is not None and all(self.key) and all(self.answers) else None; self.persist()

    def show_entry(self,is_key):
        self.is_key=is_key; self.values=self.key if is_key else self.answers
        p=panel(self.body); p.addWidget(label(self.config.name,'tileTitle',True))
        self.progress=label('','tileTitle'); p.addWidget(self.progress)
        nav=QHBoxLayout(); nav.addWidget(btn('‹ Anterior',lambda:self.change_page(-1))); self.range_label=label(''); nav.addWidget(self.range_label,1); nav.addWidget(btn('Siguiente ›',lambda:self.change_page(1))); p.addLayout(nav)
        self.entries=QWidget(); self.entries_grid=QGridLayout(self.entries); self.entries_grid.setContentsMargins(0,0,0,0); self.entries_grid.setHorizontalSpacing(10); self.entries_grid.setVerticalSpacing(5); p.addWidget(self.entries)
        self.grid_rows=[]
        # Two columns of eight rows; compact enough at common desktop resolutions.
        for i in range(16):
            holder=QWidget(); h=QHBoxLayout(holder); h.setContentsMargins(1,1,1,1); h.setSpacing(2)
            num=btn('',lambda checked=False,j=i:self.select_slot(j)); num.setObjectName('manualNumber'); num.setFixedWidth(42); h.addWidget(num)
            choices=[]
            for val in (*self.config.letters,*(['X'] if is_key else ['-','X'])):
                b=btn('—' if val=='-' else 'Anulada' if val=='X' and not is_key else val,lambda checked=False,j=i,v=val:self.choose_slot(j,v)); b.setObjectName('manualChoice'); b.setCheckable(True); b.setMinimumWidth(24); b.setToolTip('Anulada' if val=='X' else 'En blanco' if val=='-' else 'Opción '+val); h.addWidget(b,1); choices.append((val,b))
            clear=btn('×',lambda checked=False,j=i:self.clear_slot(j)); clear.setObjectName('manualClear'); clear.setFixedWidth(24); clear.setToolTip('Borrar (dejar pendiente)'); h.addWidget(clear)
            self.entries_grid.addWidget(holder,i%8,i//8); self.grid_rows.append((holder,num,choices,clear))
        self.entries_grid.setColumnStretch(0,1); self.entries_grid.setColumnStretch(1,1)
        row=QHBoxLayout(); row.addWidget(btn('‹ Enunciados' if is_key else '‹ Soluciones',lambda:self.move_stage(4 if is_key else 1))); row.addStretch()
        if not is_key: row.addWidget(btn('Pendientes → blanco',self.fill_blanks))
        p.addLayout(row); p.addWidget(btn('Continuar a respuestas ›' if is_key else 'Corregir examen',self.next_entry,'primary'))
        for char in (*self.config.letters,*(['X'] if is_key else ['-','X'])): self.shortcut(char,lambda v=char:self.choose(self.cursor,v))
        self.shortcut('Backspace',lambda:self.clear(self.cursor)); self.shortcut('Up',lambda:self.select(self.cursor-1)); self.shortcut('Down',lambda:self.select(self.cursor+1)); self.refresh_entries()

    def shortcut(self,key,fn):
        sc=QShortcut(QKeySequence(key),self); sc.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut); sc.activated.connect(fn); self.shortcuts.append(sc)

    def refresh_entries(self):
        start=(self.cursor//16)*16; end=min(start+16,self.config.size); count=sum(v!='' for v in self.values)
        self.progress.setText(f'{count} de {self.config.size} '+('soluciones registradas' if self.is_key else 'respuestas registradas')+f'  ·  {self.config.size-count} pendientes')
        self.range_label.setText(f'{self.config.number(start)} – {self.config.number(end-1)}  ·  Selección: {self.config.number(self.cursor)}')
        for j,(holder,num,choices,clear) in enumerate(self.grid_rows):
            i=start+j; holder.setVisible(i<end)
            if i>=end: continue
            num.setText(self.config.number(i)); num.setProperty('selected',i==self.cursor); num.setProperty('pending',self.values[i]==''); num.setToolTip('Pendiente de rellenar' if self.values[i]=='' else 'Respuesta registrada'); num.style().unpolish(num); num.style().polish(num)
            for value,b in choices: b.setChecked(self.values[i]==value)
            if not self.is_key and self.values[i]=='X' and str(i) in self.annul_originals:
                num.setToolTip('Anulada · respuesta original: '+(self.annul_originals[str(i)] or 'Pendiente')+' · pulsa Anulada otra vez para restaurarla')
            clear.setEnabled(bool(self.values[i]))
        # Set focus inside page when coming from a navigation button, enabling keyboard entry.
        focused=QApplication.focusWidget()
        if focused is None or not self.isAncestorOf(focused) or not focused.isVisible(): self.focus_entry()

    def focus_entry(self):
        if self.stage in (1,2) and not (self.stage==2 and self.mode=='automatic') and (self.stage==2 or self.key_source) and self.isVisible(): self.grid_rows[self.cursor%16][1].setFocus()

    def select(self,i): self.cursor=max(0,min(i,self.config.size-1)); self.persist(); self.refresh_entries()
    def select_slot(self,j): self.select((self.cursor//16)*16+j)
    def change_page(self,d):
        target=((self.cursor//16)+d)*16
        if 0<=target<self.config.size: self.select(target)
    def choose_slot(self,j,v): self.choose((self.cursor//16)*16+j,v)
    def clear_slot(self,j): self.clear((self.cursor//16)*16+j)
    def choose(self,i,v):
        if not 0<=i<self.config.size: return
        was_corrected=self.result is not None
        self.result=None
        if self.is_key: self.values[i]=v
        elif v=='X' and self.answers[i]=='X' and restore_answer(self.answers,self.annul_originals,i): pass
        else: change_answer(self.answers,self.annul_originals,i,v)
        if was_corrected and all(self.key) and all(self.answers): self.result=evaluate(self.config,self.key,self.answers)
        self.cursor=min(i+1,self.config.size-1); self.persist(); self.refresh_entries()
    def clear(self,i):
        if not 0<=i<self.config.size: return
        self.result=None
        if self.is_key: self.values[i]=''
        else: change_answer(self.answers,self.annul_originals,i,'')
        self.cursor=i; self.persist(); self.refresh_entries()
    def complete_key(self):
        if not self.key_source:
            self.notice.setText('Importa primero el documento de soluciones desde ordenador o móvil.'); return False
        if '' in self.key:
            QMessageBox.warning(self,'Soluciones pendientes','Completa todas las soluciones, incluidas las reservas configuradas, o marca X si están anuladas.'); self.select(self.key.index('')); return False
        return True
    def save_template(self):
        if not self.complete_key(): return
        from .template_ui import named_save
        try:
            payload={'config':asdict(self.config),'key':list(self.key),'key_source':self.key_source,'document_ref':self.document_ref}
            suggested=next((n for i,n,_ in self.storage.templates() if i==self.template_id),None) or (Path(self.key_source).stem if self.document_ref else self.config.name)
            tid=named_save(self,self.storage,payload,suggested)
            if tid is not None:
                self.template_id=tid; self.persist(); self.notice.setText('Solución guardada')
        except Exception as e: QMessageBox.warning(self,'No se pudo guardar',str(e))
    def fill_blanks(self):
        n=self.answers.count('')
        if n and confirm(self,'Respuestas pendientes',f'¿Marcar las {n} respuestas pendientes como en blanco?'):
            self.result=None; self.answers[:]=[v or '-' for v in self.answers]; self.persist(); self.refresh_entries()
    def next_entry(self):
        if self.is_key:
            if self.complete_key(): self.move_stage(2)
        else:
            if not self.check_counts(): return
            if '' in self.answers:
                n=self.answers.count('')
                if '' in self.answers[self.config.questions:]:
                    from .grading import missing_reserves_message
                    message=missing_reserves_message(self.config,self.key,self.answers)
                    ordinary=self.answers[:self.config.questions].count('')
                    if ordinary: message=f'Quedan {ordinary} ordinarias pendientes; se contarán como blancas. '+message
                else: message=f'Quedan {n} sin registrar. ¿Contarlas como respuestas en blanco?'
                if not confirm(self,'Respuestas pendientes',message): return
                self.answers[:]=[v or '-' for v in self.answers]
            try: self.result=evaluate(self.config,self.key,self.answers)
            except ValueError as e: QMessageBox.warning(self,'No se pudo corregir',str(e)); return
            self.move_stage(3)

    def show_result(self):
        r=self.result or evaluate(self.config,self.key,self.answers); self.result=r
        from .progress_ui import result_summary
        from .questionnaire_ui import load_questions
        self.metric_buttons=result_summary(self.body,self,self.config,r,self.annul_originals,questions=load_questions(self.storage,self.questionnaire_ref))
        t=panel(self.body); t.addWidget(label('Detalle de preguntas','tileTitle')); self.filter=SafeComboBox(); self.filter.addItems(['Todas','Aciertos','Errores','En blanco','Anuladas','Reservas']); t.addWidget(self.filter)
        self.table=QTableWidget(0,5); self.table.setHorizontalHeaderLabels(['Pregunta','Solución','Tu respuesta','Resultado','Sustituye a']); self.table.verticalHeader().hide(); self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows); self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch); self.table.setMinimumHeight(270); self.table.setAlternatingRowColors(True); t.addWidget(self.table); self.filter.currentIndexChanged.connect(self.populate_table); self.populate_table()
        row=QHBoxLayout(); row.addWidget(btn('‹ Editar respuestas',lambda:self.move_stage(2))); row.addWidget(btn('Editar soluciones',lambda:self.move_stage(1))); row.addWidget(btn('Anular / restaurar pregunta',self.toggle_result_annulment,'softAction')); row.addStretch(); row.addWidget(btn('Nuevo simulacro',self.reset,'primary')); t.addLayout(row)

    def toggle_result_annulment(self):
        row=self.table.currentRow(); item=self.table.item(row,0) if row>=0 else None
        if item is None:
            QMessageBox.information(self,'Anular / restaurar','Selecciona una pregunta en la tabla.'); return
        n=item.text(); i=self.config.questions+int(n[1:])-1 if n.startswith('R') else int(n)-1
        if self.key[i]=='X':
            QMessageBox.information(self,'Solución anulada','Esta pregunta está anulada en el solucionario. Para modificarla, utiliza Editar soluciones.'); return
        if self.answers[i]=='X':
            if str(i) not in self.annul_originals or not self.annul_originals[str(i)]:
                v,ok=QInputDialog.getItem(self,'Restaurar pregunta','Selecciona la respuesta original:',[*self.config.letters,'En blanco'],0,False)
                if not ok: return
                change_answer(self.answers,self.annul_originals,i,'-' if v=='En blanco' else v)
            else: restore_answer(self.answers,self.annul_originals,i)
        else: change_answer(self.answers,self.annul_originals,i,'X')
        self.result=evaluate(self.config,self.key,self.answers); self.render(); self.persist()

    def populate_table(self,*_):
        idx=self.filter.currentIndex(); rows=[r for r in self.result.rows if idx==0 or idx==1 and r.status=='Acierto' or idx==2 and r.status=='Error' or idx==3 and r.status=='En blanco' or idx==4 and 'anulada' in r.status.lower() or idx==5 and r.number.startswith('R')]
        self.table.setRowCount(len(rows))
        from PySide6.QtGui import QColor,QBrush
        for i,r in enumerate(rows):
            for j,v in enumerate((r.number,'—' if r.solution=='X' else r.solution,'—' if r.answer=='-' else ('Anulada · '+self.annul_originals.get(str(self.config.questions+int(r.number[1:])-1 if r.number.startswith('R') else int(r.number)-1),'').replace('-','En blanco')).rstrip(' ·') if r.answer=='X' else r.answer,r.status,r.replaces or '—')):
                x=QTableWidgetItem(v); x.setTextAlignment(ALIGN.AlignCenter)
                if j==3 and r.status in ('Acierto','Error'): x.setForeground(QBrush(QColor('#30764D' if r.status=='Acierto' else '#A13952')))
                self.table.setItem(i,j,x)
