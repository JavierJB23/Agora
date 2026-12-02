"""The review viewer follows official answers, never a topic matching engine."""
import unittest
from dataclasses import asdict
from tempfile import TemporaryDirectory
from agora.grading import ExamConfig, evaluate
from agora.questionnaires import Question, QuestionnaireLibrary
from agora.review import items_for, option_styles, question_html
from agora.storage import Storage

class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.c=ExamConfig(name='S24',questions=4,reserves=2)
        self.r=evaluate(self.c,'ABCABC','AB-XXA')
        self.q={self.c.number(i):Question(self.c.number(i),'Texto <literal> & prueba',{'A':'Alfa','B':'Beta','C':'Gamma'},'Página 1') for i in range(self.c.size)}
    def test_metrics_and_reserves(self):
        expected={'correct':['1','2'],'wrong':['R2'],'blank':['3'],'annulled':['4'],'reserve_used':['R2'],'effective':['1','2','3','R2']}
        for metric,nums in expected.items():
            with self.subTest(metric=metric): self.assertEqual([x.number for x in items_for(self.c,self.r,{'3':'B'},metric,self.q)],nums)
        self.assertEqual(items_for(self.c,self.r,{},'reserve_used',self.q)[0].replaces,'4')
    def test_correct_wrong_blank(self):
        for metric,roles in [('correct',['correct','normal','normal']),('wrong',['wrong','normal','correct']),('blank',['normal','normal','correct'])]:
            item=items_for(self.c,self.r,{},metric,self.q)[0]; self.assertEqual([r for _,_,r in option_styles(item)],roles)
            html=question_html(item); self.assertIn('✓',html); self.assertIn('#30764D',html); self.assertIn('font-weight:700',html); self.assertEqual('✗' in html,metric=='wrong'); self.assertIn('&lt;literal&gt; &amp; prueba',html)
    def test_annulled_and_missing(self):
        item=items_for(self.c,self.r,{'3':'B'},'annulled',self.q)[0]; self.assertEqual(item.answer,'Anulada · B'); self.assertNotIn('✓',question_html(item)); self.assertNotIn('✗',question_html(item))
        missing=items_for(self.c,self.r,{},'correct',{})[0]; self.assertEqual(missing.solution,'A'); self.assertIn('No hay enunciado importado',question_html(missing))
    def test_ambiguous_alternatives_preserve_text(self):
        q=Question('1','¿Qué?',{'A':'Primera','B':'Tercera'},'Página 1',True,[['A','Primera'],['A','Segunda'],['B','Tercera']]); item=items_for(self.c,self.r,{},'correct',{'1':q})[0]; html=question_html(item)
        self.assertEqual([role for _,_,role in option_styles(item)],['normal']*3); self.assertIn('Segunda',html); self.assertIn('ambiguas',html); self.assertNotIn('✓',html)
    def test_automatic_links_hidden_not_deleted(self):
        with TemporaryDirectory() as d:
            s=Storage(d); aid=s.save_attempt(dict(config=asdict(self.c),key=list('ABCABC'),answers=list('AB-XXA'),key_source='x',corrected=True,stage=3,mode='manual'))
            before=s.load_attempt(aid); s.replace_topic_links(aid,{'1':dict(topic_id='a',topic_name='Tema A',method='manual'),'2':dict(topic_id='b',topic_name='Tema B',method='auto_topic',answer='B')})
            self.assertEqual(set(s.topic_links(aid)[aid]),{'1'}); self.assertEqual(s.load_attempt(aid),before)
            with s.connection() as db: self.assertEqual(db.execute('SELECT COUNT(*) FROM attempt_topic_links').fetchone()[0],2)
    def test_no_questions_in_category(self):
        r=evaluate(ExamConfig(questions=1,reserves=0),'A','A'); self.assertEqual(items_for(ExamConfig(questions=1,reserves=0),r,{},'wrong'),[])

try:
    from PySide6.QtWidgets import QApplication,QWidget,QPushButton,QTableWidget,QVBoxLayout
    HAS_QT=True
except ImportError: HAS_QT=False

