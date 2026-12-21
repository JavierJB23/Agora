"""Questionnaire library and review. A saved attempt owns a snapshot, not a mutable library link."""
from pathlib import Path
from PySide6.QtCore import Qt, QStringListModel
from PySide6.QtWidgets import (QWidget,QDialog,QVBoxLayout,QHBoxLayout,QMessageBox,QInputDialog,QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView,QPlainTextEdit,QCheckBox,QLineEdit,QApplication,QCompleter)
from .controls import order_combo
from .list_order import sort_records,display_stamp
from .manual import btn,label,panel,confirm
from .progress_ui import clear,search
from .controls import SafeComboBox
from .import_ui import ImportDialog
from .library_ui import consult_bytes,export_document
from .questionnaires import QuestionnaireLibrary,Question,extract_questions,counts,EXTENSIONS
from collections import Counter
ALIGN=Qt.AlignmentFlag

class QuestionEditor(QDialog):
    def __init__(self,parent,q):
        super().__init__(parent); self.setWindowTitle('Revisar pregunta '+q.number); self.resize(760,720); l=QVBoxLayout(self)
        l.addWidget(label('Pregunta '+q.number,'heading')); l.addWidget(label(q.reference,'muted')); self.original=q; self.question=q
        if q.review and q.raw_options:
            source=panel(l,10)
            source.addWidget(label('Rotulación original: alternativas fuera de secuencia','tileTitle',True))
            printed=QPlainTextEdit('\n'.join(f'{k}. {v}' for k,v in q.raw_options)); printed.setReadOnly(True); printed.setMaximumHeight(105); source.addWidget(printed)
            source.addWidget(label('Comprueba las letras con el original. Puedes distribuir los textos por orden y revisarlos antes de guardar. La solución oficial no cambia.','muted',True))
            if q.ordered_options() is not None:
                source.addWidget(btn('Distribuir alternativas por orden (A, B, C…)',self.distribute,'primary'),0,ALIGN.AlignLeft)
        l.addWidget(label('Enunciado')); self.stem=QPlainTextEdit(q.stem); l.addWidget(self.stem,2); self.fields={}
        editor_style='QPlainTextEdit { background: white; border: 1px solid #E8CEDB; border-radius: 8px; padding: 5px; } QPlainTextEdit:focus { border: 1px solid #A55379; }'
        self.stem.setStyleSheet(editor_style)
        for k in 'ABCDE':
            h=QHBoxLayout(); h.addWidget(label(k)); field=QPlainTextEdit(q.options.get(k,'')); field.setMaximumHeight(60); field.setStyleSheet(editor_style); h.addWidget(field,1); l.addLayout(h); self.fields[k]=field
        self.pending=QCheckBox('Pendiente de revisión'); self.pending.setChecked(q.review); l.addWidget(self.pending)
        row=QHBoxLayout(); row.addWidget(btn('Cancelar',self.reject)); row.addWidget(btn('Guardar cambios',self.save,'primary')); l.addLayout(row)
    def distribute(self):
        proposal=self.original.ordered_options()
        if proposal is None: return
        if not confirm(self,'Distribuir alternativas','¿Asignar las letras A, B, C… según el orden impreso? Revisa el resultado y desmarca Pendiente de revisión cuando esté correcto.'): return
        for k,field in self.fields.items(): field.setPlainText(proposal.get(k,''))
        self.pending.setChecked(True)
    def save(self):
        stem=self.stem.toPlainText().strip(); options={k:v.toPlainText().strip() for k,v in self.fields.items() if v.toPlainText().strip()}
        raw=self.original.raw_options
        if not stem or (not self.pending.isChecked() and (len(options)<2 or list(options)!=list('ABCDE'[:len(options)]) or (raw and len(raw)<=5 and len(options)!=len(raw)))):
            QMessageBox.warning(self,'Revisar pregunta','Introduce el enunciado y todas las alternativas consecutivas, o déjala pendiente de revisión.'); return
        self.question=Question(self.original.number,stem,options,self.original.reference,self.pending.isChecked(),raw); self.accept()

