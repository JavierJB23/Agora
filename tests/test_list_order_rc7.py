"""Cross-library sort regressions with dates independent of title ordering."""
import os
import unittest
from tempfile import TemporaryDirectory
from dataclasses import asdict
from unittest.mock import patch
from agora.list_order import sort_records
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')

class ListOrderTests(unittest.TestCase):
    def test_names_natural_spanish_and_unknown_dates(self):
        rows=[('Tema 10','2025-12-31T23:59:59+00:00'),('Árbol','2026-01-01T01:00:00+02:00'),
              ('Tema 2','2026-01-01T00:01:00+00:00'),('Nube',None),('Ñandú','bad'),('Ola','2024-01-01')]
        original=rows[:]
        get=lambda mode:[n for n,_ in sort_records(rows,mode,lambda r:r[0],lambda r:r[1])]
        self.assertEqual(get('az'),['Árbol','Nube','Ñandú','Ola','Tema 2','Tema 10'])
        self.assertEqual(get('za'),list(reversed(get('az'))))
        self.assertEqual(get('new'),['Tema 2','Tema 10','Árbol','Ola','Nube','Ñandú'])
        self.assertEqual(get('old'),['Ola','Árbol','Tema 10','Tema 2','Nube','Ñandú'])
        self.assertEqual(rows,original)

try:
    from PySide6.QtWidgets import QApplication,QLabel,QTableWidget,QMessageBox
    from PySide6.QtCore import Qt
    HAS_QT=True
except ImportError:
    HAS_QT=False

