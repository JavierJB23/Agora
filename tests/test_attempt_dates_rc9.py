import unittest
from datetime import date
from tempfile import TemporaryDirectory
from PySide6.QtCore import QDate
from PySide6.QtWidgets import QApplication,QTableWidget
from agora.attempt_dates import performed_value,history_date
from agora.progress import completed_attempts,filter_attempts,trend
from agora.grading import ExamConfig
from agora.storage import Storage
from agora.ui import MainWindow
from test_progress import attempt

class ActualDateTests(unittest.TestCase):
    def test_chronology_uses_exam_date(self):
        c=ExamConfig(name='Simulacro',questions=2,reserves=0)
        a=attempt(1,'2026-12-20T12:00:00+00:00',c,'AB','AB',performed_on='2026-09-10')
        b=attempt(2,'2026-12-01T12:00:00+00:00',c,'AB','AC',performed_on='2026-11-20')
        old=attempt(3,'2026-12-01T12:00:00+00:00',c,'AB','AC')
        rows=completed_attempts([b,old,a])
        self.assertEqual([x.id for x in rows],[1,2,3])
        self.assertEqual(rows[0].date_label,'10/09/2026')
        self.assertEqual(rows[2].date_label,'Sin fecha')
        self.assertEqual([x.id for x in filter_attempts(rows,40,today=date(2026,12,5))],[2,3])
        self.assertEqual(trend(rows,'month')[0][0],'09/2026')
        self.assertIsNone(performed_value({'performed_on':'2026-02-31'}))
        self.assertEqual(history_date(a[1],a[2]),'10/09/2026')

    def test_edit_completed_attempt_in_both_correctors(self):
        app=QApplication.instance() or QApplication([])
        for mode in ('manual','automatic'):
            with self.subTest(mode=mode),TemporaryDirectory() as d:
                s=Storage(d); c=ExamConfig(name='Original',questions=2,reserves=0)
                data=attempt(1,'2026-12-20T12:00:00+00:00',c,'AB','AC',mode=mode)[2]
                aid=s.save_attempt(data)
                w=MainWindow(s); pg=getattr(w,mode)
                self.assertTrue(pg.open_saved(aid)); pg.move_stage(0)
                self.assertFalse(pg.date_enabled.isChecked())
                pg.date_enabled.setChecked(True); pg.exam_date.setDate(QDate(2025,9,23))
                pg.name.setText('Renamed')
                saved=s.load_attempt(aid)
                self.assertEqual(saved['performed_on'],'2025-09-23')
                self.assertEqual(saved['answers'],list('AC'))
                self.assertTrue(saved['corrected'])
                self.assertEqual(len(s.attempts()),1)
                w.progress_page.refresh()
                tables=w.progress_page.findChildren(QTableWidget)
                self.assertTrue(any(t.rowCount() and t.item(0,0) and t.item(0,0).text()=='23/09/2025' for t in tables))
                pg.reset_state(); self.assertTrue(pg.open_saved(aid))
                self.assertEqual(pg.exam_date.date(),QDate(2025,9,23))
                pg.date_enabled.setChecked(False)
                self.assertNotIn('performed_on',s.load_attempt(aid))
                self.assertTrue(s.load_attempt(aid)['corrected'])
                w.close(); w.deleteLater(); app.processEvents()
