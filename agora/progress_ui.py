"""Result consultation and progress dashboard; no mutation of the saved attempt."""
from PySide6.QtCore import Qt, QRectF, QPointF, QTimer, QVariantAnimation, QEasingCurve, QAbstractAnimation, QEventLoop
from PySide6.QtGui import QPainter, QColor, QPen, QFont, QPainterPath
from PySide6.QtWidgets import (QWidget,QDialog,QVBoxLayout,QHBoxLayout,QGridLayout,QFrame,QLabel,QPushButton,QLineEdit,QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView,QSizePolicy,QApplication,QInputDialog,QMessageBox,QTextBrowser,QScrollArea,QProgressBar,QButtonGroup)
from .controls import order_combo
from .list_order import sort_records
from .controls import SafeComboBox
from .review import item_for, items_for, question_html
from .grading import format_number
from .progress import METRICS, metric_rows, answer_text, completed_attempts, filter_attempts, summarize, trend, matches

from .topic_progress import topic_responses, group_topics, topic_counts, topic_accuracy, topic_trend

ALIGN=Qt.AlignmentFlag


def sync_topics_visible(parent,force=False,recover=False):
    """Show actual indexing progress; keep user input blocked during local writes."""
    from .topic_classifier import sync_all
    dlg=None; label=None; bar=None
    def progress(message,current,total):
        nonlocal dlg,label,bar
        if dlg is None:
            dlg=QDialog(parent); dlg.setWindowTitle('Actualizando temas')
            dlg.setWindowModality(Qt.WindowModality.ApplicationModal)
            dlg.setWindowFlag(Qt.WindowType.WindowCloseButtonHint,False)
            lay=QVBoxLayout(dlg); label=QLabel(); label.setWordWrap(True); lay.addWidget(label)
            bar=QProgressBar(); lay.addWidget(bar); dlg.resize(480,110); dlg.show()
        label.setText(str(message)); bar.setRange(0,max(1,total)); bar.setValue(min(current,max(1,total)))
        QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
    QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
    try:
        if recover:
            progress('Comprobando texto de los documentos guardados',0,0)
            from .topics import recover_incomplete_topics
            recover_incomplete_topics(parent.storage)
        return sync_all(parent.storage,force=force,progress=progress)
    finally:
        if dlg is not None: dlg.close(); dlg.deleteLater()
        QApplication.restoreOverrideCursor()

def text(value,role='',wrap=False):
    w=QLabel(str(value)); w.setTextFormat(Qt.TextFormat.PlainText); w.setWordWrap(wrap); w.setObjectName(role); return w

def action(title,fn,role=''):
    b=QPushButton(title); b.setObjectName(role); b.setCursor(Qt.CursorShape.PointingHandCursor); b.clicked.connect(fn); return b

def panel(layout):
    f=QFrame(); f.setObjectName('panel'); l=QVBoxLayout(f); l.setContentsMargins(18,18,18,18); l.setSpacing(10); layout.addWidget(f); return l

def clear(layout):
    while layout.count():
        item=layout.takeAt(0); w=item.widget()
        if w: w.hide(); w.deleteLater()
        elif item.layout(): clear(item.layout()); item.layout().deleteLater()

def search(placeholder,callback):
    w=QLineEdit(); w.setPlaceholderText(placeholder); w.setClearButtonEnabled(True); w.textChanged.connect(callback); return w

class MetricButton(QPushButton):
    def __init__(self,title,value,role,callback):
        super().__init__(); self.setObjectName('resultMetric'); self.setAccessibleName(f'{title}: {value}'); self.setCursor(Qt.CursorShape.PointingHandCursor); self.setMinimumHeight(76); self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Preferred)
        l=QVBoxLayout(self); l.setContentsMargins(12,8,12,8); l.setSpacing(4)
        top=QHBoxLayout(); top.addWidget(text(value,role)); top.addStretch(); top.addWidget(text('›','muted')); l.addLayout(top); l.addWidget(text(title,'muted',True))
        for child in self.findChildren(QLabel): child.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.clicked.connect(callback)


def saved_questions(storage,aid):
    from .questionnaire_ui import load_questions
    return load_questions(storage,(storage.load_attempt(aid) or {}).get('questionnaire_ref'))

