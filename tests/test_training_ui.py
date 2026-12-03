import os,unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
from dataclasses import asdict
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from PySide6.QtWidgets import QApplication,QPushButton,QRadioButton,QMessageBox,QToolButton,QDialog
    HAS_QT=True
except ImportError: HAS_QT=False

@unittest.skipUnless(HAS_QT,'PySide6 no disponible')
class TrainingUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        # Fail on unexpected warning dialogs instead of waiting for a human in CI.
        guard=patch.object(QMessageBox,'warning',side_effect=AssertionError('Aviso inesperado en prueba de Entrenamiento'))
        self.addCleanup(guard.stop); guard.start()
    def test_training_flow_and_history(self):
        from agora.ui import MainWindow
        from agora.storage import Storage
        from agora.grading import ExamConfig
        from agora.questionnaires import QuestionnaireLibrary,Question
        from agora.progress_ui import MetricButton,QuestionReview
        with TemporaryDirectory() as d:
            s=Storage(d); c=ExamConfig(name='Original',questions=2,reserves=0)
            qs=[Question(str(i),f'Pregunta original {i}',{'A':'Alfa','B':'Beta','C':'Gamma'},'Página 1') for i in (1,2)]
            ref=QuestionnaireLibrary(s).archive('Examen.pdf',b'examen',qs,[])
            s.save_attempt(dict(config=asdict(c),key=['A','B'],answers=['A','C'],key_source='oficial.pdf',questionnaire_ref=ref,mode='manual',corrected=True,stage=3))
            w=MainWindow(s); w.show(); w.go('training'); self.app.processEvents(); t=w.training_page
            try:
                with patch('agora.training_ui.sync_topics_visible'):
                    next(b for b in t.findChildren(QToolButton) if b.accessibleName()=='Realizar simulacro' and b.isVisible()).click()
                self.assertEqual(t.count.value(),2); self.assertEqual(t.count_limit.text(),'máx.'); self.assertEqual(t.count.width(),130); self.assertEqual(t.reserve.width(),130); t.reserve.setValue(1); self.assertEqual(t.count.value(),1); t.reserve.setValue(0); self.assertEqual(t.count.value(),2); t.name.setText('Mi práctica'); self.assertTrue(t.start.isEnabled()); t.start.click(); self.app.processEvents(); self.assertEqual(t.payload['config']['name'],'Mi práctica')
                self.assertEqual(len([b for b in t.findChildren(QPushButton) if b.objectName()=='trainingCircle' and b.isVisible()]),2)
                radio=next(b for b in t.findChildren(QRadioButton) if b.isVisible()); radio.click(); self.assertEqual(t.payload['answers'][0],'A')
                t.move(1); t.answer('-'); self.assertEqual(t.store.entries(),[]); self.assertTrue(t.save_progress()); self.assertEqual(t.store.entries()[0][2]['answers'],['A','-'])
                with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes): t.correct()
                self.assertTrue(t.store.entries()[0][2]['corrected']); self.assertEqual(len(s.attempts()),1); self.app.processEvents()
                button=next(b for b in t.findChildren(MetricButton) if b.property('metric')=='blank' and b.isVisible())
                def check_review(dlg):
                    self.assertIn('Sin tema vinculado',dlg.topic_label.text()); return 0
                with patch.object(QuestionReview,'exec',check_review): button.click()
                t.history(); self.app.processEvents(); self.assertTrue(any(b.text()=='Abrir' and b.isVisible() for b in t.findChildren(QPushButton)))
            finally: t.draft=None; w.close(); w.deleteLater(); self.app.processEvents()

    def test_topic_picker_search_keeps_selection(self):
        from agora.training_ui import TopicPicker
        from PySide6.QtCore import Qt
        topics=[dict(id='a',name='Astronomía',number='23'),dict(id='b',name='Derecho',number='25'),dict(id='c',name='Salud',number='56')]
        dlg=TopicPicker(None,topics,{'a'},{'a':23,'b':1,'c':0,'':19}); dlg.show(); self.app.processEvents()
        try:
            self.assertTrue(dlg.items['a'].isChecked()); self.assertEqual(dlg.items['a'].count_label.text(),'23 preguntas'); self.assertEqual(dlg.items['b'].count_label.text(),'1 pregunta'); self.assertEqual(dlg.items['c'].count_label.text(),'0 preguntas'); self.assertIn('23 preguntas disponibles',dlg.summary.text()); dlg.query.setText('derecho')
            self.assertTrue(dlg.items['a'].isHidden()); self.assertFalse(dlg.items['b'].isHidden())
            dlg.items['b'].click(); self.assertEqual(dlg.selected,{'a','b'}); self.assertIn('24 preguntas disponibles',dlg.summary.text())
            dlg.query.clear(); self.assertFalse(dlg.items['a'].isHidden()); self.assertTrue(dlg.items['a'].isChecked())
            dlg.general(); self.assertEqual(dlg.selected,set()); self.assertEqual(dlg.result(),QDialog.DialogCode.Accepted)
        finally: dlg.close(); dlg.deleteLater(); self.app.processEvents()
    def test_question_picker_and_progress(self):
        from agora.training_ui import QuestionPicker
        from agora.grading import ExamConfig
        from PySide6.QtCore import QUrl
        p=dict(config=asdict(ExamConfig(questions=35,reserves=1)),answers=['A','-','X']+['']*33)
        dlg=QuestionPicker(None,p,True); self.assertIn('Preguntas sin responder (33)',dlg.browser.toPlainText()); self.assertIn('Preguntas marcadas en blanco (1)',dlg.browser.toPlainText()); dlg.pick_link(QUrl('q:35')); self.assertEqual(dlg.target,35)
        jump=QuestionPicker(None,p); jump.query.setText('R1'); self.assertTrue(jump.list.item(0).isHidden()); self.assertFalse(jump.list.item(35).isHidden()); jump.pick(jump.list.item(35)); self.assertEqual(jump.target,35)
    def test_topic_changes_in_viewer(self):
        from agora.progress_ui import QuestionReview
        from agora.grading import ExamConfig,evaluate
        c=ExamConfig(questions=2,reserves=0); dlg=QuestionReview(None,c,evaluate(c,'AA','AA'),{},'correct',topic_names={'1':'Tema 23','2':'Tema 56'}); self.assertEqual(dlg.topic_label.text(),'Tema 23'); self.assertIn('font-size:19px',dlg.topic_label.styleSheet()); dlg.next.click(); self.assertEqual(dlg.topic_label.text(),'Tema 56'); dlg.close()

    def test_leave_and_continue_only_saved_drafts(self):
        from agora.ui import MainWindow
        from agora.storage import Storage
        from agora.training import generate
        from agora.grading import ExamConfig
        with TemporaryDirectory() as d:
            w=MainWindow(Storage(d)); w.show(); w.go('training'); t=w.training_page; self.app.processEvents()
            def payload():
                item=dict(question=dict(number='1',stem='Enunciado',options={'A':'Alfa','B':'Beta','C':'Gamma'},reference=''),solution='A',status='Acierto',topic_id='',topic_name='',source_attempt=1)
                return generate([item],ExamConfig(questions=1,reserves=0))
            def tile(): return any(b.accessibleName()=='Continuar simulacro' and b.isVisible() for b in t.findChildren(QToolButton))
            def choice(title):
                # Use the actual modal dialog and activate a real button.
                from PySide6.QtCore import QTimer
                original=QMessageBox.exec
                def exec_box(box):
                    # Fail deterministically if the expected button is absent or
                    # the event loop does not activate it. Never leave CI in exec().
                    matches=[b for b in box.buttons() if b.text()==title]
                    self.assertEqual(len(matches),1,f'Botón esperado: {title}')
                    watchdog=QTimer(box); watchdog.setSingleShot(True)
                    watchdog.timeout.connect(box.reject); watchdog.start(3000)
                    QTimer.singleShot(0,matches[0].click)
                    try: result=original(box)
                    finally: watchdog.stop()
                    self.assertIs(box.clickedButton(),matches[0],f'No se activó {title}')
                    return result
                return patch.object(QMessageBox,'exec',exec_box)
            try:
                self.assertFalse(tile()); t.open(None,payload()); t.answer('A')
                with choice('Cancelar'): w.go('home')
                self.assertIs(w.stack.currentWidget(),w.pages['training']); self.assertEqual(t.payload['answers'],['A'])
                with choice('Salir sin guardar'): t.home()
                self.app.processEvents(); self.assertEqual(t.store.entries(),[]); self.assertFalse(tile())
                t.open(None,payload()); t.answer('A')
                with choice('Guardar y salir'): w.go('home')
                w.go('training'); self.app.processEvents(); self.assertTrue(tile()); self.assertEqual(t.store.entries()[0][2]['answers'],['A'])
                sid,_,p=t.store.entries()[0]; t.open(sid,p); t.answer('-')
                with choice('Salir sin guardar'): t.home()
                self.app.processEvents(); self.assertTrue(tile()); self.assertEqual(t.store.entries()[0][2]['answers'],['A'])
            finally: t.draft=None; w.close(); w.deleteLater(); self.app.processEvents()

    def test_range_warning_and_no_generation(self):
        from agora.training_ui import TrainingSpinBox
        spin=TrainingSpinBox(1,5,5); spin.lineEdit().setText('20')
        with patch.object(QMessageBox,'warning') as warning:
            self.assertFalse(spin.valid_for_generation()); self.app.processEvents(); warning.assert_called_once(); self.assertIn('entre 1 y 5',warning.call_args.args[2]); self.assertEqual(spin.value(),5)
        self.assertTrue(spin.valid_for_generation())
