import os,unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from agora.training_clock import TrainingClock,duration_text

class ClockTests(unittest.TestCase):
    def test_active_time_pause_resume_and_restore(self):
        time=[0]
        now=lambda:time[0]*1_000_000_000
        p={}
        c=TrainingClock(p,now); time[0]=13
        c.toggle(); time[0]=313; c.snapshot(p)
        self.assertEqual(p,{'elapsed_ms':13000,'clock_paused':True})
        c=TrainingClock(p,now); time[0]=999; self.assertEqual(c.elapsed_ms,13000)
        c.toggle(); time[0]=1004; c.suspend(); c.snapshot(p)
        self.assertEqual(duration_text(p),'00:00:18')
        time[0]=6000
        c=TrainingClock(p,now); self.assertTrue(c.running); time[0]+=2
        self.assertEqual(c.elapsed_ms,20000)
        self.assertEqual(duration_text({}),'No registrado')
        self.assertEqual(duration_text({'elapsed_ms':360001000}),'100:00:01')

    def test_correction_pause_and_history(self):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication,QMessageBox,QLabel
        from agora.ui import MainWindow
        from agora.storage import Storage
        from agora.training import generate
        from agora.grading import ExamConfig
        app=QApplication.instance() or QApplication([])
        time=[0]
        with TemporaryDirectory() as d,patch('agora.training_clock.monotonic_ns',lambda:time[0]*1_000_000_000):
            w=MainWindow(Storage(d)); w.show(); w.go('training'); t=w.training_page
            item=dict(question=dict(number='1',stem='Enunciado',options={'A':'Alfa','B':'Beta','C':'Gamma'},reference=''),solution='A',status='Acierto',topic_id='',topic_name='',source_attempt=1)
            try:
                t.open(None,generate([item],ExamConfig(questions=1,reserves=0)))
                self.assertTrue(t.clock.running); time[0]=6; t.clock_tick()
                self.assertEqual(t.store.entries()[0][2]['elapsed_ms'],6000)
                t.answer('A'); t.clock_button.click(); time[0]=60; t.clock_tick()
                self.assertEqual(t.clock_label.text(),'00:00:06')
                w.go('home'); time[0]=100; w.go('training')
                sid,_,p=t.store.entries()[0]; t.open(sid,p)
                self.assertFalse(t.clock.running); t.clock_button.click(); time[0]=105
                def cancel(*args):
                    time[0]=115; return QMessageBox.StandardButton.No
                with patch.object(QMessageBox,'question',side_effect=cancel): t.correct()
                self.assertTrue(t.clock.running); time[0]=122
                def confirm(*args):
                    time[0]=150; return QMessageBox.StandardButton.Yes
                with patch.object(QMessageBox,'question',side_effect=confirm): t.correct()
                p=t.store.entries()[0][2]
                self.assertTrue(p['corrected']); self.assertEqual(p['elapsed_ms'],18000)
                self.assertFalse(t.clock_timer.isActive())
                app.processEvents()
                self.assertTrue(any('00:00:18' in a.text() for a in t.findChildren(QLabel) if a.isVisible()))
                t.history(); app.processEvents()
                self.assertTrue(any('00:00:18' in a.text() for a in t.findChildren(QLabel) if a.isVisible()))
            finally:
                t.draft=None; t.clock_timer.stop(); w.close(); w.deleteLater(); app.processEvents()
