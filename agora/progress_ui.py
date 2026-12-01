"""Result consultation and progress dashboard; no mutation of the saved attempt."""
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QPainter, QColor, QPen, QFont, QPainterPath
from PySide6.QtWidgets import (QWidget,QDialog,QVBoxLayout,QHBoxLayout,QGridLayout,QFrame,QLabel,QPushButton,QLineEdit,QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView,QSizePolicy,QApplication,QInputDialog,QMessageBox)
from .controls import SafeComboBox
from .grading import format_number
from .progress import METRICS, metric_rows, answer_text, completed_attempts, filter_attempts, summarize, trend, matches

from .topic_progress import topic_responses, group_topics, topic_counts, topic_accuracy, topic_trend

ALIGN=Qt.AlignmentFlag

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

def result_summary(layout,parent,config,result,originals,links=None,questions=None,storage=None,aid=None):
    p=panel(layout); p.addWidget(text(config.name,'tileTitle',True)); p.addWidget(text(f'{format_number(result.grade)} / {format_number(config.maximum)}','headline'))
    if result.grade is None: p.addWidget(text('No hay preguntas evaluables. No se puede calcular una nota.','muted',True))
    grid=QGridLayout(); grid.setSpacing(9); buttons={}
    for i,(name,metric,role) in enumerate(METRICS):
        b=MetricButton(name,getattr(result,metric),role,lambda checked=False,k=metric:QuestionReview(parent,config,result,originals,k,storage.topic_links(aid).get(aid,{}) if storage is not None and aid is not None else links,questions,storage,aid).exec()); b.setProperty('metric',metric); grid.addWidget(b,i//3,i%3); buttons[metric]=b
    p.addLayout(grid)
    p.addWidget(text(f'Puntuación neta: {format_number(result.net)} · Penalización: {config.penalty} por error. Nota = puntuación neta × nota máxima / preguntas evaluables.','muted',True))
    if result.raw_grade!=result.grade: p.addWidget(text('Nota sin límite mínimo: '+format_number(result.raw_grade),'muted'))
    if result.annulled>result.reserve_used: p.addWidget(text(f'{result.annulled-result.reserve_used} anuladas sin reserva válida: excluidas del denominador.','muted',True))
    return buttons

class QuestionReview(QDialog):
    def __init__(self,parent,config,result,originals,metric,links=None,questions=None,storage=None,aid=None):
        super().__init__(parent); self.setWindowTitle('Repasar respuestas'); self.resize(940,650)
        screen=self.screen()
        if screen:
            size=screen.availableGeometry(); self.resize(min(940,size.width()-40),min(650,size.height()-70))
        l=QVBoxLayout(self); l.addWidget(action('‹ Volver',self.reject),0,ALIGN.AlignLeft)
        title=next((n for n,k,_ in METRICS if k==metric),'Todas las preguntas'); rows=metric_rows(result,metric)
        l.addWidget(text(title+' · '+str(len(rows)),'heading',True)); l.addWidget(text(config.name,'tileTitle',True))
        self.table=QTableWidget(len(rows),5); self.table.setHorizontalHeaderLabels(['Pregunta','Solución','Mi respuesta','Resultado','Ver en temario']); self.table.verticalHeader().hide(); self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection); self.table.setAlternatingRowColors(True); self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch); self.table.horizontalHeader().setMinimumSectionSize(80); self.table.verticalHeader().setDefaultSectionSize(45)
        for i,r in enumerate(rows):
            status=r.status+(f' · sustituye a {r.replaces}' if r.replaces else '')
            for j,value in enumerate((r.number,'Anulada' if r.solution=='X' else r.solution,answer_text(config,r,originals),status)):
                item=QTableWidgetItem(value); item.setTextAlignment(ALIGN.AlignCenter); item.setToolTip(value)
                if j==3 and r.status in ('Acierto','Error'): item.setForeground(QColor('#30764D' if r.status=='Acierto' else '#A13952'))
                self.table.setItem(i,j,item)
            link=(links or {}).get(r.number); q=(questions or {}).get(r.number)
            self.table.setCellWidget(i,4,topic_reference_button(self,link,storage,aid,q,r,config,originals))
            if q:
                from .questionnaire_ui import show_question
                b=action(r.number+'  ›',lambda checked=False,x=q,row=r:show_question(self,x,'Anulada' if row.solution=='X' else row.solution,answer_text(config,row,originals)),'softAction'); b.setToolTip('Ver enunciado y alternativas'); self.table.setCellWidget(i,0,b)
        l.addWidget(self.table,1)
        if not rows: l.addWidget(text('No hay preguntas en esta categoría.','muted'))
        l.addWidget(text('Ver en temario muestra coincidencias documentales o permite asignar un tema. Las soluciones oficiales no cambian.','muted',True))