def result_summary(layout,parent,config,result,originals,links=None,questions=None,storage=None,aid=None,topic_names=None):
    p=panel(layout); p.addWidget(text(config.name,'tileTitle',True)); p.addWidget(text(f'{format_number(result.grade)} / {format_number(config.maximum)}','headline'))
    if result.grade is None: p.addWidget(text('No hay preguntas evaluables. No se puede calcular una nota.','muted',True))
    grid=QGridLayout(); grid.setSpacing(9); buttons={}
    for i,(name,metric,role) in enumerate(METRICS):
        b=MetricButton(name,getattr(result,metric),role,lambda checked=False,k=metric:QuestionReview(parent,config,result,originals,k,questions=questions,topic_names=topic_names).exec()); b.setProperty('metric',metric); grid.addWidget(b,i//3,i%3); buttons[metric]=b
    p.addLayout(grid)
    p.addWidget(text(f'Puntuación neta: {format_number(result.net)} · Penalización: {config.penalty} por error. Nota = puntuación neta × nota máxima / preguntas evaluables.','muted',True))
    if result.raw_grade!=result.grade: p.addWidget(text('Nota sin límite mínimo: '+format_number(result.raw_grade),'muted'))
    if result.annulled>result.reserve_used: p.addWidget(text(f'{result.annulled-result.reserve_used} anuladas sin reserva válida: excluidas del denominador.','muted',True))
    return buttons

class QuestionReview(QDialog):
    """One direct dialog for a filtered sequence; no intermediate list."""
    def __init__(self,parent,config=None,result=None,originals=None,metric=None,links=None,questions=None,storage=None,aid=None,*,items=None,start=0,title=None,assign_topic=None,topic_names=None):
        super().__init__(parent); self.setWindowTitle('Repasar respuestas'); self.resize(850,610)
        screen=self.screen()
        if screen:
            size=screen.availableGeometry(); self.resize(min(850,size.width()-40),min(610,size.height()-70))
        self.items=list(items if items is not None else items_for(config,result,originals or {},metric,questions)); self.index=max(0,min(start,len(self.items)-1)); self.assign_topic=assign_topic; self.topic_names=topic_names; self.category=title or next((n for n,k,_ in METRICS if k==metric),'Todas las preguntas')
        l=QVBoxLayout(self); l.setSpacing(12)
        top=QGridLayout(); top.setColumnStretch(0,1); top.setColumnStretch(1,1); top.setColumnStretch(2,1); top.setColumnMinimumWidth(0,240); top.setColumnMinimumWidth(2,240)
        self.heading=text('','heading',True); top.addWidget(self.heading,0,0)
        self.counter=text('','tileTitle'); self.counter.setAlignment(ALIGN.AlignCenter); top.addWidget(self.counter,0,1)
        nav=QHBoxLayout(); nav.addStretch(); self.previous=action('‹ Anterior',lambda:self.move(-1),'softAction'); self.next=action('Siguiente ›',lambda:self.move(1),'primary'); nav.addWidget(self.previous); nav.addWidget(self.next); top.addLayout(nav,0,2); l.addLayout(top)
        self.context=text('','muted',True); l.addWidget(self.context)
        self.topic_label=text('','reviewTopic',True); self.topic_label.setAlignment(ALIGN.AlignCenter); self.topic_label.setStyleSheet('background:#F4D6E3;color:#75405B;border:1px solid #E8CEDB;border-radius:9px;padding:12px;font-size:19px;font-weight:700;'); l.addWidget(self.topic_label); self.topic_label.setVisible(topic_names is not None)
        self.body=QTextBrowser(); self.body.setOpenLinks(False); self.body.setOpenExternalLinks(False); l.addWidget(self.body,1)
        self.footer=text('','tileTitle',True); l.addWidget(self.footer)
        back=action('Volver',self.reject); back.setObjectName('reviewBack'); back.setFixedWidth(130); back.setStyleSheet('QPushButton#reviewBack {text-align:center;}'); l.addWidget(back,0,ALIGN.AlignHCenter)
        if self.assign_topic is not None:
            self.assign_button=action('Asignar / cambiar tema',self.assign_current,'softAction'); l.addWidget(self.assign_button,0,ALIGN.AlignHCenter); self.assign_button.setEnabled(bool(self.items))
        self.render_question()
    def assign_current(self):
        if self.items and self.assign_topic(self.index): self.accept()
    def move(self,delta):
        if 0<=self.index+delta<len(self.items): self.index+=delta; self.render_question()
    def render_question(self):
        n=len(self.items); self.counter.setText(f'{self.index+1 if n else 0}/{n}'); self.previous.setEnabled(self.index>0); self.next.setEnabled(self.index+1<n)
        if not n:
            self.heading.setText(self.category); self.context.setText(''); self.topic_label.setText(''); self.body.setPlainText('No hay preguntas en esta categoría.'); self.footer.setText(''); return
        x=self.items[self.index]; self.heading.setText('Pregunta '+x.number)
        if self.topic_names is not None:
            name=self.topic_names.get(x.number,'Sin tema vinculado'); self.topic_label.setText(name if name.casefold().startswith('tema ') or name=='Sin tema vinculado' else 'Tema: '+name)
        extra=(' · '+x.question.reference if x.question and x.question.reference else '')+(' · Sustituye a '+x.replaces if x.replaces else '')
        self.context.setText(x.exam+' · '+self.category+' · '+x.status+extra); self.body.setHtml(question_html(x)); self.body.verticalScrollBar().setValue(0)
        self.footer.setText('Solución oficial: '+x.solution+'   ·   Mi respuesta: '+x.answer)


def across_attempts(storage,pairs):
    cache={}; items=[]
    for a,r in pairs:
        if a.id not in cache: cache[a.id]=saved_questions(storage,a.id) if storage else {}
        items.append(item_for(a.config,r,a.originals,cache[a.id]))
    return items

class TopicSection(QWidget):
    """Expand in place without rebuilding the list or moving keyboard focus."""
    def __init__(self, title, expanded, changed):
        super().__init__(); self.title=title; self.expanded=expanded; self.changed=changed; self.populate=None
        self.setSizePolicy(QSizePolicy.Policy.Preferred,QSizePolicy.Policy.Fixed)
        root=QVBoxLayout(self); root.setContentsMargins(0,0,0,0); root.setSpacing(8)
        self.header_row=QHBoxLayout(); root.addLayout(self.header_row)
        self.header=action('',self.toggle,'softAction'); self.header.setStyleSheet('text-align:left;padding:12px 16px;font-weight:600;'); self.header_row.addWidget(self.header,1)
        self.caption=text('','muted',True); root.addWidget(self.caption)
        self.viewport=QScrollArea(); self.viewport.setFrameShape(QFrame.Shape.NoFrame); self.viewport.setWidgetResizable(False); self.viewport.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); self.viewport.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.viewport.setFocusPolicy(Qt.FocusPolicy.NoFocus); self.viewport.setFixedHeight(0)
        self.content=QWidget(); self.body=QVBoxLayout(self.content); self.body.setContentsMargins(0,2,0,2); self.body.setSpacing(8); self.viewport.setWidget(self.content); root.addWidget(self.viewport); self.viewport.hide()
        self.anim=QVariantAnimation(self); self.anim.setDuration(280); self.anim.setEasingCurve(QEasingCurve.Type.InOutCubic); self.anim.valueChanged.connect(self.set_height); self.anim.finished.connect(self.finished)
        self.update_header()
    def update_header(self): self.header.setText(('⌄  ' if self.expanded else '›  ')+self.title)
    def set_height(self,value): self.viewport.setFixedHeight(max(0,int(value))); self.updateGeometry()
    def target(self):
        self.content.ensurePolished(); self.body.invalidate(); self.body.activate()
        width=max(self.viewport.width(),self.body.minimumSize().width(),1)
        height=max(1,self.body.minimumSize().height(),self.body.sizeHint().height(),self.body.heightForWidth(width))
        self.content.resize(width,height); return height+2
    def toggle(self):
        self.expanded=not self.expanded; self.changed(self.expanded); self.update_header(); self.anim.stop()
        start=self.viewport.height() if self.viewport.isVisible() else 0
        if self.expanded and self.populate: self.populate(); self.populate=None
        self.viewport.show(); self.anim.setStartValue(start); self.anim.setEndValue(self.target() if self.expanded else 0); self.anim.start()
    def finished(self):
        if self.expanded: self.set_height(self.target())
        else: self.set_height(0); self.viewport.hide()
    def sync(self):
        if self.expanded and self.anim.state()!=QAbstractAnimation.State.Running:
            if self.populate: self.populate(); self.populate=None
            self.viewport.show(); self.set_height(self.target())
    def resizeEvent(self,event):
        super().resizeEvent(event)
        if self.expanded: QTimer.singleShot(0,self.sync)
    def showEvent(self,event):
        super().showEvent(event)
        if self.expanded: QTimer.singleShot(0,self.sync)