@unittest.skipUnless(HAS_QT,'PySide6 no disponible')
class ReviewUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen'); cls.app=QApplication.instance() or QApplication([])
    def test_shared_direct_view(self):
        from agora.progress_ui import QuestionReview,result_summary
        from unittest.mock import patch
        c=ExamConfig(questions=3,reserves=0); r=evaluate(c,'ABC','BA-'); qs={str(i):Question(str(i),f'Enunciado {i}',{'A':'Uno','B':'Dos','C':'Tres'},'Página 1') for i in (1,2,3)}
        w=QWidget(); layout=QVBoxLayout(w); buttons=result_summary(layout,w,c,r,{},questions=qs)
        with patch.object(QuestionReview,'exec',return_value=0) as run:
            for b in buttons.values(): b.click()
            self.assertEqual(run.call_count,6)
        dlg=QuestionReview(w,c,r,{},'wrong',questions=qs); self.assertFalse(dlg.findChildren(QTableWidget)); self.assertEqual(dlg.counter.text(),'1/2'); self.assertIn('Enunciado 1',dlg.body.toPlainText()); self.assertIn('✓',dlg.body.toPlainText()); self.assertIn('✗',dlg.body.toPlainText()); self.assertIn('Mi respuesta: B',dlg.footer.text()); dlg.next.click(); self.assertIn('Enunciado 2',dlg.body.toPlainText()); self.assertFalse(dlg.next.isEnabled()); dlg.previous.click(); self.assertEqual(dlg.counter.text(),'1/2'); dlg.close(); w.close()
    def test_empty_and_cross_attempt(self):
        from agora.progress_ui import QuestionReview,across_attempts
        from agora.progress import completed_attempts
        with TemporaryDirectory() as d:
            s=Storage(d); c=ExamConfig(questions=1,reserves=0)
            for name in ('S19','S24'):
                q=Question('1',name,{'A':'a','B':'b'},'Página 1'); ref=QuestionnaireLibrary(s).archive(name+'.pdf',name.encode(),[q],[])
                s.save_attempt(dict(config=dict(asdict(c),name=name),key=['A'],answers=['B'],key_source='key',questionnaire_ref=ref,corrected=True,stage=3,mode='manual'))
            a=completed_attempts(s.attempts()); before=s.attempts(); w=QWidget(); dlg=QuestionReview(w,items=across_attempts(s,[(x,x.result.rows[0]) for x in a]),start=1,title='Errores'); self.assertEqual(dlg.counter.text(),'2/2'); self.assertIn(a[1].config.name,dlg.context.text()); dlg.previous.click(); self.assertIn(a[0].config.name,dlg.context.text()); self.assertEqual(s.attempts(),before); dlg.close()
            empty=QuestionReview(w,items=[]); self.assertEqual(empty.counter.text(),'0/0'); self.assertFalse(empty.previous.isEnabled()); self.assertFalse(empty.next.isEnabled()); empty.close(); w.close()

    def test_topic_expansion_and_quick_review(self):
        from agora.progress_ui import ReviewPage,TopicSection,QuestionReview
        from agora.topics import TopicLibrary,Extracted,Fragment
        from PySide6.QtWidgets import QScrollArea
        from PySide6.QtCore import Qt,QPoint
        from PySide6.QtTest import QTest
        from unittest.mock import patch
        with TemporaryDirectory() as d:
            s=Storage(d); library=TopicLibrary(s); tids=[]
            for i in range(1,21):
                tids.append(library.add(f't{i}.docx',f't{i}'.encode(),f'Tema {i}',str(i),extracted=Extracted((Fragment('Párrafo 1',f'Contenido del tema número {i}.'),),'ready')))
            c=ExamConfig(questions=2,reserves=0)
            for name in ('S19','S24'):
                qs=[Question('1',name+' pregunta uno',{'A':'Primera','B':'Segunda'},'Página 1'),Question('2',name+' pregunta dos',{'A':'Primera','B':'Segunda'},'Página 1')]
                ref=QuestionnaireLibrary(s).archive(name+'.pdf',name.encode(),qs,[])
                aid=s.save_attempt(dict(config=dict(asdict(c),name=name),key=['A','A'],answers=['A','B'],key_source='key',questionnaire_ref=ref,corrected=True,stage=3,mode='manual'))
                s.replace_topic_links(aid,{n:dict(topic_id=tids[9],topic_name='Tema 10',method='manual') for n in ('1','2')})
            window=QWidget(); window.storage=s; window.go=lambda _:None
            layout=QVBoxLayout(window); scroll=QScrollArea(); scroll.setWidgetResizable(True); layout.addWidget(scroll)
            page=ReviewPage(window); scroll.setWidget(page); page.switch('topic'); window.resize(900,600); window.show(); QTest.qWait(50)
            section=next(x for x in page.findChildren(TopicSection) if x.title=='Tema 10'); other=next(x for x in page.findChildren(TopicSection) if x.title=='Tema 11')
            scroll.verticalScrollBar().setValue(section.mapTo(page,QPoint(0,0)).y()-60); QTest.qWait(50)
            old=scroll.verticalScrollBar().value(); self.assertGreater(old,0)
            before=s.attempts(); QTest.mouseClick(section.header,Qt.MouseButton.LeftButton); QTest.qWait(350)
            self.assertTrue(section.expanded); self.assertTrue(section.viewport.isVisible()); self.assertIn(tids[9],page.expanded)
            self.assertLessEqual(abs(scroll.verticalScrollBar().value()-old),2)
            self.assertIs(next(x for x in page.findChildren(TopicSection) if x.title=='Tema 11'),other)
            quick=next(x for x in section.findChildren(QPushButton) if x.text()=='Ver preguntas')
            def inspect(dlg):
                self.assertEqual(dlg.counter.text(),'1/4'); self.assertEqual(dlg.category,'Tema 10')
                self.assertEqual({x.exam for x in dlg.items},{'S19','S24'}); self.assertFalse(dlg.previous.isEnabled())
                dlg.next.click(); self.assertEqual(dlg.counter.text(),'2/4'); dlg.previous.click(); self.assertEqual(dlg.counter.text(),'1/4'); return 0
            with patch.object(QuestionReview,'exec',inspect): quick.click()
            self.assertEqual(before,s.attempts()); section.header.click(); QTest.qWait(350); self.assertFalse(section.viewport.isVisible()); self.assertNotIn(tids[9],page.expanded)
            # Filtering is shared by the visible list and the sequential viewer.
            page.topic_filter.setCurrentIndex(2); QTest.qWait(30)
            section=next(x for x in page.findChildren(TopicSection) if x.title=='Tema 10'); section.header.click(); QTest.qWait(350)
            quick=next(x for x in section.findChildren(QPushButton) if x.text()=='Ver preguntas')
            def inspect_errors(dlg):
                self.assertEqual(dlg.counter.text(),'1/2'); self.assertTrue(all(x.status=='Error' for x in dlg.items)); return 0
            with patch.object(QuestionReview,'exec',inspect_errors): quick.click()
            window.close(); window.deleteLater(); self.app.processEvents()
