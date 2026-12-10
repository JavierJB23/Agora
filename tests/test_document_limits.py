import tempfile,unittest,os,json
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import quote
from urllib.error import HTTPError
from agora.storage import Storage
from agora.topics import TopicLibrary,suggest_metadata,extract_topic
from agora.grading import ExamConfig
from agora.mobile_session import MobileSession
from agora.transfer import UploadSession
from test_topics import word

class DocumentLimitsTests(unittest.TestCase):
    def test_long_topic_and_category_preserve_original(self):
        with tempfile.TemporaryDirectory() as d:
            lib=TopicLibrary(Storage(d)); name='Tema 1 · '+('Título de oposición muy largo. '*200); category='Bloque '*100; data=word('Tema 1','Texto de estudio')
            tid=lib.add('T1.docx',data,name,'1',category.strip()); self.assertEqual(lib.entries()[0]['name'],name.strip()); self.assertEqual(lib.entries()[0]['category'],category.strip()); self.assertEqual(lib.load(tid),('T1.docx',data)); self.assertEqual(lib.fragments(tid)[1].text,'Texto de estudio'); lib.edit(tid,name+' final','1',category); self.assertEqual(lib.entries()[0]['name'],name+' final')
    def test_long_solution_name(self):
        with tempfile.TemporaryDirectory() as d:
            s=Storage(d); name='Solución '+('larga '*500); c=ExamConfig(name=name,questions=1,reserves=0); t=s.save_template(name,{'config':{'name':name},'key':['A']}); self.assertEqual(s.templates()[0][1],name.strip()); s.rename_template(t,name+' final'); self.assertEqual(s.templates()[0][1],name+' final')
    def test_filename_suggestion_not_truncated(self):
        name='Tema 8 '+'a'*300+'.docx'; self.assertEqual(suggest_metadata(name,extract_topic('T8.docx',word('Tema 8')))[0],Path(name).stem)
    def test_mobile_limit_atomic_retry(self):
        s=MobileSession('127.0.0.1'); self.addCleanup(s.close); url=s.url('127.0.0.1'); s.set_route(('route','Temas',('.pdf',),20)); urlopen(url+'status',timeout=3).close()
        def req(n): return Request(url+'batch',data=b'x'*n,headers={'X-Destination':'route','X-Files':quote(json.dumps([[f'T{i}.pdf',1] for i in range(n)]))})
        with self.assertRaises(HTTPError) as e: urlopen(req(21),timeout=3)
        self.assertEqual(e.exception.code,413); self.assertIn('20',e.exception.read().decode()); self.assertTrue(s.items.empty()); self.assertEqual(urlopen(req(20),timeout=3).status,200); self.assertEqual(len(s.items.get(timeout=1)[1]),20)
    def test_legacy_transfer_limit(self):
        s=UploadSession('127.0.0.1',multiple=True,max_files=20); self.addCleanup(s.close); url=s.url('127.0.0.1'); req=Request(url+'batch',data=b'x'*21,headers={'X-Files':quote(json.dumps([[f'T{i}.pdf',1] for i in range(21)]))})
        with self.assertRaises(HTTPError) as e: urlopen(req,timeout=3)
        self.assertEqual(e.exception.code,413); self.assertIn('20',e.exception.read().decode()); self.assertTrue(s.items.empty())

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from PySide6.QtWidgets import QApplication,QDialog,QPushButton
    HAS_QT=True
except ImportError: HAS_QT=False
@unittest.skipUnless(HAS_QT,'PySide6 no disponible')
class DocumentLimitsUITests(unittest.TestCase):
    def test_picker_and_drop_warning(self):
        from unittest.mock import patch,MagicMock
        from agora.import_ui import ImportDialog
        app=QApplication.instance() or QApplication([]); dlg=ImportDialog(None,multiple=True,max_files=20)
        with patch('agora.import_ui.QMessageBox.warning') as warn:
            dlg.load_many(['fake.pdf']*21); self.assertIn('20',warn.call_args.args[2]); self.assertEqual(dlg.items,[])
            event=MagicMock(); urls=[MagicMock() for _ in range(21)]; event.mimeData().urls.return_value=urls
            for u in urls: u.isLocalFile.return_value=True; u.toLocalFile.return_value='fake.pdf'
            dlg.dragEnterEvent(event); event.acceptProposedAction.assert_called(); dlg.dropEvent(event); self.assertEqual(warn.call_count,2); self.assertEqual(dlg.items,[])
        dlg.deleteLater(); app.processEvents()
    def test_original_bytes_and_long_dialog(self):
        from unittest.mock import patch
        from agora.library_ui import open_original_document
        from agora.topics_ui import MetadataDialog
        app=QApplication.instance() or QApplication([]); name='Tema largo '*600; dlg=MetadataDialog(None,name); self.assertEqual(dlg.name.text(),name); dlg.validate(); self.assertEqual(dlg.values[0],name.strip()); data=word('T1','Original')
        with tempfile.TemporaryDirectory() as d,patch('tempfile.mkdtemp',return_value=d),patch('PySide6.QtGui.QDesktopServices.openUrl',return_value=True) as op:
            open_original_document(None,'tema.docx',data); path=Path(op.call_args.args[0].toLocalFile()); self.assertEqual(path.read_bytes(),data); self.assertEqual(path.suffix,'.docx')
        dlg.deleteLater(); app.processEvents()
