import os,unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
from dataclasses import asdict
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from PySide6.QtWidgets import QApplication,QPushButton,QRadioButton,QMessageBox
    HAS_QT=True
except ImportError: HAS_QT=False

@unittest.skipUnless(HAS_QT,'PySide6 no disponible')
class TrainingUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app=QApplication.instance() or QApplication([])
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
                    next(b for b in t.findChildren(QPushButton) if b.text()=='Realizar simulacro' and b.isVisible()).click()
                t.count.setValue(2); self.assertTrue(t.start.isEnabled()); t.start.click(); self.app.processEvents()
                radio=next(b for b in t.findChildren(QRadioButton) if b.isVisible()); radio.click(); self.assertEqual(t.payload['answers'][0],'A')
                t.move(1); t.answer('-'); self.assertEqual(t.store.entries()[0][2]['answers'],['A','-'])
                with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes): t.correct()
                self.assertTrue(t.store.entries()[0][2]['corrected']); self.assertEqual(len(s.attempts()),1); self.app.processEvents()
                button=next(b for b in t.findChildren(MetricButton) if b.property('metric')=='blank' and b.isVisible())
                with patch.object(QuestionReview,'exec',return_value=0) as review: button.click(); review.assert_called_once()
                t.history(); self.app.processEvents(); self.assertTrue(any(b.text()=='Abrir' and b.isVisible() for b in t.findChildren(QPushButton)))
            finally: w.close(); w.deleteLater(); self.app.processEvents()
