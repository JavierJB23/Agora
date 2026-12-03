import os, unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from PySide6.QtWidgets import QApplication,QTableWidget,QWidget,QVBoxLayout,QStackedWidget
    from PySide6.QtTest import QTest
    HAS_QT=True
except ImportError:
    HAS_QT=False

@unittest.skipUnless(HAS_QT,'PySide6 no disponible')
class ScrollTopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app=QApplication.instance() or QApplication([])

    def test_global_button_resets_page_and_visible_table(self):
        from agora.ui import MainWindow
        from agora.storage import Storage
        from agora.manual import ManualPage
        with TemporaryDirectory() as d,patch.object(ManualPage,'allow_leave',return_value=True):
            w=MainWindow(Storage(d)); w.show(); w.go('errors'); self.app.processEvents()
            page=w.pages['errors']; body=page.widget(); layout=body.layout()
            try:
                # Give the fixture a genuine overflow independent of the runner's
                # screen geometry and Qt's deferred layout requests. Do not mock
                # or set the range of either scrollbar: Qt must calculate both.
                table=QTableWidget(100,2); table.setFixedHeight(200)
                layout.insertWidget(0,table)
                filler=QWidget(); filler.setFixedHeight(1800); layout.addWidget(filler)
                body.setMinimumHeight(max(layout.minimumSize().height(),page.viewport().height()+1800))
                layout.activate(); body.updateGeometry()
                main=page.verticalScrollBar(); inner=table.verticalScrollBar()
                for _ in range(40):
                    if main.maximum()>main.minimum() and inner.maximum()>inner.minimum():
                        break
                    QTest.qWait(50)
                self.assertGreater(main.maximum(),main.minimum(), 'La página de prueba debe tener desbordamiento real')
                self.assertGreater(inner.maximum(),inner.minimum(), 'La tabla de prueba debe tener desbordamiento real')
                main.setValue(main.minimum()); inner.setValue(inner.minimum()); QTest.qWait(250)
                self.assertFalse(table.viewport().visibleRegion().isEmpty(), 'La tabla debe estar a la vista al inicio')
                self.assertFalse(w.scroll_top.isVisible(), 'Al inicio se oculta aunque exista scroll')
                # Nested table only: the periodic visibility check must react.
                inner.setValue(inner.maximum()); QTest.qWait(250)
                self.assertTrue(w.scroll_top.isVisible(), 'Visible al desplazar solo la tabla')
                w.scroll_top.click(); QTest.qWait(250)
                self.assertEqual(inner.value(),inner.minimum()); self.assertFalse(w.scroll_top.isVisible())
                # Page only: both moving down and returning manually work.
                main.setValue(main.maximum()); QTest.qWait(250)
                self.assertTrue(w.scroll_top.isVisible(), 'Visible al desplazar solo la página')
                main.setValue(main.minimum()); QTest.qWait(250)
                self.assertFalse(w.scroll_top.isVisible())
                # Both scrollbars displaced; the global action resets both.
                inner.setValue(inner.maximum()); main.setValue(main.maximum()); QTest.qWait(250)
                self.assertTrue(w.scroll_top.isVisible()); w.scroll_top.click(); QTest.qWait(250)
                self.assertEqual(main.value(),main.minimum()); self.assertEqual(inner.value(),inner.minimum()); self.assertIs(w.stack.currentWidget(),page)
                self.assertFalse(w.scroll_top.isVisible(), 'Se oculta al pulsarlo')
                w.go('home'); QTest.qWait(250); self.assertFalse(w.scroll_top.isVisible())
            finally:
                w.close(); w.deleteLater(); self.app.processEvents()

    def test_nested_tables_dynamic_tabs_and_no_overflow(self):
        from agora.ui import MainWindow
        from agora.storage import Storage
        from agora.manual import ManualPage
        with TemporaryDirectory() as d,patch.object(ManualPage,'allow_leave',return_value=True):
            w=MainWindow(Storage(d)); w.show()
            layout=w.page('scroll_test'); page=w.pages['scroll_test']; tabs=QStackedWidget(); layout.addWidget(tabs); layout.addStretch()
            first=QWidget(); first_layout=QVBoxLayout(first); second=QWidget(); tabs.addWidget(first); tabs.addWidget(second)
            w.stack.setCurrentWidget(page); QTest.qWait(250); self.assertFalse(w.scroll_top.isVisible())
            table=QTableWidget(100,2); table.setFixedHeight(200); first_layout.addWidget(table); QTest.qWait(250)
            bar=table.verticalScrollBar(); self.assertGreater(bar.maximum(),0); self.assertEqual(page.verticalScrollBar().value(),page.verticalScrollBar().minimum())
            self.assertFalse(w.scroll_top.isVisible()); bar.setValue(bar.maximum()); QTest.qWait(250); self.assertTrue(w.scroll_top.isVisible())
            tabs.setCurrentWidget(second); QTest.qWait(250); self.assertFalse(w.scroll_top.isVisible()); self.assertGreater(bar.value(),bar.minimum())
            tabs.setCurrentWidget(first); QTest.qWait(250); self.assertTrue(w.scroll_top.isVisible()); w.scroll_top.click(); self.assertEqual(bar.value(),bar.minimum()); self.assertFalse(w.scroll_top.isVisible())
            table.setRowCount(0); QTest.qWait(250); self.assertFalse(w.scroll_top.isVisible())
            w.go('home'); w.close(); w.deleteLater(); self.app.processEvents()