class QuestionnaireReview(QDialog):
    def __init__(self,parent,name,data,questions,warnings,editable=False):
        super().__init__(parent); self.setWindowTitle('Revisar enunciados' if editable else 'Consultar enunciados'); self.resize(1000,690); self.questions=list(questions); self.warnings=warnings; self.editable=editable
        l=QVBoxLayout(self); l.addWidget(label(name,'heading',True)); self.summary=label('','muted',True); l.addWidget(self.summary)
        self.warning_label=label('','muted',True); l.addWidget(self.warning_label)
        self.table=QTableWidget(0,4); self.table.setHorizontalHeaderLabels(['Pregunta','Enunciado','Referencia','Estado']); self.table.verticalHeader().hide(); self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows); self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection); self.table.setAlternatingRowColors(True); h=self.table.horizontalHeader(); h.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents); h.setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch); self.table.setWordWrap(True); self.table.verticalHeader().setDefaultSectionSize(55); l.addWidget(self.table,1); self.table.cellDoubleClicked.connect(lambda i,j:self.open_question(i))
        row=QHBoxLayout(); row.addWidget(btn('Consultar original',lambda:consult_bytes(self,name,data),'softAction')); row.addWidget(btn('Editar pregunta' if editable else 'Ver pregunta',lambda:self.open_question(self.table.currentRow()),'softAction')); row.addStretch(); row.addWidget(btn('Cancelar' if editable else 'Cerrar',self.reject));
        if editable: row.addWidget(btn('Confirmar enunciados',self.accept,'primary'))
        l.addLayout(row); self.fill()
    def fill(self):
        q,r=counts(self.questions); pending=sum(x.review for x in self.questions); self.summary.setText(f'{q} ordinarias · {r} reservas · {pending} pendientes de revisión'); self.table.setRowCount(len(self.questions))
        messages=[w for w in self.warnings if w!='Hay preguntas que requieren revisar sus alternativas.' or pending]; self.warning_label.setText('\n'.join(messages)); self.warning_label.setVisible(bool(messages))
        for i,x in enumerate(self.questions):
            for j,v in enumerate((x.number,x.stem,x.reference,'Revisar' if x.review else 'Detectada')):
                item=QTableWidgetItem(v); item.setToolTip(v); self.table.setItem(i,j,item)
    def open_question(self,i):
        if not 0<=i<len(self.questions): return
        q=self.questions[i]
        if self.editable:
            d=QuestionEditor(self,q)
            if d.exec()==QDialog.DialogCode.Accepted: self.questions[i]=d.question; self.fill(); self.table.selectRow(i)
        else: show_question(self,q)

def show_question(parent,q,solution=None,answer=None):
    d=QDialog(parent); d.setWindowTitle('Pregunta '+q.number); d.resize(700,530); l=QVBoxLayout(d); l.addWidget(label('Pregunta '+q.number,'heading')); l.addWidget(label(q.reference,'muted')); body=QPlainTextEdit(); body.setReadOnly(True); body.setPlainText(q.stem+'\n\n'+'\n\n'.join(k+'. '+v for k,v in (q.raw_options if q.review and q.raw_options else q.options.items()))); l.addWidget(body,1)
    if q.review: l.addWidget(label('Enunciado pendiente de revisión.','muted',True))
    if solution is not None: l.addWidget(label('Solución oficial: '+solution+'   ·   Mi respuesta: '+str(answer),'tileTitle',True))
    l.addWidget(btn('Volver',d.reject)); d.exec()

def import_one(parent,lib,name,data):
    questions,warnings=extract_questions(name,data)
    d=QuestionnaireReview(parent,name,data,questions,warnings,True)
    if d.exec()!=QDialog.DialogCode.Accepted: return None
    return lib.archive(name,data,d.questions,warnings)

def load_questions(storage,ref):
    if not ref:return {}
    try: return {q.number:q for q in QuestionnaireLibrary(storage).load(ref)[2]}
    except (ValueError,TypeError,KeyError): return {}

def ask_register(parent,lib,ref,default):
    name,ok=QInputDialog.getMultiLineText(parent,'Guardar enunciados','Nombre del cuestionario:',text=default)
    if not ok:return False
    try:lib.register(ref,name);return True
    except Exception as e: QMessageBox.warning(parent,'No se pudo guardar',str(e));return False