@unittest.skipUnless(HAS_QT,'PySide6 no disponible')
class ListOrderUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        from agora.storage import Storage
        from agora.grading import ExamConfig
        from agora.questionnaires import QuestionnaireLibrary,Question
        from agora.training import TrainingStore
        from agora.topics import TopicLibrary
        from agora.models import Model,ModelLibrary
        from agora.ui import MainWindow
        from agora.manual import ManualPage
        from test_topics import word
        self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); s=self.storage=Storage(self.tmp.name)
        self.names=['Zeta','Alfa','Medio']
        self.expected={'az':['Alfa','Medio','Zeta'],'za':['Zeta','Medio','Alfa'],'new':['Medio','Alfa','Zeta'],'old':['Zeta','Alfa','Medio']}
        dates=['2025-12-31T12:00:00+00:00','2026-01-01T12:00:00+00:00','2026-02-01T12:00:00+00:00']
        self.templates=[]; self.refs=[]; self.topics=[]; self.attempts=[]
        qlib=QuestionnaireLibrary(s); tlib=TopicLibrary(s); store=TrainingStore(s); mlib=ModelLibrary(s.directory)
        for i,(name,stamp) in enumerate(zip(self.names,dates)):
            config=asdict(ExamConfig(name=name,questions=1,reserves=0))
            payload=dict(config=config,key=['A'],answers=['A'],key_source='oficial.pdf',corrected=True,stage=3,mode='manual')
            q=Question('1',name,{'A':'Alfa','B':'Beta','C':'Gamma'},'Página 1')
            with patch.object(s,'timestamp',return_value=stamp):
                self.templates.append(s.save_template(name,dict(config=config,key=['A'])))
                ref=qlib.archive(name+'.pdf',name.encode(),[q],[]); qlib.register(ref,name); self.refs.append(ref)
                self.topics.append(tlib.add(name+'.docx',word(name),name,str(i+1)))
                self.attempts.append(s.save_attempt(payload))
                with s.connection() as db: db.execute('UPDATE saved_attempts SET updated=? WHERE id=?',(stamp,self.attempts[-1]))
                store.save(payload); store.save(dict(payload,corrected=False,answers=['']))
            mid=mlib.save(Model(name=name))
            import sqlite3
            with sqlite3.connect(mlib.path) as db: db.execute('UPDATE models SET created=? WHERE id=?',(stamp,mid))
        for method in ('allow_leave','allow_enter'):
            p=patch.object(ManualPage,method,return_value=True); p.start(); self.addCleanup(p.stop)
        self.w=MainWindow(s)
        self.addCleanup(self.close_window)
    def close_window(self):
        self.w.close(); self.w.deleteLater(); self.app.processEvents()
    def titles(self,layout):
        found=[]
        def walk(l):
            for i in range(l.count()):
                item=l.itemAt(i); w=item.widget()
                if item.layout(): walk(item.layout())
                if w:
                    if isinstance(w,QLabel) and w.objectName()=='tileTitle' and w.text() in self.names: found.append(w.text())
                    if w.layout(): walk(w.layout())
        walk(layout)
        return found
    def check_orders(self,combo,read):
        for mode,expected in self.expected.items():
            combo.setCurrentIndex(combo.findData(mode))
            self.assertEqual(read(),expected,mode)
    def test_library_catalogs(self):
        w=self.w; w.refresh_library(); self.check_orders(w.library_sort,lambda:self.titles(w.library_layout))
        t=w.topics_page; t.refresh(); self.check_orders(t.sort,lambda:self.titles(t.items))
        q=w.questionnaires_page; self.check_orders(q.sort,lambda:self.titles(q.items))
        m=w.models_page; m.refresh(); self.check_orders(m.model_sort,lambda:self.titles(m.custom))
        q.query.setText('Alfa'); q.sort.setCurrentIndex(q.sort.findData('za')); self.assertEqual(self.titles(q.items),['Alfa'])
    def test_external_models_and_questionnaire_selector(self):
        from agora.controls import SafeComboBox
        from agora.questionnaire_ui import build_stage
        from agora.external_models import ExternalLibrary
        q=self.w.manual
        q.questionnaire_ref=self.refs[0]
        # build the actual correction-stage selector in a temporary body
        from PySide6.QtWidgets import QWidget,QVBoxLayout
        from types import SimpleNamespace
        host=QWidget(); body=QVBoxLayout(host)
        stub=SimpleNamespace(storage=self.storage,body=body,questionnaire_ref=self.refs[0],
            import_questions=lambda:None,expected_counts=(1,0),config=q.config,
            edit_questions=lambda:None,render=lambda:None,remove_questions=lambda:None,
            move_stage=lambda _:None)
        build_stage(stub)
        combo=host.findChild(SafeComboBox,'questionnaireCombo')
        order=next(c for c in host.findChildren(SafeComboBox) if c.accessibleName()=='Ordenar por')
        for mode,expected in self.expected.items():
            order.setCurrentIndex(order.findData(mode))
            self.assertEqual([combo.itemText(i).split(' · ')[0] for i in range(1,combo.count())],expected)
            self.assertEqual(combo.currentData(),self.refs[0])
        host.deleteLater()
        m=self.w.models_page
        meta=dict(questions=1,reserves=0,options=3,pages=[])
        records=[(str(i),name,f'2026-01-0{i+1}T12:00:00+00:00',meta) for i,name in enumerate(self.names)]
        with patch.object(ExternalLibrary,'entries',return_value=records), patch.object(ExternalLibrary,'files',return_value=[]):
            m.refresh_external(); self.check_orders(m.model_sort,lambda:self.titles(m.external))
    def test_simulacros_and_training(self):
        w=self.w; before=self.storage.attempts(); w.refresh_history()
        self.check_orders(w.history_sort,lambda:self.titles(w.history_layout))
        rev=w.review_page; rev.refresh(); self.check_orders(rev.sort,lambda:self.titles(rev.items))
        progress=w.progress_page; progress.refresh()
        def table_names():
            # Only the current table in the current body layout.
            for i in range(progress.body.count()):
                w=progress.body.itemAt(i).widget()
                if w:
                    tab=w.findChild(QTableWidget)
                    if tab: return [tab.item(r,1).text() for r in range(tab.rowCount())]
            return []
        self.check_orders(progress.exam_sort,table_names)
        training=w.training_page; before_training=training.store.entries()
        # The list is rebuilt every time, so re-read the live combo.
        for show in (training.continue_list,training.history):
            show()
            for mode,expected in self.expected.items():
                training.list_sort.setCurrentIndex(training.list_sort.findData(mode))
                self.assertEqual(self.titles(training.root),expected)
        self.assertEqual(self.storage.attempts(),before); self.assertEqual(training.store.entries(),before_training)
    def test_sort_does_not_apply_solution_or_reindex(self):
        w=self.w
        for page in (w.manual,w.automatic):
            page.refresh_templates()
            page.template_id=self.templates[0]; page.filter_templates(preferred=page.template_id)
            before=self.storage.attempts()
            with patch.object(page,'template_selected',side_effect=AssertionError('sorting applied solution')):
                self.check_orders(page.template_sort,lambda:[page.templates_combo.itemText(i) for i in range(1,page.templates_combo.count())])
            self.assertEqual(page.templates_combo.currentData(),self.templates[0])
            self.assertEqual(self.storage.attempts(),before)
        rev=w.review_page; progress=w.progress_page
        with patch('agora.progress_ui.sync_topics_visible') as sync:
            for aid,tid,name in zip(self.attempts,self.topics,self.names):
                self.storage.replace_topic_links(aid,{'1':dict(topic_id=tid,topic_name=name,reference='Página 1')})
            rev.switch('topic'); progress.switch_view('topic'); sync.reset_mock()
            from agora.progress_ui import TopicSection
            def topic_titles():
                out=[]
                for i in range(rev.items.count()):
                    widget=rev.items.itemAt(i).widget()
                    if widget:
                        section=widget.findChild(TopicSection)
                        if section: out.append(section.title.split(' · ')[-1])
                return out
            self.check_orders(rev.sort,topic_titles)
            self.check_orders(progress.topic_sort,lambda:self.titles(progress.body))
            sync.assert_not_called()
    def test_topic_selectors_keep_checked_identity(self):
        from agora.topics import TopicLibrary
        from agora.training_ui import TopicPicker
        from agora.topic_selector import TopicSelector
        from agora.study_plan_ui import PlanDialog
        topics=TopicLibrary(self.storage).entries(sort='number')
        selected=self.topics[0]
        picker=TopicPicker(self.w,topics,{selected})
        for mode,expected in self.expected.items():
            picker.sort.setCurrentIndex(picker.sort.findData(mode))
            self.assertEqual([picker.cards.itemAt(i).widget() for i in range(3)],[picker.items[self.topics[self.names.index(n)]] for n in expected])
            self.assertEqual(picker.selected,{selected})
        for dialog in (TopicSelector(self.w,topics,selected),PlanDialog(self.w,topics)):
            dialog.items.setCurrentRow(0)
            for mode,expected in self.expected.items():
                dialog.sort.setCurrentIndex(dialog.sort.findData(mode))
                self.assertEqual([dialog.items.item(i).data(Qt.ItemDataRole.UserRole) for i in range(3)],[self.topics[self.names.index(n)] for n in expected])
                self.assertEqual(dialog.items.currentItem().data(Qt.ItemDataRole.UserRole),selected)
            dialog.deleteLater()
        picker.deleteLater()