class ReviewPage(QWidget):
    def __init__(self,window):
        super().__init__(); self.window_ref=window; self.storage=window.storage; self.root=QVBoxLayout(self); self.root.setContentsMargins(0,0,0,0); self.root.setSpacing(14); self.selected=None; self.last_query=''; self.view='exam'; self.topic_query=''; self.expanded=set(); self.show_proposals=False
        self.build_list()
    def build_list(self):
        self.selected=None; clear(self.root); self.root.addWidget(action('‹ Volver al inicio',lambda:self.window_ref.go('home')),0,ALIGN.AlignLeft); self.root.addWidget(text('Repasar respuestas','heading'))
        nav=QHBoxLayout(); nav.addWidget(action('Por simulacro',lambda:self.switch('exam'),'primary' if self.view=='exam' else 'softAction')); nav.addWidget(action('Por temas',lambda:self.switch('topic'),'primary' if self.view=='topic' else 'softAction')); self.root.addLayout(nav)
        self.search=search('Buscar simulacro…' if self.view=='exam' else 'Buscar tema por número o nombre…',self.refresh_list); self.root.addWidget(self.search)
        if self.view=='topic':
            h=QHBoxLayout(); self.topic_filter=SafeComboBox()
            for name,val in [('Todas',None),('Aciertos','Acierto'),('Errores','Error'),('En blanco','En blanco')]: self.topic_filter.addItem(name,val)
            h.addWidget(self.topic_filter); h.addWidget(action('Volver a buscar en temario',self.resync,'softAction')); self.root.addLayout(h); self.topic_filter.currentIndexChanged.connect(self.refresh_list)
        self.items=QVBoxLayout(); self.root.addLayout(self.items); self.root.addStretch(); self.search.setText(self.last_query if self.view=='exam' else self.topic_query); self.refresh_list()
    def switch(self,view):
        if self.view=='exam': self.last_query=self.search.text()
        else: self.topic_query=self.search.text()
        self.view=view
        if view=='topic':
            from .topic_match_ui import synchronize
            synchronize(self,self.storage)
        self.build_list()
    def resync(self):
        from .topic_match_ui import synchronize
        synchronize(self,self.storage,force=True); self.refresh_list()
    def refresh(self):
        if self.selected is not None: self.build_list()
        else:
            if self.view=='topic':
                from .topic_match_ui import synchronize
                synchronize(self,self.storage)
            self.refresh_list()
    def refresh_list(self,*_):
        clear(self.items)
        try: rows=completed_attempts(self.storage.attempts())
        except Exception as e: self.items.addWidget(text('No se pudieron leer los simulacros: '+str(e),'muted',True)); return
        if self.view=='topic': self.render_topic_list(rows); return
        query=self.search.text(); shown=[a for a in reversed(rows) if matches(query,a.config.name,'Corrección automática' if a.mode=='automatic' else 'Corrección manual',a.stamp.strftime('%d/%m/%Y'))]
        if not shown: self.items.addWidget(text('No hay simulacros finalizados que coincidan.' if query else 'Todavía no hay simulacros finalizados guardados.','muted',True))
        for a in shown:
            p=panel(self.items); row=QHBoxLayout(); info=QVBoxLayout(); info.addWidget(text(a.config.name,'tileTitle',True)); info.addWidget(text(('Corrección automática' if a.mode=='automatic' else 'Corrección manual')+' · Nota '+format_number(a.result.grade)+' / '+format_number(a.config.maximum),'muted',True)); info.addWidget(text(a.stamp.strftime('%d/%m/%Y · %H:%M'),'muted')); row.addLayout(info,1); row.addWidget(action('Abrir',lambda checked=False,x=a:self.open_result(x),'softAction')); p.addLayout(row)
    def open_result(self,a):
        from .topic_match_ui import synchronize
        synchronize(self,self.storage,a.id)
        self.last_query=self.search.text(); self.selected=a.id; clear(self.root); self.root.addWidget(action('‹ Volver a Repasar respuestas',self.build_list),0,ALIGN.AlignLeft); self.root.addWidget(text('Repasar respuestas','heading')); self.metric_buttons=result_summary(self.root,self,a.config,a.result,a.originals,self.storage.topic_links(a.id).get(a.id,{}),saved_questions(self.storage,a.id),self.storage,a.id); self.root.addStretch()

    def render_topic_list(self,attempts):
        from .topics import TopicLibrary
        from .topic_progress import review_groups
        entries=TopicLibrary(self.storage).entries(sort='number'); groups=review_groups(attempts,self.storage.topic_links()); query=self.search.text(); mode=self.topic_filter.currentData()
        from .topic_match import missing_questionnaires
        missing=missing_questionnaires(self.storage,attempts)
        if missing:
            p=panel(self.items); p.addWidget(text(f'{len(missing)} simulacro(s) sin enunciados asociados. No se pueden buscar sus preguntas solo con las letras del solucionario.','tileTitle',True)); p.addWidget(text('Si las preguntas están en el mismo documento que las soluciones, puedes recuperarlas. Si no, abre el simulacro en Mis simulacros, añade los enunciados y vuelve a guardar.','muted',True)); p.addWidget(action('Recuperar enunciados de los solucionarios',self.recover_questions,'softAction'),0,ALIGN.AlignLeft)
        entries=entries+[dict(id='',name='Sin tema vinculado',number='',category='')]
        visible=False
        for t in entries:
            tid=t['id']; rows=groups.get(tid,[]); shown=[(a,r) for a,r in rows if mode is None or r.status==mode]
            name=t['name']; title=(f"Tema {t['number']} · " if t['number'] and not (name.lower()=='tema '+t['number'].lower() or name.lower().startswith('tema '+t['number'].lower()+' ')) else '')+name
            if not matches(query,title,t.get('number',''),t.get('category','')): continue
            if not tid and not rows: continue
            visible=True; p=panel(self.items); h=QHBoxLayout()
            counts=[sum(r.status==status for a,r in rows) for status in ('Acierto','Error','En blanco')]
            caption=f'{len(rows)} preguntas · {len({a.id for a,r in rows})} simulacros · {counts[0]} aciertos · {counts[1]} errores · {counts[2]} blancos'
            b=action(('⌄  ' if tid in self.expanded else '›  ')+title,lambda checked=False,k=tid:self.toggle_topic(k),'softAction'); b.setStyleSheet('text-align:left;padding:12px 16px;font-weight:600;'); h.addWidget(b,1)
            if tid: h.addWidget(action('Renombrar',lambda checked=False,x=t:self.rename_topic(x),'softAction'))
            p.addLayout(h); p.addWidget(text(caption,'muted',True))
            if tid not in self.expanded: continue
            proposals=not tid and self.show_proposals
            if not tid:
                p.addWidget(action('Ocultar propuestas' if proposals else 'Mostrar propuestas de temas',self.toggle_proposals,'softAction'),0,ALIGN.AlignLeft)
                if proposals: p.addWidget(text('Las propuestas no cuentan en las estadísticas hasta que las confirmes.','muted',True))
            if proposals:
                from .topic_match import get_index
                from PySide6.QtGui import QCursor
                QApplication.setOverrideCursor(QCursor(Qt.CursorShape.WaitCursor)); cache={}
                try:
                    idx=get_index(self.storage); suggestions=[]
                    for a,r in shown:
                        if a.id not in cache: cache[a.id]=saved_questions(self.storage,a.id)
                        m=idx.find(cache[a.id].get(r.number),r.solution); suggestions.append(m.candidates[0].topic_name if m.candidates else '—')
                except Exception as e:
                    suggestions=['No disponible']*len(shown); p.addWidget(text('No se pudo completar la búsqueda: '+str(e),'muted',True))
                finally: QApplication.restoreOverrideCursor()
            headers=['Simulacro','Pregunta','Resultado']+(['Tema propuesto'] if proposals else [])+['Ver respuesta']
            table=QTableWidget(len(shown),len(headers)); table.setHorizontalHeaderLabels(headers); table.verticalHeader().hide(); table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); table.setAlternatingRowColors(True); table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch); table.verticalHeader().setDefaultSectionSize(40); table.setMinimumHeight(min(400,60+40*len(shown)))
            for i,(a,r) in enumerate(shown):
                for j,v in enumerate((a.config.name,r.number,r.status)):
                    item=QTableWidgetItem(v); item.setToolTip(v)
                    if j==2 and r.status in ('Acierto','Error'): item.setForeground(QColor('#30764D' if r.status=='Acierto' else '#A13952'))
                    table.setItem(i,j,item)
                if proposals:
                    item=QTableWidgetItem(suggestions[i]); item.setToolTip(suggestions[i]); table.setItem(i,3,item)
                table.setCellWidget(i,len(headers)-1,action('Ver respuesta',lambda checked=False,x=a,y=r:self.open_topic_question(x,y),'softAction'))
            p.addWidget(table)
            if not shown: p.addWidget(text('No hay preguntas de esta categoría.','muted'))
        if not visible: self.items.addWidget(text('No hay temas que coincidan.','muted'))
    def recover_questions(self):
        from .topic_match_ui import recover_questions
        recover_questions(self,self.storage); self.refresh_list()
    def toggle_proposals(self):
        self.show_proposals=not self.show_proposals; self.refresh_list()
    def toggle_topic(self,tid):
        if tid in self.expanded: self.expanded.remove(tid)
        else: self.expanded.add(tid)
        self.refresh_list()
    def rename_topic(self,t):
        from .topics import TopicLibrary
        name,ok=QInputDialog.getText(self,'Renombrar tema','Nombre:',text=t['name'])
        if ok:
            try: TopicLibrary(self.storage).edit(t['id'],name,t['number'],t['category']); self.refresh_list()
            except ValueError as e: QMessageBox.warning(self,'No se pudo renombrar',str(e))
    def open_topic_question(self,a,r):
        from .topic_match_ui import consult
        consult(self,self.storage,saved_questions(self.storage,a.id).get(r.number),r.solution,answer_text(a.config,r,a.originals),a.id,r.number)
        self.refresh_list()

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
        filters=QHBoxLayout(); self.period=SafeComboBox(); self.mode=SafeComboBox(); self.group=SafeComboBox()
        for name,val in [('Todo el historial',None),('Últimos 7 días',7),('Últimos 30 días',30),('Últimos 90 días',90)]: self.period.addItem(name,val)
        for name,val in [('Todos los correctores',None),('Manual','manual'),('Automático','automatic')]: self.mode.addItem(name,val)
        for name,val in [('Por simulacro','attempt'),('Por semana','week'),('Por mes','month')]: self.group.addItem(name,val)
        for widget in (self.period,self.mode,self.group): filters.addWidget(widget,1); widget.currentIndexChanged.connect(self.refresh)
        self.search=search('Buscar simulacro…',self.refresh); filters.addWidget(self.search,2); l.addLayout(filters)
        perspective=QHBoxLayout(); self.perspective=SafeComboBox(); self.perspective.addItem('Por simulacro','attempt'); self.perspective.addItem('Por tema','topic'); perspective.addWidget(self.perspective,1)
        self.topic_search=search('Buscar tema…',self.refresh); self.topic_search.hide(); perspective.addWidget(self.topic_search,2); perspective.addStretch(1); l.addLayout(perspective)
        self.body=QVBoxLayout(); l.addLayout(self.body); l.addStretch(); self.perspective.currentIndexChanged.connect(self.refresh)
    def refresh(self,*_):
        clear(self.body)
        by_topic=self.perspective.currentData()=='topic'; self.topic_search.setVisible(by_topic); self.group.setVisible(not by_topic); self.search.setVisible(not by_topic)
        try:
            attempts=filter_attempts(completed_attempts(self.storage.attempts()),self.period.currentData(),self.mode.currentData(),'' if by_topic else self.search.text())
            if by_topic:
                from .topic_match_ui import synchronize
                synchronize(self,self.storage)
                self.render_topics(attempts); return
        except Exception as e: self.body.addWidget(text('No se pudieron consultar los datos: '+str(e),'muted',True)); return
        s=summarize(attempts); grid=QGridLayout(); self.body.addLayout(grid)
        for i,(name,value) in enumerate([('Simulacros realizados',str(s['count'])),('Nota media / 10',format_number(s['mean'])),('Mejor nota / 10',format_number(s['best'])),('Peor nota / 10',format_number(s['worst'])),('Evolución / 10',('+' if s['delta'] is not None and s['delta']>0 else '')+format_number(s['delta']))]):
            f=QFrame(); f.setObjectName('manualMetric'); v=QVBoxLayout(f); v.addWidget(text(value,'neutral')); v.addWidget(text(name,'muted',True)); grid.addWidget(f,i//3,i%3)
        p=panel(self.body); p.addWidget(text('Evolución de tus calificaciones','tileTitle')); p.addWidget(TrendChart(trend(attempts,self.group.currentData()))); p.addWidget(text('Notas sobre 10 · fecha del último guardado · evolución: última nota menos primera.','muted',True))
        p=panel(self.body); p.addWidget(text('Distribución de respuestas evaluables','tileTitle')); h=QHBoxLayout(); h.addWidget(Distribution(s['counts'])); legend=QVBoxLayout(); total=sum(s['counts'])
        for name,n,role in zip(('Aciertos','Errores','En blanco'),s['counts'],('correct','wrong','neutral')): legend.addWidget(text(f'{name} · {n} · '+(f'{100*n/total:.1f}%'.replace('.',',') if total else '—'),'muted',True))
        h.addLayout(legend,1); p.addLayout(h)
        p=panel(self.body); p.addWidget(text('Comparativa de simulacros','tileTitle')); table=QTableWidget(len(attempts),7); table.setHorizontalHeaderLabels(['Fecha','Simulacro','Nota / 10','Aciertos','Errores','Blancos','Consultar']); table.verticalHeader().hide(); table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); table.setAlternatingRowColors(True); table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch); table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch); table.setMinimumHeight(180); table.setMaximumHeight(420)
        for i,a in enumerate(reversed(attempts)):
            for j,v in enumerate((a.stamp.strftime('%d/%m/%Y'),a.config.name,format_number(a.normalized_grade),a.result.correct,a.result.wrong,a.result.blank)):
                item=QTableWidgetItem(str(v)); item.setToolTip(str(v)); table.setItem(i,j,item)
            table.setCellWidget(i,6,action('Ver respuestas',lambda checked=False,x=a:self.open_attempt(x),'softAction'))
        p.addWidget(table)
        if not attempts: p.addWidget(text('Todavía no hay simulacros finalizados para este filtro.','muted',True))

    def open_attempt(self,a):
        from .topic_match_ui import synchronize
        synchronize(self,self.storage,a.id)
        dlg=QDialog(self); dlg.setWindowTitle('Repasar respuestas'); dlg.resize(820,440); l=QVBoxLayout(dlg); l.addWidget(action('‹ Volver',dlg.reject),0,ALIGN.AlignLeft)
        result_summary(l,dlg,a.config,a.result,a.originals,self.storage.topic_links(a.id).get(a.id,{}),saved_questions(self.storage,a.id),self.storage,a.id); l.addStretch(); dlg.exec()

    def resync_topics(self):
        from .topic_match_ui import synchronize
        synchronize(self,self.storage,force=True); self.refresh()

    def render_topics(self,attempts):
        linked=topic_responses(attempts,self.storage.topic_links()); total=sum(a.result.effective for a in attempts)
        from .topics import TopicLibrary
        entries={t['id']:t for t in TopicLibrary(self.storage).entries()}
        groups=[rows for rows in group_topics(linked) if matches(self.topic_search.text(),rows[-1].topic_name,'Tema '+entries.get(rows[-1].topic_id,{}).get('number',''))]
        p=panel(self.body); p.addWidget(text('Progreso por tema','tileTitle')); p.addWidget(action('Volver a buscar en temario',self.resync_topics,'softAction'),0,ALIGN.AlignLeft); p.addWidget(text(f'{len(linked)} de {total} respuestas evaluables vinculadas · {total-len(linked)} sin tema','muted',True))
        if not linked:
            p.addWidget(text('Todavía no hay preguntas vinculadas a temas. Importa los enunciados y los temas, guarda el simulacro y revisa las propuestas en Repasar respuestas → Por temas → Sin tema vinculado.','muted',True)); return
        if not groups:
            p.addWidget(text('No hay temas que coincidan con la búsqueda.','muted')); return
        for rows in groups:
            counts=topic_counts(rows); card=panel(p); h=QHBoxLayout(); details=QVBoxLayout(); details.addWidget(text(rows[-1].topic_name,'tileTitle',True)); details.addWidget(text(f'{len(set(r.attempt.id for r in rows))} simulacros · {len(rows)} preguntas · {counts[0]} aciertos · {counts[1]} errores · {counts[2]} blancos','muted',True)); h.addLayout(details,1); h.addWidget(text(format_number(topic_accuracy(rows))+' %','neutral')); h.addWidget(action('Ver progreso',lambda checked=False,r=rows:TopicDetail(self,r).exec(),'softAction')); card.addLayout(h)