class ReviewPage(QWidget):
    def __init__(self,window):
        super().__init__(); self.window_ref=window; self.storage=window.storage; self.root=QVBoxLayout(self); self.root.setContentsMargins(0,0,0,0); self.root.setSpacing(14); self.selected=None; self.last_query=''; self.view='exam'; self.topic_query=''; self.expanded=set(); self.orders={'exam':'new','topic':'number'}
        self.build_list()
    def build_list(self):
        self.selected=None; clear(self.root); self.root.addWidget(action('‹ Volver al inicio',lambda:self.window_ref.go('home')),0,ALIGN.AlignLeft); self.root.addWidget(text('Repasar respuestas','heading'))
        nav=QHBoxLayout(); nav.addWidget(action('Por simulacro',lambda:self.switch('exam'),'primary' if self.view=='exam' else 'softAction')); nav.addWidget(action('Por temas',lambda:self.switch('topic'),'primary' if self.view=='topic' else 'softAction')); self.root.addLayout(nav)
        self.search=search('Buscar simulacro…' if self.view=='exam' else 'Buscar tema por número o nombre…',self.refresh_list); bar=QHBoxLayout(); bar.addWidget(self.search,1); bar.addWidget(text('Ordenar por')); self.sort=order_combo(self.orders[self.view],topics=self.view=='topic',changed=self.reorder); bar.addWidget(self.sort); self.root.addLayout(bar)
        if self.view=='topic':
            h=QHBoxLayout(); self.topic_filter=SafeComboBox()
            for name,val in [('Todas',None),('Aciertos','Acierto'),('Errores','Error'),('En blanco','En blanco')]: self.topic_filter.addItem(name,val)
            h.addWidget(self.topic_filter); h.addWidget(action('Actualizar temas',self.update_topics,'softAction')); h.addWidget(action('Diagnóstico de lectura',self.show_reading_diagnostics,'softAction')); self.root.addLayout(h); self.topic_filter.currentIndexChanged.connect(self.refresh_list)
        self.items=QVBoxLayout(); self.root.addLayout(self.items); self.root.addStretch(); self.search.setText(self.last_query if self.view=='exam' else self.topic_query); self.refresh_list()
    def switch(self,view):
        if self.view=='exam': self.last_query=self.search.text()
        else: self.topic_query=self.search.text()
        self.view=view
        self.build_list()
    def refresh(self):
        if self.selected is not None: self.build_list()
        else: self.refresh_list()
    def reorder(self,*_):
        self.orders[self.view]=self.sort.currentData()
        self.refresh_list(sort_only=True)
    def refresh_list(self,*_,sort_only=False):
        clear(self.items)
        try: rows=completed_attempts(self.storage.attempts())
        except Exception as e: self.items.addWidget(text('No se pudieron leer los simulacros: '+str(e),'muted',True)); return
        if self.view=='topic': self.render_topic_list(rows,sync=not sort_only); return
        self.recovery_notice(rows)
        query=self.search.text(); shown=[a for a in reversed(rows) if matches(query,a.config.name,'Corrección automática' if a.mode=='automatic' else 'Corrección manual',a.date_label)]
        shown=sort_records(shown,self.orders['exam'],lambda a:a.config.name,lambda a:a.stamp)
        if not shown: self.items.addWidget(text('No hay simulacros finalizados que coincidan.' if query else 'Todavía no hay simulacros finalizados guardados.','muted',True))
        for a in shown:
            p=panel(self.items); row=QHBoxLayout(); info=QVBoxLayout(); info.addWidget(text(a.config.name,'tileTitle',True)); info.addWidget(text(('Corrección automática' if a.mode=='automatic' else 'Corrección manual')+' · Nota '+format_number(a.result.grade)+' / '+format_number(a.config.maximum),'muted',True)); info.addWidget(text(a.full_date_label,'muted')); row.addLayout(info,1); row.addWidget(action('Abrir',lambda checked=False,x=a:self.open_result(x),'softAction')); p.addLayout(row)
    def open_result(self,a):
        self.last_query=self.search.text(); self.selected=a.id; clear(self.root); self.root.addWidget(action('‹ Volver a Repasar respuestas',self.build_list),0,ALIGN.AlignLeft); self.root.addWidget(text('Repasar respuestas','heading')); self.metric_buttons=result_summary(self.root,self,a.config,a.result,a.originals,questions=saved_questions(self.storage,a.id)); self.root.addStretch()

    def update_topics(self):
        try: sync_topics_visible(self,force=True,recover=True)
        except Exception as e: QMessageBox.warning(self,'Clasificación por temas',str(e))
        self.refresh_list()

    def show_reading_diagnostics(self):
        from .topic_classifier import classification_diagnostics
        dlg=QDialog(self); dlg.setWindowTitle('Diagnóstico de lectura'); dlg.resize(850,650)
        layout=QVBoxLayout(dlg); layout.addWidget(text('Diagnóstico de lectura','heading'))
        layout.addWidget(text('Comprueba qué texto está disponible y si los enunciados coinciden con el simulacro. No se muestran explicaciones ni referencias de soluciones.','muted',True))
        body=QTextBrowser()
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try: body.setPlainText(classification_diagnostics(self.storage))
        except Exception as e: body.setPlainText('No se pudo completar el diagnóstico: '+str(e))
        finally: QApplication.restoreOverrideCursor()
        layout.addWidget(body,1)
        buttons=QHBoxLayout(); buttons.addWidget(action('Copiar diagnóstico',lambda:QApplication.clipboard().setText(body.toPlainText()),'softAction')); buttons.addStretch(); buttons.addWidget(action('Cerrar',dlg.reject,'primary')); layout.addLayout(buttons); dlg.exec()

    def render_topic_list(self,attempts,sync=True):
        from .topics import TopicLibrary
        from .topic_progress import review_groups
        try:
            if sync: sync_topics_visible(self)
        except Exception as e: self.items.addWidget(text('No se pudo actualizar la clasificación: '+str(e),'muted',True))
        entries=TopicLibrary(self.storage).entries(sort=self.orders['topic']); groups=review_groups(attempts,self.storage.topic_links()); query=self.search.text(); mode=self.topic_filter.currentData()
        self.recovery_notice(attempts)
        total=sum(len(v) for v in groups.values()); unknown=len(groups.get('',[]))
        self.items.addWidget(text(f'Clasificación automática por contenido y ámbito declarado · {total-unknown}/{total} preguntas evaluables vinculadas · {unknown} sin tema. Las preguntas dudosas quedan sin tema vinculado. Si falta algún tema del ámbito declarado, no se realizan asignaciones automáticas. Usa Diagnóstico de lectura si faltan asociaciones.','muted',True))
        from .semantic_recovery import enabled, status
        if enabled() and 'no disponible' in status(): self.items.addWidget(text(status()+' · Se conserva la clasificación léxica. Pulsa Actualizar temas para reintentar.','muted',True))
        incomplete=[t['name'] for t in entries if t.get('status') in ('pending','partial')]
        if incomplete: self.items.addWidget(text('Temas con texto pendiente o parcial: '+', '.join(incomplete)+'. Comprueba los documentos en Mi temario.','muted',True))
        entries=entries+[dict(id='',name='Sin tema vinculado',number='',category='')]
        visible=False
        for t in entries:
            tid=t['id']; rows=groups.get(tid,[]); shown=[(a,r) for a,r in rows if mode is None or r.status==mode]
            name=t['name']; title=(f"Tema {t['number']} · " if t['number'] and not (name.lower()=='tema '+t['number'].lower() or name.lower().startswith('tema '+t['number'].lower()+' ')) else '')+name
            if not matches(query,title,t.get('number',''),t.get('category','')): continue
            if not tid and not rows: continue
            visible=True; p=panel(self.items)
            counts=[sum(r.status==status for a,r in rows) for status in ('Acierto','Error','En blanco')]
            caption=f'{len(rows)} preguntas · {len({a.id for a,r in rows})} simulacros · {counts[0]} aciertos · {counts[1]} errores · {counts[2]} blancos'
            section=TopicSection(title,tid in self.expanded,lambda expanded,k=tid:self.toggle_topic(k,expanded)); p.addWidget(section)
            if tid: section.header_row.addWidget(action('Renombrar',lambda checked=False,x=t:self.rename_topic(x),'softAction'))
            section.caption.setText(caption+(f' · {len(shown)} visibles' if mode is not None else ''))
            def populate(section=section,shown=shown,title=title,tid=tid):
                quick=action('Ver preguntas',lambda checked=False,rs=shown,t=title:self.open_topic_question(rs,0,t),'primary'); quick.setEnabled(bool(shown)); section.body.addWidget(quick,0,ALIGN.AlignLeft)
                headers=['Simulacro','Pregunta','Resultado','Ver respuesta','Tema']
                table=QTableWidget(len(shown),len(headers)); table.setHorizontalHeaderLabels(headers); table.verticalHeader().hide(); table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); table.setAlternatingRowColors(True); table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch); table.verticalHeader().setDefaultSectionSize(40); table.setFixedHeight(min(400,60+40*len(shown)))
                for i,(a,r) in enumerate(shown):
                    for j,v in enumerate((a.config.name,r.number,r.status)):
                        item=QTableWidgetItem(v); item.setToolTip(v)
                        if j==2 and r.status in ('Acierto','Error'): item.setForeground(QColor('#30764D' if r.status=='Acierto' else '#A13952'))
                        table.setItem(i,j,item)
                    table.setCellWidget(i,3,action('Ver respuesta',lambda checked=False,rs=shown,start=i,t=title:self.open_topic_question(rs,start,t),'softAction'))
                    table.setCellWidget(i,4,action('Asignar tema' if not tid else 'Cambiar tema',lambda checked=False,x=a,y=r:self.assign_topic_row(x,y),'softAction'))
                if shown: section.body.addWidget(table)
                else: table.deleteLater(); section.body.addWidget(text('No hay preguntas de esta categoría.','muted'))
            section.populate=populate; section.sync()
        if not visible: self.items.addWidget(text('No hay temas que coincidan.','muted'))
    def recovery_notice(self,attempts):
        from .questionnaire_recovery import missing_questionnaires
        missing=missing_questionnaires(self.storage,attempts)
        if missing:
            p=panel(self.items); p.addWidget(text(f'{len(missing)} simulacro(s) sin enunciados asociados.','tileTitle',True)); p.addWidget(text('Puedes añadirlos desde Mis simulacros o recuperarlos si estaban en el documento de soluciones.','muted',True)); p.addWidget(action('Recuperar enunciados de los solucionarios',self.recover_questions,'softAction'),0,ALIGN.AlignLeft)
    def recover_questions(self):
        from .questionnaire_recovery import recover_combined_questionnaires
        if QMessageBox.question(self,'Recuperar enunciados','Solo se asociarán si la numeración y todas las soluciones coinciden exactamente. No se cambiarán las notas. ¿Continuar?')!=QMessageBox.StandardButton.Yes: return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try: recovered,skipped=recover_combined_questionnaires(self.storage)
        finally: QApplication.restoreOverrideCursor()
        message=f'{len(recovered)} simulacro(s) con enunciados recuperados.'
        if skipped: message+='\n\nNo recuperados (añade los enunciados manualmente):\n'+'\n'.join(name+': '+reason for name,reason in skipped[:10])
        QMessageBox.information(self,'Recuperación de enunciados',message); self.refresh_list()
    def toggle_topic(self,tid,expanded):
        if expanded: self.expanded.add(tid)
        else: self.expanded.discard(tid)
    def rename_topic(self,t):
        from .topics import TopicLibrary
        name,ok=QInputDialog.getMultiLineText(self,'Renombrar tema','Nombre:',text=t['name'])
        if ok:
            try: TopicLibrary(self.storage).edit(t['id'],name,t['number'],t['category']); self.refresh_list()
            except ValueError as e: QMessageBox.warning(self,'No se pudo renombrar',str(e))
    def assign_topic_row(self,a,r,refresh=True):
        from .topics import TopicLibrary
        topics=TopicLibrary(self.storage).entries(sort='number')
        if not topics:
            QMessageBox.information(self,'Asignar tema','Primero importa temas en Mi temario.'); return False
        from .topic_selector import TopicSelector
        previous=self.storage.topic_links(a.id).get(a.id,{}).get(r.number,{}).get('topic_id')
        dialog=TopicSelector(self,topics,previous,question=r.number)
        if dialog.exec()!=QDialog.DialogCode.Accepted: return False
        try: self.storage.assign_topic(a.id,r.number,dialog.selected_id)
        except Exception as e: QMessageBox.warning(self,'No se pudo asignar el tema',str(e)); return False
        if refresh: self.refresh_list()
        return True
    def open_topic_question(self,rows,start,title):
        dlg=QuestionReview(self,items=across_attempts(self.storage,rows),start=start,title=title,assign_topic=lambda i:self.assign_topic_row(*rows[i],refresh=False))
        if dlg.exec()==QDialog.DialogCode.Accepted: self.refresh_list()

