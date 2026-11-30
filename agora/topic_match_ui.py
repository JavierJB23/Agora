"""Read-only question consultation, plus explicit confirmation of topic metadata."""
from PySide6.QtCore import Qt, QEventLoop
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QPlainTextEdit,QMessageBox,QInputDialog,QApplication,QProgressDialog)
from .controls import SafeComboBox
from .topics import TopicLibrary
from .topic_match import get_index,assign,unassign,sync_all,sync_attempt


def synchronize(parent,storage,aid=None,force=False):
    QApplication.setOverrideCursor(QCursor(Qt.CursorShape.WaitCursor)); dialog=None
    def progress(name,done,total):
        nonlocal dialog
        if dialog is None:
            dialog=QProgressDialog('Buscando en el temario…','',0,0,parent); dialog.setCancelButton(None); dialog.setWindowTitle('Vinculación de preguntas'); dialog.setWindowModality(Qt.WindowModality.ApplicationModal); dialog.setMinimumDuration(0); dialog.show()
        dialog.setLabelText(f'{name} · {done}/{total} preguntas\nBuscando coincidencias en los documentos importados…')
        QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
    try:
        return sync_all(storage,force,progress) if aid is None else sync_attempt(storage,aid,force=force,progress=progress)
    except Exception as e:
        QMessageBox.warning(parent,'Vinculación de temas','No se pudo completar la búsqueda: '+str(e))
        return 0
    finally:
        if dialog is not None: dialog.close(); dialog.deleteLater()
        QApplication.restoreOverrideCursor()


