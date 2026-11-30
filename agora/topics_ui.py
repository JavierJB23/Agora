"""Study topic library, separate from answer keys and blank sheet models."""
from datetime import datetime
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget,QDialog,QVBoxLayout,QHBoxLayout,QFormLayout,QLineEdit,QLabel,QPlainTextEdit,QMessageBox,QFrame)
from .controls import SafeComboBox
from .progress_ui import text,action,panel,clear,search
from .topics import TopicLibrary,EXTENSIONS,extract_topic,suggest_metadata
from .library_ui import consult_bytes,export_document
from .import_ui import ImportDialog
from .manual import confirm
ALIGN=Qt.AlignmentFlag

class MetadataDialog(QDialog):
    def __init__(self,parent,name,number='',category='',title='Guardar tema'):
        super().__init__(parent); self.setWindowTitle(title); self.resize(520,240)
        l=QVBoxLayout(self); l.addWidget(text(title,'heading')); form=QFormLayout(); l.addLayout(form)
        self.name=QLineEdit(name); self.name.setMaxLength(200); self.number=QLineEdit(number); self.number.setMaxLength(20); self.number.setPlaceholderText('Opcional'); self.category=QLineEdit(category); self.category.setMaxLength(120); self.category.setPlaceholderText('Opcional · Ej. Psicología clínica')
        for label,w in [('Nombre',self.name),('Número de tema',self.number),('Bloque / categoría',self.category)]: form.addRow(label,w)
        h=QHBoxLayout(); h.addWidget(action('Cancelar',self.reject)); h.addWidget(action('Guardar',self.validate,'primary')); l.addLayout(h)
    def validate(self):
        try: self.values=TopicLibrary.metadata(self.name.text(),self.number.text(),self.category.text())
        except ValueError as e: QMessageBox.warning(self,'Datos del tema',str(e)); return
        self.accept()

class TopicTextDialog(QDialog):
    def __init__(self,parent,lib,entry):
        super().__init__(parent); self.lib=lib; self.entry=entry; self.setWindowTitle('Consultar texto del tema'); self.resize(850,690)
        l=QVBoxLayout(self); l.addWidget(text(entry['name'],'heading',True)); self.query=search('Buscar dentro del tema…',self.refresh); l.addWidget(self.query)
        self.info=text('','muted',True); l.addWidget(self.info); self.body=QPlainTextEdit(); self.body.setReadOnly(True); l.addWidget(self.body,1)
        h=QHBoxLayout(); self.prev=action('‹ Anterior',lambda:self.step(-1)); self.next=action('Siguiente ›',lambda:self.step(1)); self.position=text('','muted'); h.addWidget(self.prev); h.addWidget(self.position,1,ALIGN.AlignCenter); h.addWidget(self.next); l.addLayout(h)
        l.addWidget(action('Cerrar',self.accept,'primary')); self.refresh()
    def refresh(self,*_):
        self.rows=self.lib.fragments(self.entry['id'],self.query.text()); self.index=0; self.render()
    def step(self,d): self.index=max(0,min(len(self.rows)-1,self.index+d)); self.render()
    def render(self):
        total=len(self.rows)
        if total and not self.query.text().strip():
            self.prev.setEnabled(False); self.next.setEnabled(False); self.position.setText(f'{total} fragmentos'); self.info.setText('Texto completo extraído'); self.body.setPlainText('\n\n'.join(f'{r.reference}\n{r.text}' for r in self.rows)); return
        self.prev.setEnabled(self.index>0); self.next.setEnabled(self.index+1<total)
        self.position.setText(f'{self.index+1} / {total}' if total else '0 / 0')
        if not total:
            self.info.setText('Sin coincidencias' if self.query.text() else self.entry['detail'] or 'Sin texto extraído'); self.body.clear(); return
        r=self.rows[self.index]; self.info.setText(r.reference); self.body.setPlainText(r.text)