class TrendChart(QWidget):
    def __init__(self,points,scale=10):
        super().__init__(); self.points=points; self.scale=scale; self.setMinimumHeight(225); self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Preferred)
    def paintEvent(self,event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setFont(QFont('Segoe UI',9)); w=self.width(); h=self.height(); left=44; right=w-20; top=15; bottom=h-36
        if not self.points: p.setPen(QColor('#795C6B')); p.drawText(self.rect(),ALIGN.AlignCenter,'No hay calificaciones para este periodo.'); p.end(); return
        vals=[float(v) for _,v in self.points]; low=min(0,min(vals)); high=max(self.scale,max(vals)); span=high-low or 1
        def yy(v): return bottom-(v-low)/span*(bottom-top)
        for i in range(6):
            v=low+span*i/5; y=yy(v); p.setPen(QPen(QColor('#EEDDE5'),1,Qt.PenStyle.DashLine)); p.drawLine(QPointF(left,y),QPointF(right,y)); p.setPen(QColor('#795C6B')); p.drawText(QRectF(0,y-10,left-6,20),ALIGN.AlignRight|ALIGN.AlignVCenter,f'{v:.1f}'.rstrip('0').rstrip('.').replace('.',','))
        coords=[QPointF((left+right)/2 if len(vals)==1 else left+(right-left)*i/(len(vals)-1),yy(v)) for i,v in enumerate(vals)]
        if len(coords)>1:
            path=QPainterPath(coords[0]); [path.lineTo(c) for c in coords[1:]]; area=QPainterPath(path); area.lineTo(coords[-1].x(),bottom); area.lineTo(coords[0].x(),bottom); area.closeSubpath(); p.fillPath(area,QColor('#F4D6E3')); p.setPen(QPen(QColor('#A55379'),2.4)); p.drawPath(path)
        indices={0,len(coords)-1,*[round(i*(len(coords)-1)/4) for i in range(1,4)]}
        for i,c in enumerate(coords):
            if len(coords)<=40 or i in indices: p.setPen(QPen(QColor('white'),1)); p.setBrush(QColor('#A55379')); p.drawEllipse(c,3.4,3.4)
            if i in indices: p.setPen(QColor('#795C6B')); p.drawText(QRectF(c.x()-40,bottom+8,80,22),ALIGN.AlignCenter,self.points[i][0])
        p.end()

class Distribution(QWidget):
    def __init__(self,counts):
        super().__init__(); self.counts=counts; self.setFixedSize(130,130)
    def paintEvent(self,event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); rect=QRectF(15,15,100,100); total=sum(self.counts); p.setPen(QPen(QColor('#EEE4E9'),15)); p.drawEllipse(rect); start=90*16
        for n,color in zip(self.counts,('#79AD91','#C9788C','#D9D0D5')):
            if total and n:
                arc=round(5760*n/total); p.setPen(QPen(QColor(color),15)); p.drawArc(rect,start,-arc); start-=arc
        p.setPen(QColor('#75405B')); p.setFont(QFont('Segoe UI',16,QFont.Weight.Bold)); p.drawText(self.rect(),ALIGN.AlignCenter,f'{self.counts[0]/total:.0%}' if total else '—'); p.end()

class ProgressPage(QWidget):
    def __init__(self,storage,go_home):
        super().__init__(); self.storage=storage; l=QVBoxLayout(self); l.setContentsMargins(0,0,0,0); l.setSpacing(14); l.addWidget(action('‹ Volver al inicio',go_home),0,ALIGN.AlignLeft); l.addWidget(text('Mi progreso','heading'))
        nav=QHBoxLayout(); self.perspective_group=QButtonGroup(self); self.perspective_group.setExclusive(True); self.perspective_buttons={}; self.view='attempt'
        for label,key in [('Por simulacro','attempt'),('Por temas','topic')]:
            b=action(label,lambda checked=False,k=key:self.switch_view(k),'progressView'); b.setCheckable(True); b.setChecked(key==self.view)
            b.setStyleSheet('QPushButton#progressView {background:#F4D6E3;color:#75405B;border:1px solid #E8CEDB;text-align:center;} QPushButton#progressView:checked {background:#A55379;color:white;border:1px solid #A55379;} QPushButton#progressView:focus {border:2px solid #75405B;}'); self.perspective_group.addButton(b); self.perspective_buttons[key]=b; nav.addWidget(b,1)
        l.addLayout(nav)
        filters=QHBoxLayout(); self.period=SafeComboBox(); self.mode=SafeComboBox(); self.group=SafeComboBox()
        for name,val in [('Todo el historial',None),('Últimos 7 días',7),('Últimos 30 días',30),('Últimos 90 días',90)]: self.period.addItem(name,val)
        for name,val in [('Todos los correctores',None),('Manual','manual'),('Automático','automatic')]: self.mode.addItem(name,val)
        for name,val in [('Gráfica por simulacro','attempt'),('Gráfica por semana','week'),('Gráfica por mes','month')]: self.group.addItem(name,val)
        for widget in (self.period,self.mode,self.group): filters.addWidget(widget,1); widget.currentIndexChanged.connect(self.refresh)
        self.search=search('Buscar simulacro…',self.refresh); filters.addWidget(self.search,2)
        self.topic_search=search('Buscar tema…',self.refresh); self.topic_search.hide(); filters.addWidget(self.topic_search,2); self.topic_update=action('Actualizar temas',self.update_topics,'softAction'); self.topic_update.hide(); filters.addWidget(self.topic_update); l.addLayout(filters)
        sortbar=QHBoxLayout(); sortbar.addStretch(); sortbar.addWidget(text('Ordenar por')); self.exam_sort=order_combo(changed=lambda *_:self.refresh(sort_only=True)); self.topic_sort=order_combo('az',topics=True,changed=lambda *_:self.refresh(sort_only=True)); sortbar.addWidget(self.exam_sort); sortbar.addWidget(self.topic_sort); self.topic_sort.hide(); l.addLayout(sortbar)
        self.body=QVBoxLayout(); l.addLayout(self.body); l.addStretch()
    def switch_view(self,key):
        if key==self.view: return
        self.view=key; self.perspective_buttons[key].setChecked(True); self.refresh()
    def refresh(self,*_,sort_only=False):
        clear(self.body)
        by_topic=self.view=='topic'; self.exam_sort.setVisible(not by_topic); self.topic_sort.setVisible(by_topic); self.topic_search.setVisible(by_topic); self.topic_update.setVisible(by_topic); self.group.setVisible(not by_topic); self.search.setVisible(not by_topic)
        try:
            attempts=filter_attempts(completed_attempts(self.storage.attempts()),self.period.currentData(),self.mode.currentData(),'' if by_topic else self.search.text())
            if by_topic:
                self.render_topics(attempts,sync=not sort_only); return
        except Exception as e: self.body.addWidget(text('No se pudieron consultar los datos: '+str(e),'muted',True)); return
        s=summarize(attempts); grid=QGridLayout(); self.body.addLayout(grid)
        for i,(name,value) in enumerate([('Simulacros realizados',str(s['count'])),('Nota media / 10',format_number(s['mean'])),('Mejor nota / 10',format_number(s['best'])),('Peor nota / 10',format_number(s['worst'])),('Evolución / 10',('+' if s['delta'] is not None and s['delta']>0 else '')+format_number(s['delta']))]):
            f=QFrame(); f.setObjectName('manualMetric'); v=QVBoxLayout(f); v.addWidget(text(value,'neutral')); v.addWidget(text(name,'muted',True)); grid.addWidget(f,i//3,i%3)
        p=panel(self.body); p.addWidget(text('Evolución de tus calificaciones','tileTitle')); p.addWidget(TrendChart(trend(attempts,self.group.currentData()))); p.addWidget(text('Notas sobre 10 · fecha de realización (último guardado si falta la fecha) · evolución: última nota menos primera.','muted',True))
        p=panel(self.body); p.addWidget(text('Distribución de respuestas evaluables','tileTitle')); h=QHBoxLayout(); h.addWidget(Distribution(s['counts'])); legend=QVBoxLayout(); total=sum(s['counts'])
        for name,n,role,status in zip(('Aciertos','Errores','En blanco'),s['counts'],('correct','wrong','neutral'),('Acierto','Error','En blanco')): legend.addWidget(MetricButton(name+' · '+(f'{100*n/total:.1f}%'.replace('.',',') if total else '—'),n,role,lambda checked=False,t=status:QuestionReview(self,items=across_attempts(self.storage,[(a,r) for a in attempts for r in a.result.rows if r.status==t]),title={'Acierto':'Aciertos','Error':'Errores','En blanco':'En blanco'}[t]).exec()))
        h.addLayout(legend,1); p.addLayout(h)
        p=panel(self.body); p.addWidget(text('Comparativa de simulacros','tileTitle')); table=QTableWidget(len(attempts),7); table.setHorizontalHeaderLabels(['Fecha','Simulacro','Nota / 10','Aciertos','Errores','Blancos','Consultar']); table.verticalHeader().hide(); table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); table.setAlternatingRowColors(True); table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch); table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch); table.setMinimumHeight(180); table.setMaximumHeight(420)
        for i,a in enumerate(sort_records(reversed(attempts),self.exam_sort.currentData(),lambda a:a.config.name,lambda a:a.stamp)):
            for j,v in enumerate((a.date_label,a.config.name,format_number(a.normalized_grade),a.result.correct,a.result.wrong,a.result.blank)):
                item=QTableWidgetItem(str(v)); item.setToolTip(str(v)); table.setItem(i,j,item)
            table.setCellWidget(i,6,action('Ver respuestas',lambda checked=False,x=a:self.open_attempt(x),'softAction'))
        p.addWidget(table)
        if not attempts: p.addWidget(text('Todavía no hay simulacros finalizados para este filtro.','muted',True))

    def open_attempt(self,a):
        dlg=QDialog(self); dlg.setWindowTitle('Repasar respuestas'); dlg.resize(820,440); l=QVBoxLayout(dlg); l.addWidget(action('‹ Volver',dlg.reject),0,ALIGN.AlignLeft)
        result_summary(l,dlg,a.config,a.result,a.originals,questions=saved_questions(self.storage,a.id)); l.addStretch(); dlg.exec()

    def update_topics(self):
        try: sync_topics_visible(self,force=True,recover=True)
        except Exception as e: QMessageBox.warning(self,'Clasificación por temas',str(e))
        self.refresh()

    def render_topics(self,attempts,sync=True):
        if sync: sync_topics_visible(self)
        linked=topic_responses(attempts,self.storage.topic_links()); total=sum(a.result.effective for a in attempts)
        from .topics import TopicLibrary
        entries={t['id']:t for t in TopicLibrary(self.storage).entries(sort=self.topic_sort.currentData())}
        groups=[rows for rows in group_topics(linked) if matches(self.topic_search.text(),rows[-1].topic_name,'Tema '+entries.get(rows[-1].topic_id,{}).get('number',''))]
        group_map={rows[-1].topic_id:rows for rows in groups}
        groups=[group_map.pop(tid) for tid in entries if tid in group_map]+list(group_map.values())
        p=panel(self.body); p.addWidget(text('Progreso por tema','tileTitle')); p.addWidget(text('Clasificación automática por contenido; no se generan explicaciones.','muted',True)); p.addWidget(text(f'{len(linked)} de {total} respuestas evaluables vinculadas · {total-len(linked)} sin tema','muted',True))
        if not linked:
            p.addWidget(text('Todavía no hay preguntas vinculadas a temas. Puedes seguir consultando todos los resultados por simulacro.','muted',True)); return
        if not groups:
            p.addWidget(text('No hay temas que coincidan con la búsqueda.','muted')); return
        for rows in groups:
            counts=topic_counts(rows); card=panel(p); h=QHBoxLayout(); details=QVBoxLayout(); details.addWidget(text(rows[-1].topic_name,'tileTitle',True)); details.addWidget(text(f'{len(set(r.attempt.id for r in rows))} simulacros · {len(rows)} preguntas · {counts[0]} aciertos · {counts[1]} errores · {counts[2]} blancos','muted',True)); h.addLayout(details,1); h.addWidget(text(format_number(topic_accuracy(rows))+' %','neutral')); h.addWidget(action('Ver progreso',lambda checked=False,r=rows:TopicDetail(self,r).exec(),'softAction')); card.addLayout(h)


