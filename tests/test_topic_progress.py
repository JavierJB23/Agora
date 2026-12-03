import unittest
from tempfile import TemporaryDirectory
from dataclasses import asdict
from fractions import Fraction
from agora.grading import ExamConfig
from agora.storage import Storage
from agora.progress import completed_attempts, summarize
from agora.topic_progress import topic_responses, group_topics, topic_counts, topic_accuracy, topic_trend


def payload(name,answers,source='test.pdf'):
    c=ExamConfig(name=name,questions=3,reserves=2)
    return dict(config=asdict(c),key=list('ABCAB'),answers=list(answers),key_source=source,corrected=True,stage=3,mode='manual')


def link(n): return dict(topic_id=str(n),topic_name=f'Tema {n}',reference=f'Página {n}')


class TopicTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.s=Storage(self.tmp.name)
        self.a=self.s.save_attempt(payload('Simulacro 45','AX-AB')); self.b=self.s.save_attempt(payload('Simulacro 7','BBCAB'))
        self.s.replace_topic_links(self.a,{'1':link(7),'2':link(7),'3':link(6),'R1':link(7),'R2':link(7)})
        self.s.replace_topic_links(self.b,{'1':link(7),'2':link(6),'3':link(7),'R1':link(7)})
    def rows(self): return topic_responses(completed_attempts(self.s.attempts()),self.s.topic_links())
    def test_group_across_attempts_and_exclude_unused_reserves(self):
        rows=group_topics(self.rows(),'tema 7')[0]; self.assertEqual(topic_counts(rows),(3,1,0)); self.assertEqual(topic_accuracy(rows),75)
        self.assertEqual({r.attempt.id for r in rows},{self.a,self.b}); self.assertEqual({(r.attempt.id,r.row.number) for r in rows},{(self.a,'1'),(self.a,'R1'),(self.b,'1'),(self.b,'3')})
        self.assertEqual([v for _,v in topic_trend(rows)],[100,50]); self.assertEqual(topic_counts(group_topics(self.rows(),'TÉMA 6')[0]),(1,0,1))
    def test_recorrect_and_delete(self):
        self.s.save_attempt(payload('Renombrado','ABCAB'),self.a)
        rows=group_topics(self.rows(),'tema 7')[0]; self.assertEqual(topic_counts(rows),(3,1,0)); self.assertEqual({r.row.number for r in rows if r.attempt.id==self.a},{'1','2'})
        self.s.delete_attempt(self.a); self.assertNotIn(self.a,self.s.topic_links()); self.assertEqual(topic_counts(group_topics(self.rows(),'tema 7')[0]),(1,1,0))
    def test_no_guess_from_title_or_changed_source(self):
        c=self.s.save_attempt(payload('Tema 7','ABCAB')); self.assertNotIn(c,self.s.topic_links())
        self.s.save_attempt(payload('Simulacro 45','ABCAB','other.pdf'),self.a); self.assertNotIn(self.a,self.s.topic_links())
        self.assertEqual(summarize(completed_attempts(self.s.attempts()))['count'],3)
    def test_atomic_validation_and_reopen(self):
        before=self.s.topic_links(self.a)
        with self.assertRaises(ValueError): self.s.replace_topic_links(self.a,{'R99':link(7)})
        self.assertEqual(Storage(self.tmp.name).topic_links(self.a),before)
    def test_empty_search(self):
        self.assertEqual(group_topics(self.rows(),'tema 99'),[])
        self.assertEqual(topic_responses(completed_attempts(self.s.attempts()),{}),[])

try:
    from PySide6.QtWidgets import QApplication,QPushButton
    HAS_QT=True
except ImportError: HAS_QT=False

@unittest.skipUnless(HAS_QT,'PySide6 no disponible')
class TopicUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen'); cls.app=QApplication.instance() or QApplication([])
    def test_switch_and_search_and_read_only_topic_detail(self):
        from agora.progress_ui import ProgressPage, TopicDetail
        from unittest.mock import patch
        with TemporaryDirectory() as d:
            s=Storage(d); aid=s.save_attempt(payload('Simulacro 45','ABCAB')); before=s.load_attempt(aid)
            p=ProgressPage(s,lambda:None); p.show(); p.refresh(); p.perspective_buttons['topic'].click(); self.app.processEvents()
            self.assertTrue(p.topic_search.isVisible()); self.assertFalse(p.search.isVisible()); self.assertFalse(p.group.isVisible()); self.assertTrue(p.perspective_buttons['topic'].isChecked()); self.assertFalse(p.perspective_buttons['attempt'].isChecked())
            self.assertFalse(any(b.text()=='Ver progreso' and b.isVisible() for b in p.findChildren(QPushButton)))
            s.replace_topic_links(aid,{'1':link(7),'2':link(7)}); p.refresh(); self.app.processEvents()
            p.topic_search.setText('tema 99'); self.app.processEvents(); self.assertFalse(any(b.text()=='Ver progreso' and b.isVisible() for b in p.findChildren(QPushButton)))
            p.topic_search.setText('tema 7'); self.app.processEvents()
            with patch.object(TopicDetail,'exec',return_value=0) as run:
                next(b for b in p.findChildren(QPushButton) if b.text()=='Ver progreso' and b.isVisible()).click(); run.assert_called_once()
            dlg=TopicDetail(p,topic_responses(completed_attempts(s.attempts()),s.topic_links())); self.assertEqual(dlg.table.rowCount(),2); self.assertEqual(dlg.table.item(0,0).text(),'Simulacro 45'); dlg.metric.setCurrentIndex(2); self.assertEqual(dlg.table.rowCount(),0); dlg.close()
            p.perspective_buttons['attempt'].click(); self.app.processEvents(); self.assertTrue(p.search.isVisible()); self.assertTrue(p.group.isVisible()); self.assertFalse(p.topic_search.isVisible()); self.assertTrue(p.perspective_buttons['attempt'].isChecked()); self.assertEqual(s.load_attempt(aid),before); p.close()