def consult(parent,storage,q,solution,answer,aid=None,number=None,link=None):
    from .progress_ui import text,action,panel
    from .library_ui import consult_bytes
    number=number or (q.number if q else '')
    lib=TopicLibrary(storage); entries={t['id']:t for t in lib.entries(sort='number')}
    dlg=QDialog(parent); dlg.setWindowTitle('Ver respuesta y temario'); dlg.resize(850,740)
    screen=dlg.screen()
    if screen:
        size=screen.availableGeometry(); dlg.resize(min(850,size.width()-40),min(740,size.height()-70))
    l=QVBoxLayout(dlg); l.addWidget(action('‹ Volver',dlg.reject),0,Qt.AlignmentFlag.AlignLeft); l.addWidget(text('Pregunta '+number,'heading'))
    if aid is not None:
        saved=storage.load_attempt(aid) or {}; l.addWidget(text(saved.get('config',{}).get('name',''),'muted',True))
    body=QPlainTextEdit(); body.setReadOnly(True)
    body.setPlainText(q.stem+'\n\n'+'\n\n'.join(k+'. '+v for k,v in (q.raw_options if q.review and q.raw_options else q.options.items())) if q else 'No hay enunciado importado para esta pregunta.'); l.addWidget(body,2)
    l.addWidget(text('Solución oficial: '+str(solution)+(' · '+q.options.get(solution,'') if q and solution in q.options else ''),'tileTitle',True))
    l.addWidget(text('Mi respuesta: '+str(answer)+(' · '+q.options.get(answer,'') if q and answer in q.options else ''),'muted',True))
    QApplication.setOverrideCursor(QCursor(Qt.CursorShape.WaitCursor))
    try: match=get_index(storage).find(q,solution)
    finally: QApplication.restoreOverrideCursor()
    current=link or (storage.topic_links(aid).get(aid,{}).get(number) if aid is not None else None)
    current=current if current and current['topic_id'] in entries else None
    l.addWidget(text(('Tema vinculado: '+current['topic_name']+(' (automático; revisar contexto)' if current.get('method','').startswith('auto') else ' (confirmado manualmente)')) if current else ('Coincidencia textual fuerte (propuesta)' if match.state=='strong' else 'Propuesta de tema' if match.state=='topic' else 'Sin tema vinculado'),'tileTitle',True))
    l.addWidget(text(match.reason,'muted',True))
    picker=SafeComboBox(); picker.addItem('Selecciona un fragmento del temario…',None)
    # Prefer the stored reference, even if it is no longer among the search candidates.
    candidates=[]
    if current and current.get('reference'):
        for f in lib.fragments(current['topic_id']):
            if f.reference==current['reference']:
                candidates.append((current['topic_id'],f.reference,f.text)); break
    for c in match.candidates:
        if not any(t==c.topic_id and r==c.reference for t,r,_ in candidates): candidates.append((c.topic_id,c.reference,c.excerpt))
    for i,(tid,ref,excerpt) in enumerate(candidates): picker.addItem(entries[tid]['name']+' · '+ref,i)
    l.addWidget(picker); excerpt=QPlainTextEdit(); excerpt.setReadOnly(True); l.addWidget(excerpt,2)
    bar=QHBoxLayout(); original=action('Consultar original',lambda:None,'softAction'); confirm=action('Confirmar este tema y referencia',lambda:None,'primary'); bar.addWidget(original); bar.addWidget(confirm); l.addLayout(bar)
    def selected():
        i=picker.currentData(); return candidates[i] if i is not None else None
    def fill(*_):
        c=selected(); excerpt.setPlainText(c[2] if c else 'No se ha encontrado información suficiente en los temas importados.'); original.setEnabled(bool(c)); confirm.setEnabled(bool(c) and aid is not None)
    def open_original():
        c=selected()
        if c: consult_bytes(dlg,*lib.load(c[0]))
    def store(tid,ref=''):
        try: assign(storage,aid,number,tid,ref); dlg.accept()
        except Exception as e: QMessageBox.warning(dlg,'No se pudo vincular',str(e))
    def choose_manual():
        names=[(f"Tema {t['number']} · " if t['number'] else '')+t['name']+' · '+t['filename'] for t in entries.values()]; ids=list(entries)
        if not names: QMessageBox.information(dlg,'Sin temas','Importa temas desde Mi temario.'); return
        value,ok=QInputDialog.getItem(dlg,'Asignar tema manualmente','Tema (sin afirmar una referencia documental):',names,0,False)
        if not ok: return
        tid=ids[names.index(value)]
        query,ok=QInputDialog.getText(dlg,'Referencia documental opcional','Buscar palabras dentro del tema (vacío para asignar sin referencia):')
        if not ok: return
        if not query.strip(): store(tid); return
        fragments=lib.fragments(tid,query)[:40]
        if not fragments:
            QMessageBox.information(dlg,'Sin coincidencias','No se encontró ese texto. Puedes asignar el tema sin referencia o volver a buscar.'); return
        labels=[f.reference+' · '+f.text[:180].replace('\n',' ') for f in fragments]
        v,ok=QInputDialog.getItem(dlg,'Seleccionar fragmento','Comprueba el fragmento original antes de confirmar:',labels,0,False)
        if ok:
            f=fragments[labels.index(v)]; preview=QDialog(dlg); preview.setWindowTitle(f.reference); pl=QVBoxLayout(preview); preview.resize(720,460); box=QPlainTextEdit(f.text); box.setReadOnly(True); pl.addWidget(box); pl.addWidget(action('Confirmar referencia',preview.accept,'primary')); pl.addWidget(action('Cancelar',preview.reject))
            if preview.exec()==QDialog.DialogCode.Accepted: store(tid,f.reference)
    original.clicked.disconnect(); original.clicked.connect(open_original); confirm.clicked.disconnect(); confirm.clicked.connect(lambda:store(*selected()[:2]) if selected() else None)
    picker.currentIndexChanged.connect(fill); picker.setCurrentIndex(1 if candidates else 0); fill()
    row=QHBoxLayout(); manual=action('Asignar tema manualmente',choose_manual,'softAction'); manual.setEnabled(aid is not None and bool(entries)); row.addWidget(manual)
    def remove_link():
        try: unassign(storage,aid,number); dlg.accept()
        except Exception as e: QMessageBox.warning(dlg,'No se pudo quitar el vínculo',str(e))
    remove=action('Quitar vínculo',remove_link,'softAction'); remove.setEnabled(aid is not None and bool(current)); row.addWidget(remove); l.addLayout(row)
    if aid is None: l.addWidget(text('Guarda el simulacro para confirmar o corregir una asociación. Puedes consultar los fragmentos sin guardarlo.','muted',True))
    l.addWidget(text('Los fragmentos son citas del documento importado, no explicaciones generadas. Verifica si fundamentan la solución oficial.','muted',True)); return dlg.exec()
