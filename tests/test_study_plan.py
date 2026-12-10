import tempfile,unittest
from datetime import date,timedelta
from agora.study_plan import StudyPlan,groups,REVIEW_INTERVALS
from agora.storage import Storage
from agora.topics import TopicLibrary
from test_topics import word

class PlanTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup); self.storage=Storage(tmp.name); self.lib=TopicLibrary(self.storage); self.plan=StudyPlan(self.storage); self.topic=self.lib.add('T1.docx',word('Tema 1','Contenido'),'Tema 1','1'); self.day=date(2026,12,10)
    def test_schedule_and_reopen(self):
        a=self.plan.add(self.topic,self.day,30,True); self.assertEqual(len(groups(self.plan.entries(),self.day)['Hoy y atrasadas']),1)
        self.assertTrue(self.plan.complete(a,self.day)); self.assertFalse(self.plan.complete(a,self.day)); rows=StudyPlan(Storage(self.storage.directory)).entries(); self.assertEqual(len(rows),6); self.assertEqual([r['due'] for r in rows if r['kind']=='Repasar'],[(self.day+timedelta(days=n)).isoformat() for n in REVIEW_INTERVALS]); self.assertEqual(len(groups(rows,self.day)['Completadas']),1)
    def test_reschedule_and_delete_are_independent(self):
        a=self.plan.add(self.topic,self.day,30); b=self.plan.add(self.topic,self.day,20,False,'Repasar'); self.assertTrue(self.plan.reschedule(a,self.day+timedelta(days=2))); self.assertTrue(self.plan.delete(b)); self.assertEqual(len(self.plan.entries()),1); self.assertEqual(len(self.lib.entries()),1)
    def test_topic_rename_and_delete(self):
        a=self.plan.add(self.topic,self.day,20); self.lib.edit(self.topic,'Nombre nuevo'); self.assertEqual(self.plan.entries()[0]['name'],'Nombre nuevo'); self.lib.delete(self.topic); self.assertIsNone(self.plan.entries()[0]['name']); self.assertRaises(ValueError,self.plan.complete,a,self.day)
    def test_validation(self):
        self.assertRaises(ValueError,self.plan.add,'missing',self.day,30); self.assertRaises(ValueError,self.plan.add,self.topic,self.day,0); self.assertRaises(ValueError,self.plan.add,self.topic,self.day,30,False,'otro'); self.assertEqual(self.plan.entries(),[])
    def test_no_spaced_reviews_when_disabled(self):
        a=self.plan.add(self.topic,self.day,30,False); self.plan.complete(a,self.day); self.assertEqual(len(self.plan.entries()),1)

import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from PySide6.QtWidgets import QApplication,QDialog,QPushButton
    HAS_QT=True
except ImportError: HAS_QT=False
@unittest.skipUnless(HAS_QT,'PySide6 no disponible')
class PlanUITests(unittest.TestCase):
    def test_page_navigation_and_plan_dialog(self):
        from agora.ui import MainWindow
        from agora.study_plan_ui import PlanDialog
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as d:
            storage=Storage(d); lib=TopicLibrary(storage); tid=lib.add('T1.docx',word('Tema 1','Contenido'),'Tema 1','1'); w=MainWindow(storage)
            try:
                w.show(); w.go('plan'); app.processEvents(); self.assertIs(w.stack.currentWidget(),w.pages['plan']); dlg=PlanDialog(w,lib.entries()); dlg.query.setText('Tema 1'); self.assertEqual(dlg.items.count(),1); dlg.items.setCurrentRow(0); dlg.validate(); self.assertEqual(dlg.result(),QDialog.DialogCode.Accepted); w.plan_page.store.add(*dlg.values); w.plan_page.refresh(); self.assertIn('1 actividad pendiente',w.plan_page.summary.text()); dlg.deleteLater()
            finally: w.close(); w.deleteLater(); app.processEvents()