def topic_reference_button(parent,link,storage=None,aid=None,q=None,row=None,config=None,originals=None):
    b=QPushButton('Ver en temario'); b.setStyleSheet('text-align:center; padding:5px;')
    if storage is not None and row is not None:
        b.setText(link['topic_name'] if link else 'Ver en temario'); b.setToolTip('Consultar coincidencias y referencias del temario')
        b.setEnabled(bool(q or link));
        def open_ref():
            from .topic_match_ui import consult
            latest=storage.topic_links(aid).get(aid,{}).get(row.number) if aid is not None else link
            consult(parent,storage,q,row.solution,answer_text(config,row,originals or {}),aid,row.number,latest)
            if aid is not None:
                current=storage.topic_links(aid).get(aid,{}).get(row.number); b.setText(current['topic_name'] if current else 'Ver en temario')
        b.clicked.connect(open_ref); return b
    if not link:
        b.setEnabled(False); b.setToolTip('Pendiente de vincular con los enunciados y el temario')
    else:
        b.setText(link['topic_name']); b.setToolTip('Consultar el tema vinculado'); b.clicked.connect(lambda checked=False:show_topic_reference(parent,link))
    return b


def show_topic_reference(parent,link):
    dlg=QDialog(parent); dlg.setWindowTitle('Tema vinculado'); dlg.resize(500,220); l=QVBoxLayout(dlg)
    l.addWidget(text(link['topic_name'],'heading',True)); l.addWidget(text(link.get('reference') or 'Referencia documental pendiente.','muted',True)); l.addStretch(); l.addWidget(action('‹ Volver',dlg.reject),0,ALIGN.AlignLeft); dlg.exec()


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
        filters.addWidget(self.metric,1); self.search=search('Buscar simulacro…',self.fill); filters.addWidget(self.search,2); l.addLayout(filters)
        self.table=QTableWidget(0,7); self.table.setHorizontalHeaderLabels(['Simulacro','Fecha','Pregunta','Solución','Mi respuesta','Resultado','Ver en temario']); self.table.verticalHeader().hide(); self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); self.table.setAlternatingRowColors(True); self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch); self.table.verticalHeader().setDefaultSectionSize(40); l.addWidget(self.table,1); self.metric.currentIndexChanged.connect(self.fill); self.fill()
    def fill(self,*_):
        if not hasattr(self,'table'): return
        rows=[r for r in self.rows if (not self.metric.currentData() or r.row.status==self.metric.currentData()) and matches(self.search.text(),r.attempt.config.name)]
        self.table.setRowCount(0); self.table.setRowCount(len(rows))
        storage=getattr(self.parent(),'storage',None); all_links=storage.topic_links() if storage else {}; q_cache={}
        for i,r in enumerate(rows):
            a=r.attempt; q=r.row
            for j,value in enumerate((a.config.name,a.stamp.strftime('%d/%m/%Y'),q.number,q.solution,answer_text(a.config,q,a.originals),q.status+(f' · sustituye a {q.replaces}' if q.replaces else ''))):
                item=QTableWidgetItem(value); item.setToolTip(value); self.table.setItem(i,j,item)
            if storage and a.id not in q_cache: q_cache[a.id]=saved_questions(storage,a.id)
            link=all_links.get(a.id,{}).get(q.number) if storage else {'topic_name':r.topic_name,'reference':r.reference}
            self.table.setCellWidget(i,6,topic_reference_button(self,link,storage,a.id,q_cache.get(a.id,{}).get(q.number),q,a.config,a.originals))
