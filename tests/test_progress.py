import unittest
from dataclasses import asdict
from fractions import Fraction
from datetime import date
from agora.grading import ExamConfig,evaluate
from agora.progress import completed_attempts,filter_attempts,summarize,trend,metric_rows,answer_text,matches,METRICS


def attempt(aid,stamp,config,key,answers,**kw):
    d=dict(config=asdict(config),key=list(key),answers=list(answers),key_source='sol.pdf',corrected=True,mode='manual',stage=3); d.update(kw)
    return aid,stamp,d

class ProgressTests(unittest.TestCase):
    def setUp(self):
        c=ExamConfig(name='Simulacro Ágora',questions=3,reserves=2,maximum='20')
        self.a=attempt(1,'2026-11-10T12:00:00+00:00',c,'ABCAB','AX-AB',annul_originals={'1':'C'})
        c2=ExamConfig(name='Simulacro 24',questions=2,reserves=0,maximum='10')
        self.b=attempt(2,'2026-11-20T12:00:00+00:00',c2,'AB','AC',mode='automatic')
        self.d=attempt(3,'2026-11-21T12:00:00+00:00',c2,'AB','A ',corrected=False,stage=2)
    def test_complete_only_and_normalized_stats(self):
        a=completed_attempts([self.b,self.d,self.a]); self.assertEqual([x.id for x in a],[1,2]); self.assertEqual(a[0].normalized_grade,Fraction(20,3)); self.assertEqual(a[1].normalized_grade,Fraction(10,3)); s=summarize(a)
        self.assertEqual(s['counts'],(3,1,1)); self.assertEqual(s['mean'],5); self.assertEqual(s['delta'],Fraction(-10,3)); self.assertEqual(s['best'],Fraction(20,3)); self.assertEqual(s['worst'],Fraction(10,3))
    def test_metric_rows_consistent_with_grade(self):
        a=completed_attempts([self.a])[0]; r=a.result
        for _,metric,_ in METRICS: self.assertEqual(len(metric_rows(r,metric)),getattr(r,metric))
        self.assertEqual([r.number for r in metric_rows(r,'correct')],['1','R1']); self.assertEqual(metric_rows(r,'reserve_used')[0].replaces,'2'); self.assertEqual(answer_text(a.config,metric_rows(r,'annulled')[0],a.originals),'Anulada · C')
        self.assertNotIn('R2',[r.number for r in metric_rows(r,'effective')])
    def test_period_mode_query_and_grouping(self):
        a=completed_attempts([self.a,self.b]); self.assertEqual([x.id for x in filter_attempts(a,7,today=date(2026,11,25))],[2]); self.assertEqual([x.id for x in filter_attempts(a,mode='manual',query='agora SIMULACRO')],[1]); self.assertEqual(len(trend(a,'week')),2); self.assertEqual(trend(a,'month'),[('11/2026',5)]); self.assertTrue(matches('temas agóra','Ágora','TEMAS 59'))
    def test_empty_and_undefined_grade(self):
        c=ExamConfig(questions=1,reserves=0); a=completed_attempts([attempt(1,'2026-11-10T12:00:00+00:00',c,'X','A')]); self.assertEqual(summarize(a)['count'],1); self.assertIsNone(summarize(a)['mean']); self.assertEqual(trend(a),[]); self.assertEqual(summarize([])['counts'],(0,0,0)); self.assertIsNone(summarize([])['delta'])
    def test_uncorrected_or_pending_form_excluded(self):
        a=list(self.a); a[2]=dict(a[2],form={'name':'Sin guardar'}); self.assertEqual(completed_attempts([a,self.d]),[])
    def test_updated_and_deleted_records_do_not_duplicate(self):
        from tempfile import TemporaryDirectory
        from agora.storage import Storage
        with TemporaryDirectory() as d:
            storage=Storage(d); aid=storage.save_attempt(self.a[2]); self.assertEqual(summarize(completed_attempts(storage.attempts()))['count'],1)
            changed=dict(self.a[2],answers=list('ABCAB'),annul_originals={}); storage.save_attempt(changed,aid); a=completed_attempts(storage.attempts()); self.assertEqual(len(a),1); self.assertEqual(a[0].normalized_grade,10)
            storage.delete_attempt(aid); self.assertEqual(completed_attempts(storage.attempts()),[])

try:
    from PySide6.QtWidgets import QApplication,QPushButton
    HAS_QT=True
except ImportError: HAS_QT=False

@unittest.skipUnless(HAS_QT,'PySide6 no disponible')
class ProgressUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen'); cls.app=QApplication.instance() or QApplication([])
    def test_review_is_read_only_and_search(self):
        from tempfile import TemporaryDirectory
        from agora.storage import Storage
        from agora.ui import MainWindow
        from agora.progress_ui import QuestionReview
        from unittest.mock import patch
        c=ExamConfig(name='Prueba Ágora',questions=3,reserves=1)
        with TemporaryDirectory() as d:
            storage=Storage(d); aid=storage.save_attempt(attempt(1,'2026-11-10T12:00:00+00:00',c,'ABCA','AX-A',annul_originals={'1':'B'})[2]); before=storage.load_attempt(aid)
            w=MainWindow(storage); w.show(); w.go('errors'); self.app.processEvents(); review=w.review_page; review.search.setText('inexistente'); self.assertFalse(any(b.text()=='Abrir' and b.isVisible() for b in review.findChildren(QPushButton))); review.search.setText('agora'); self.app.processEvents()
            next(b for b in review.findChildren(QPushButton) if b.text()=='Abrir' and b.isVisible()).click(); self.app.processEvents(); self.assertEqual(review.selected,aid)
            self.assertEqual(set(review.metric_buttons),{k for _,k,_ in METRICS})
            with patch.object(QuestionReview,'exec',return_value=0) as run: review.metric_buttons['correct'].click(); run.assert_called_once()
            self.assertEqual(storage.load_attempt(aid),before)
            w.go('progress'); self.app.processEvents(); w.progress_page.refresh(); self.app.processEvents(); w.close(); w.deleteLater(); self.app.processEvents()
    def test_question_view_navigation_and_filters(self):
        from agora.progress_ui import QuestionReview
        from PySide6.QtWidgets import QWidget
        c=ExamConfig(questions=3,reserves=1); r=evaluate(c,'ABCA','AX-A'); parent=QWidget(); dlg=QuestionReview(parent,c,r,{'1':'B'},'correct')
        self.assertEqual(dlg.counter.text(),'1/2'); self.assertEqual(dlg.heading.text(),'Pregunta 1'); self.assertFalse(dlg.previous.isEnabled()); self.assertTrue(dlg.next.isEnabled())
        dlg.next.click(); self.assertEqual(dlg.counter.text(),'2/2'); self.assertEqual(dlg.heading.text(),'Pregunta R1'); self.assertFalse(dlg.next.isEnabled()); self.assertIn('Sustituye a 2',dlg.context.text()); dlg.previous.click(); self.assertEqual(dlg.counter.text(),'1/2'); dlg.close(); parent.close()
