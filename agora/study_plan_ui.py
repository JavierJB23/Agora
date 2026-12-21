"""Study plan UI, consistent with the existing local library."""
from datetime import date
from PySide6.QtCore import Qt,QDate
from PySide6.QtWidgets import (QWidget,QDialog,QVBoxLayout,QHBoxLayout,QFormLayout,QDateEdit,QCheckBox,QMessageBox,QListWidget,QListWidgetItem,QLineEdit)
from .controls import SafeComboBox,SafeSpinBox,order_combo
from .list_order import sort_records
from .progress_ui import text,action,panel,clear
from .topics import TopicLibrary
from .study_plan import StudyPlan,groups
from .progress import matches

class CalendarDate(QDateEdit):
    def __init__(self, value=None):
        super().__init__(QDate.fromString((value or date.today()).isoformat(),'yyyy-MM-dd'))
        self.setCalendarPopup(True); self.setDisplayFormat('dd/MM/yyyy')
    def wheelEvent(self,event): event.ignore()
    def day(self): return date.fromisoformat(self.date().toString('yyyy-MM-dd'))

class PlanDialog(QDialog):
    def __init__(self,parent,topics):
        super().__init__(parent); self.setWindowTitle('Planificar estudio'); self.resize(620,520)
        root=QVBoxLayout(self); root.addWidget(text('Planificar estudio','heading'))
        self.query=QLineEdit(); self.query.setPlaceholderText('Buscar tema…'); bar=QHBoxLayout(); bar.addWidget(self.query,1); bar.addWidget(text('Ordenar por')); self.sort=order_combo('number',topics=True,changed=lambda *_:self.filter(self.query.text())); bar.addWidget(self.sort); root.addLayout(bar)
        self.items=QListWidget(); self.items.setWordWrap(True); self.items.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); root.addWidget(self.items,1)
        self.topics=topics
        self.query.textChanged.connect(self.filter); self.filter('')
        form=QFormLayout(); self.when=CalendarDate(); form.addRow('Fecha',self.when)
        self.kind=SafeComboBox(); self.kind.addItems(['Estudiar','Repasar']); form.addRow('Actividad',self.kind)
        self.minutes=SafeSpinBox(); self.minutes.setRange(1,1440); self.minutes.setValue(30); form.addRow('Minutos',self.minutes); root.addLayout(form)
        self.spaced=QCheckBox('Programar repasos a 1, 3, 7, 14 y 30 días al completar el estudio'); self.spaced.setChecked(True); root.addWidget(self.spaced)
        self.kind.currentTextChanged.connect(lambda value:self.spaced.setEnabled(value=='Estudiar'))
        row=QHBoxLayout(); row.addWidget(action('Cancelar',self.reject)); row.addWidget(action('Guardar actividad',self.validate,'primary')); root.addLayout(row)
    def filter(self,value):
        old=self.items.currentItem(); tid=old.data(Qt.ItemDataRole.UserRole) if old else None
        self.items.clear()
        for t in sort_records(self.topics,self.sort.currentData(),lambda t:t['name'],lambda t:t.get('created')):
            if matches(value,t['name'],t['number'],t['category']):
                title=(f"Tema {t['number']} · " if t['number'] and not t['name'].casefold().startswith('tema '+t['number']) else '')+t['name']
                item=QListWidgetItem(title); item.setData(Qt.ItemDataRole.UserRole,t['id']); self.items.addItem(item)
                if t['id']==tid: self.items.setCurrentItem(item)
    def validate(self):
        item=self.items.currentItem()
        if not item: QMessageBox.warning(self,'Plan de estudio','Selecciona un tema.'); return
        self.values=(item.data(Qt.ItemDataRole.UserRole),self.when.day(),self.minutes.value(),self.spaced.isChecked(),self.kind.currentText()); self.accept()

class StudyPlanPage(QWidget):
    def __init__(self,window):
        super().__init__(window); self.window_ref=window; self.store=StudyPlan(window.storage); self.lib=TopicLibrary(window.storage)
        root=QVBoxLayout(self); root.setContentsMargins(0,0,0,0)
        root.addWidget(action('‹ Volver al inicio',lambda:window.go('home')),0,Qt.AlignmentFlag.AlignLeft); root.addWidget(text('Plan de estudio','heading'))
        row=QHBoxLayout(); row.addWidget(action('Planificar actividad',self.add,'primary')); row.addStretch(); root.addLayout(row)
        self.summary=text('','tileTitle',True); root.addWidget(self.summary)
        self.content=QVBoxLayout(); root.addLayout(self.content); root.addStretch(); self.refresh()
    def refresh(self,*_):
        clear(self.content); rows=self.store.entries(); sections=groups(rows)
        due=sections['Hoy y atrasadas']; self.summary.setText(f"{len(due)} {'actividad pendiente' if len(due)==1 else 'actividades pendientes'} para hoy o atrasadas · {sum(r['minutes'] for r in due)} min")
        for section,items in sections.items():
            box=panel(self.content); box.addWidget(text(f'{section} · {len(items)}','tileTitle'))
            if not items: box.addWidget(text('No hay actividades.','muted')); continue
            for r in items:
                h=QHBoxLayout(); info=QVBoxLayout(); title=r['name'] or 'Tema eliminado de la biblioteca'; info.addWidget(text(title,'tileTitle',True)); day=date.fromisoformat(r['due']).strftime('%d/%m/%Y'); meta=f"{r['kind']} · {day} · {r['minutes']} min"
                if r['completed']: meta+=' · Completada '+date.fromisoformat(r['completed']).strftime('%d/%m/%Y')
                info.addWidget(text(meta,'muted',True)); h.addLayout(info,1)
                if not r['completed']:
                    b=action('Completar',lambda checked=False,x=r:self.complete(x),'primary'); b.setEnabled(r['name'] is not None); h.addWidget(b)
                    h.addWidget(action('Cambiar fecha',lambda checked=False,x=r:self.reschedule(x),'softAction'))
                h.addWidget(action('Eliminar',lambda checked=False,x=r:self.delete(x),'softAction')); box.addLayout(h)
    def add(self):
        topics=self.lib.entries(sort='number')
        if not topics: QMessageBox.information(self,'Plan de estudio','Importa primero algún tema en Mi temario.'); return
        d=PlanDialog(self,topics)
        if d.exec()==QDialog.DialogCode.Accepted:
            try: self.store.add(*d.values); self.refresh()
            except ValueError as e: QMessageBox.warning(self,'Plan de estudio',str(e))
    def complete(self,r):
        try: self.store.complete(r['id']); self.refresh()
        except ValueError as e: QMessageBox.warning(self,'Plan de estudio',str(e))
    def reschedule(self,r):
        d=QDialog(self); d.setWindowTitle('Cambiar fecha'); l=QVBoxLayout(d); l.addWidget(text(r['name'] or 'Tema eliminado','tileTitle',True)); when=CalendarDate(date.fromisoformat(r['due'])); l.addWidget(when); l.addWidget(action('Guardar',d.accept,'primary')); l.addWidget(action('Cancelar',d.reject))
        if d.exec()==QDialog.DialogCode.Accepted: self.store.reschedule(r['id'],when.day()); self.refresh()
    def delete(self,r):
        if QMessageBox.question(self,'Eliminar actividad','¿Eliminar esta actividad del plan? No se eliminará el tema ni otras actividades.')==QMessageBox.StandardButton.Yes:
            self.store.delete(r['id']); self.refresh()