class QuestionnairesPage(QWidget):
    def __init__(self,window):
        super().__init__(window); self.window_ref=window; self.lib=QuestionnaireLibrary(window.storage)
        l=QVBoxLayout(self); l.setContentsMargins(0,0,0,0); l.setSpacing(14); l.addWidget(btn('‹ Volver a Mi temario',lambda:window.library_stack.setCurrentIndex(0)),0,ALIGN.AlignLeft); l.addWidget(label('Mis enunciados','heading')); p=panel(l); row=QHBoxLayout(); row.addWidget(btn('Importar enunciados',self.import_documents,'primary')); self.query=search('Buscar enunciados…',self.refresh); row.addWidget(self.query,1); row.addWidget(label('Ordenar por')); self.sort=order_combo(changed=self.refresh); row.addWidget(self.sort); p.addLayout(row); self.items=QVBoxLayout(); p.addLayout(self.items); l.addStretch(); self.refresh()
    def import_documents(self):
        d=ImportDialog(self,EXTENSIONS,multiple=True,max_files=20); d.destination_label='Mi temario · Mis enunciados'
        if d.exec()==QDialog.DialogCode.Accepted:self.receive(d.items)
    def receive(self,items):
        for name,data in items:
            try:
                ref=import_one(self,self.lib,name,data)
                if ref: ask_register(self,self.lib,ref,Path(name).stem.strip())
            except Exception as e: QMessageBox.warning(self,'No se pudo importar '+name,str(e))
        self.refresh()
    def refresh(self,*_):
        clear(self.items); rows=sort_records(self.lib.entries(self.query.text()),self.sort.currentData(),lambda r:r[1],lambda r:r[2])
        if not rows:self.items.addWidget(label('No hay enunciados que coincidan.','muted'))
        for ref,name,stamp,filename,(q,r) in rows:
            p=panel(self.items,12); p.addWidget(label(name,'tileTitle',True)); p.addWidget(label(f'{q} ordinarias · {r} reservas · {filename} · {display_stamp(stamp)}','muted',True)); row=QHBoxLayout(); row.addWidget(btn('Consultar',lambda checked=False,x=ref:self.consult(x),'softAction')); row.addWidget(btn('Descargar original',lambda checked=False,x=ref:self.download(x),'softAction')); row.addWidget(btn('Renombrar',lambda checked=False,x=ref,n=name:self.rename(x,n),'softAction')); row.addWidget(btn('Eliminar',lambda checked=False,x=ref,n=name:self.delete(x,n),'softAction')); row.addStretch(); p.addLayout(row)
        self.window_ref.library_stack.updateGeometry()
    def consult(self,ref):
        name,data,q,w=self.lib.load(ref); QuestionnaireReview(self,name,data,q,w).exec()
    def download(self,ref):
        name,data,*_=self.lib.load(ref); export_document(self,name,data)
    def rename(self,ref,name):
        value,ok=QInputDialog.getMultiLineText(self,'Renombrar enunciados','Nombre:',text=name)
        if ok:
            try:self.lib.rename(ref,value);self.refresh()
            except Exception as e:QMessageBox.warning(self,'No se pudo renombrar',str(e))
    def delete(self,ref,name):
        if confirm(self,'Eliminar enunciados',f'¿Eliminar «{name}» de la biblioteca? Los simulacros que lo usen conservarán su copia.'):
            self.lib.delete(ref);self.refresh()