class TopicDetail(QDialog):
    def __init__(self,parent,rows):
        super().__init__(parent); self.rows=rows; self.setWindowTitle('Progreso por tema'); self.resize(980,700)
        screen=self.screen()
        if screen:
            size=screen.availableGeometry(); self.resize(min(980,size.width()-40),min(700,size.height()-70))
        l=QVBoxLayout(self); l.addWidget(action('‹ Volver',self.reject),0,ALIGN.AlignLeft); l.addWidget(text(rows[-1].topic_name,'heading',True))
        l.addWidget(text(f'{len(set(r.attempt.id for r in rows))} simulacros · {len(rows)} preguntas evaluables · {format_number(topic_accuracy(rows))} % de aciertos','muted',True))
        counts=topic_counts(rows); l.addWidget(text(f'{counts[0]} aciertos · {counts[1]} errores · {counts[2]} en blanco','tileTitle',True)); l.addWidget(text('Evolución del porcentaje de aciertos por simulacro','muted')); l.addWidget(TrendChart(topic_trend(rows),100)); filters=QHBoxLayout(); self.metric=SafeComboBox()
        for label,status in [('Todas las respuestas',None),('Aciertos','Acierto'),('Errores','Error'),('En blanco','En blanco')]: self.metric.addItem(label,status)
        filters.addWidget(self.metric,1); self.search=search('Buscar simulacro…',self.fill); filters.addWidget(self.search,2); filters.addWidget(text('Ordenar por')); self.sort=order_combo('old',changed=self.fill); filters.addWidget(self.sort); l.addLayout(filters)
        self.table=QTableWidget(0,7); self.table.setHorizontalHeaderLabels(['Simulacro','Fecha','Pregunta','Solución','Mi respuesta','Resultado','Ver respuesta']); self.table.verticalHeader().hide(); self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); self.table.setAlternatingRowColors(True); self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch); self.table.verticalHeader().setDefaultSectionSize(40); l.addWidget(self.table,1); self.metric.currentIndexChanged.connect(self.fill); self.fill()
    def fill(self,*_):
        if not hasattr(self,'table'): return
        rows=[r for r in self.rows if (not self.metric.currentData() or r.row.status==self.metric.currentData()) and matches(self.search.text(),r.attempt.config.name)]
        rows=sort_records(rows,self.sort.currentData(),lambda r:r.attempt.config.name,lambda r:r.attempt.stamp)
        self.table.setRowCount(0); self.table.setRowCount(len(rows))
        storage=getattr(self.parent(),'storage',None)
        for i,r in enumerate(rows):
            a=r.attempt; q=r.row
            for j,value in enumerate((a.config.name,a.date_label,q.number,q.solution,answer_text(a.config,q,a.originals),q.status+(f' · sustituye a {q.replaces}' if q.replaces else ''))):
                item=QTableWidgetItem(value); item.setToolTip(value); self.table.setItem(i,j,item)
            self.table.setCellWidget(i,6,action('Ver respuesta',lambda checked=False,rs=rows,start=i:QuestionReview(self,items=across_attempts(storage,[(x.attempt,x.row) for x in rs]),start=start,title='Progreso por tema').exec(),'softAction'))