class TopicsPage(QWidget):
    def __init__(self,window):
        super().__init__(window); self.window_ref=window; self.lib=TopicLibrary(window.storage)
        l=QVBoxLayout(self); l.setContentsMargins(0,0,0,0); l.setSpacing(16)
        l.addWidget(action('‹ Volver a Mi temario',lambda:window.library_stack.setCurrentIndex(0)),0,ALIGN.AlignLeft); l.addWidget(text('Mis temas','heading'))
        p=panel(l); bar=QHBoxLayout(); bar.addWidget(action('Importar temas',self.import_topics,'primary')); self.query=search('Buscar tema…',self.refresh); bar.addWidget(self.query,2)
        self.sort=SafeComboBox()
        for title,val in [('Más recientes','new'),('Más antiguos','old'),('Nombre A–Z','az'),('Nombre Z–A','za'),('Número de tema','number')]: self.sort.addItem(title,val)
        bar.addWidget(text('Ordenar por')); bar.addWidget(self.sort); p.addLayout(bar)
        filters=QHBoxLayout(); filters.addWidget(text('Bloque')); self.category=SafeComboBox(); filters.addWidget(self.category,1); filters.addStretch(2); self.count=text('','muted'); filters.addWidget(self.count); p.addLayout(filters)
        self.items=QVBoxLayout(); self.items.setSpacing(9); p.addLayout(self.items); l.addStretch(); self.sort.currentIndexChanged.connect(self.refresh); self.category.currentIndexChanged.connect(self.refresh); self.refresh()
    def import_topics(self):
        d=ImportDialog(self,EXTENSIONS,multiple=True,max_files=20); d.destination_label='Mi temario · Mis temas'
        if d.exec()==QDialog.DialogCode.Accepted: self.receive(d.items)
    def receive(self,items):
        failures=[]
        for filename,data in items:
            try:
                dup=self.lib.duplicate(data)
                if dup: failures.append(f'{filename}: ya guardado como «{dup[1]}».'); continue
                parsed=extract_topic(filename,data); name,number=suggest_metadata(filename,parsed)
                dlg=MetadataDialog(self,name,number,title='Guardar tema')
                if dlg.exec()!=QDialog.DialogCode.Accepted: continue
                self.lib.add(filename,data,*dlg.values,extracted=parsed)
            except Exception as e: failures.append(f'{filename}: {e}')
        self.refresh()
        if failures: QMessageBox.warning(self,'Documentos no importados','\n'.join(failures))
    def refresh(self,*_):
        clear(self.items)
        try:
            all_rows=self.lib.entries(); old=self.category.currentData(); self.category.blockSignals(True); self.category.clear(); self.category.addItem('Todos los bloques',None)
            for c in sorted({r['category'] for r in all_rows if r['category']},key=str.casefold): self.category.addItem(c,c)
            if any(not r['category'] for r in all_rows): self.category.addItem('Sin bloque','')
            idx=self.category.findData(old); self.category.setCurrentIndex(max(0,idx)); self.category.blockSignals(False)
            rows=self.lib.entries(self.query.text(),self.sort.currentData() or 'new',self.category.currentData())
        except Exception as e:
            self.category.blockSignals(False); self.items.addWidget(text('No se pudo consultar la biblioteca: '+str(e),'muted',True)); return
        self.count.setText(f'{len(rows)} / {len(all_rows)} temas')
        if not rows: self.items.addWidget(text('No hay temas que coincidan.' if all_rows else 'Todavía no hay temas guardados.','muted'))
        for r in rows:
            f=QFrame(); f.setObjectName('tile'); h=QHBoxLayout(f); h.setContentsMargins(12,12,12,12); info=QVBoxLayout(); info.addWidget(text(r['name'],'tileTitle',True))
            stamp=datetime.fromisoformat(r['created']).astimezone().strftime('%d/%m/%Y · %H:%M'); meta=' · '.join(x for x in (('Tema '+r['number']) if r['number'] else '',r['category'],f"{r['size']/1048576:.2f} MB",stamp) if x); info.addWidget(text(meta,'muted',True)); info.addWidget(text(r['filename']+' · '+{'ready':'Texto disponible','partial':'Texto parcial','pending':'Texto pendiente'}[r['status']],'muted',True)); h.addLayout(info,1)
            buttons=QVBoxLayout(); a=QHBoxLayout(); b=QHBoxLayout()
            a.addWidget(action('Consultar original',lambda checked=False,x=r:self.original(x),'softAction')); a.addWidget(action('Consultar texto',lambda checked=False,x=r:TopicTextDialog(self,self.lib,x).exec(),'softAction'))
            b.addWidget(action('Descargar',lambda checked=False,x=r:self.download(x),'softAction')); b.addWidget(action('Editar',lambda checked=False,x=r:self.edit(x),'softAction')); b.addWidget(action('Eliminar',lambda checked=False,x=r:self.delete(x),'softAction')); buttons.addLayout(a); buttons.addLayout(b); h.addLayout(buttons); self.items.addWidget(f)
        self.window_ref.library_stack.updateGeometry()
    def original(self,r):
        try: consult_bytes(self,*self.lib.load(r['id']))
        except Exception as e: QMessageBox.warning(self,'No se pudo abrir',str(e))
    def download(self,r):
        try: export_document(self,*self.lib.load(r['id']))
        except Exception as e: QMessageBox.warning(self,'No se pudo descargar',str(e))
    def edit(self,r):
        d=MetadataDialog(self,r['name'],r['number'],r['category'],'Editar tema')
        if d.exec()!=QDialog.DialogCode.Accepted: return
        try: self.lib.edit(r['id'],*d.values); self.refresh()
        except Exception as e: QMessageBox.warning(self,'No se pudo editar',str(e))
    def delete(self,r):
        if not confirm(self,'Eliminar tema',f'Vas a eliminar «{r["name"]}» y su texto guardado en Ágora. Sus vínculos con preguntas se eliminarán, pero no los simulacros ni el archivo original de tu dispositivo. Esta operación no se puede deshacer. ¿Continuar?'): return
        try: self.lib.delete(r['id']); self.refresh()
        except Exception as e: QMessageBox.warning(self,'No se pudo eliminar',str(e))