def build_stage(page):
    lib=QuestionnaireLibrary(page.storage); p=panel(page.body); p.addWidget(label('Enunciados del simulacro','tileTitle')); p.addWidget(btn('Importar documento de preguntas',page.import_questions,'primary'))
    row=QHBoxLayout(); combo=SafeComboBox(); combo.setObjectName('questionnaireCombo'); combo.setSizeAdjustPolicy(SafeComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon); combo.setMinimumContentsLength(12)
    query=QLineEdit(); query.setObjectName('questionnaireSearch'); query.setPlaceholderText('Buscar enunciados…'); query.setClearButtonEnabled(True)
    model=QStringListModel(query); completer=QCompleter(model,query); completer.setCompletionMode(QCompleter.CompletionMode.UnfilteredPopupCompletion); completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive); completer.setMaxVisibleItems(8); completer.setWidget(query)
    popup=completer.popup(); popup.setObjectName('questionnaireSuggestions'); popup.setMouseTracking(True); popup.viewport().setMouseTracking(True); popup.setAlternatingRowColors(True); popup.setTextElideMode(Qt.TextElideMode.ElideRight); popup.viewport().setCursor(Qt.CursorShape.PointingHandCursor)
    popup.setStyleSheet("QAbstractItemView#questionnaireSuggestions { background: #fffafd; alternate-background-color: #faedf4; color: #75405B; border: 1px solid #dfb9cc; border-radius: 8px; padding: 4px; outline: 0; selection-background-color: #a55379; selection-color: white; } QAbstractItemView#questionnaireSuggestions::item { padding: 8px 10px; min-height: 26px; border-bottom: 1px solid #efd5e2; } QAbstractItemView#questionnaireSuggestions::item:hover { background: #f1d0df; color: #75405B; } QAbstractItemView#questionnaireSuggestions::item:selected { background: #a55379; color: white; }")
    suggestions={}; selecting=False; order=order_combo(getattr(page,'questionnaire_order','new'))
    def filter_rows(text=''):
        records=sort_records(lib.entries(text),order.currentData(),lambda r:r[1],lambda r:r[2]); labels=[(f'{name} · {q}+{r}',ref) for ref,name,_,_,(q,r) in records]; duplicates=Counter(n for n,_ in labels)
        suggestions.clear(); suggestions.update({(n if duplicates[n]==1 else f'{n} · #{ref[:10]}'):ref for n,ref in labels})
        old=combo.blockSignals(True)
        try:
            combo.clear(); combo.addItem('Selecciona enunciados guardados',None)
            for name,ref in suggestions.items(): combo.addItem(name,ref)
            combo.setCurrentIndex(max(0,combo.findData(page.questionnaire_ref))); combo.setToolTip(f'{len(records)} enunciados encontrados')
        finally: combo.blockSignals(old)
        model.setStringList(list(suggestions))
    def show_suggestions(text):
        if text.strip() and suggestions:
            completer.setCompletionPrefix(''); completer.complete()
        else: popup.hide()
    def choose(ref):
        nonlocal selecting
        if selecting: return
        if not ref:
            # The placeholder is not a request to detach the current document.
            if page.questionnaire_ref:
                query.clear(); filter_rows()
            return
        selecting=True
        popup.hide()
        # Typing/filtering never attaches an arbitrary match. Only activation does.
        # Existing documents still use the same replacement confirmation.
        try:
            page.attach_questionnaire(ref)
        finally:
            if page.questionnaire_ref!=ref:
                # Restore the actual document after a cancelled replacement.
                query.clear(); filter_rows()
            elif combo.isVisible():
                # Already attached: restore actual selection without a needless render.
                filter_rows(query.text())
            selecting=False
    def pick(text):
        choose(suggestions.get(text))
    def enter():
        if query.text().strip() and len(suggestions)==1: choose(next(iter(suggestions.values())))
        elif query.text().strip() and suggestions: show_suggestions(query.text())
    filter_rows(); query.textChanged.connect(filter_rows); query.textEdited.connect(show_suggestions); query.returnPressed.connect(enter); completer.activated[str].connect(pick); combo.activated.connect(lambda i:choose(combo.itemData(i)))
    def reorder(*_):
        page.questionnaire_order=order.currentData()
        filter_rows(query.text())
    order.currentIndexChanged.connect(reorder)
    row.addWidget(combo,3); row.addWidget(query,2); row.addWidget(label('Ordenar por')); row.addWidget(order); p.addLayout(row)
    if page.questionnaire_ref:
        try:
            name,data,questions,warnings=lib.load(page.questionnaire_ref); q,r=counts(questions); p.addWidget(label(f'{name} · {q} ordinarias · {r} reservas · {sum(x.review for x in questions)} pendientes de revisión','muted',True)); expected=page.expected_counts or (page.config.questions,page.config.reserves)
            if (q,r)!=expected:p.addWidget(label(f'Configuración: {expected[0]} ordinarias y {expected[1]} reservas. Comprueba la numeración; la corrección sigue usando el solucionario.','muted',True))
            actions=QHBoxLayout(); actions.addWidget(btn('Consultar original',lambda:consult_bytes(page,name,data),'softAction')); actions.addWidget(btn('Revisar enunciados',page.edit_questions,'softAction')); actions.addWidget(btn('Guardar en biblioteca',lambda:page.render() if ask_register(page,lib,page.questionnaire_ref,Path(name).stem.strip()) else None,'softAction')); actions.addWidget(btn('Quitar documento',page.remove_questions,'softAction')); p.addLayout(actions)
        except Exception as e:p.addWidget(label(str(e),'muted',True))
    else:p.addWidget(label('Sin documento de preguntas. Puedes continuar sin él.','muted',True))
    row=QHBoxLayout(); row.addWidget(btn('‹ Configuración',lambda:page.move_stage(0))); row.addStretch(); row.addWidget(btn('Continuar a soluciones ›' if page.questionnaire_ref else 'Omitir · Ir a soluciones ›',lambda:page.move_stage(1),'primary')); p.addLayout(row)
