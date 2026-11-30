import io,os,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
from agora.storage import Storage, SCHEMA_VERSION
from agora.topics import TopicLibrary,extract_topic,suggest_metadata


def word(*paras):
    from xml.sax.saxutils import escape
    b=io.BytesIO()
    xml='<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+''.join('<w:p><w:r><w:t>'+escape(p)+'</w:t></w:r></w:p>' for p in paras)+'</w:body></w:document>'
    with zipfile.ZipFile(b,'w') as z: z.writestr('word/document.xml',xml)
    return b.getvalue()

class TopicTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.storage=Storage(self.tmp.name); self.lib=TopicLibrary(self.storage)
    def test_word_references_and_suggestion(self):
        b=word('TEMA 56','','Trastornos de ansiedad','Evaluación y tratamiento'); e=extract_topic('T56.docx',b)
        self.assertEqual(e.status,'ready'); self.assertEqual([f.reference for f in e.fragments],['Párrafo 1','Párrafo 3','Párrafo 4']); self.assertEqual(suggest_metadata('T56.docx',e),('Tema 56 · Trastornos de ansiedad','56'))
    def test_pdf_pages_and_partial(self):
        from reportlab.pdfgen import canvas
        b=io.BytesIO(); c=canvas.Canvas(b); c.drawString(80,750,'Tema 2'); c.showPage(); c.showPage(); c.drawString(80,750,'Tercera pagina'); c.save()
        e=extract_topic('tema.pdf',b.getvalue()); self.assertEqual(e.status,'partial'); self.assertEqual([f.reference for f in e.fragments],['Página 1','Página 3'])
    def test_image_kept_without_inventing_text(self):
        from PIL import Image
        b=io.BytesIO(); Image.new('RGB',(20,20),'white').save(b,format='PNG'); data=b.getvalue(); tid=self.lib.add('foto.png',data,'Tema escaneado')
        self.assertEqual(self.lib.entries()[0]['status'],'pending'); self.assertEqual(self.lib.fragments(tid),[]); self.assertEqual(self.lib.load(tid),('foto.png',data))
    def test_persistence_search_sort_and_rename(self):
        a=self.lib.add('T2.docx',word('TEMA 2','Evaluación'), 'Tema 2','2','Clínica'); b=self.lib.add('T10.docx',word('TEMA 10','Otro'), 'Tema 10','10','General')
        l=TopicLibrary(Storage(self.tmp.name)); self.assertEqual([x['id'] for x in l.entries(sort='number')],[a,b]); self.assertEqual([x['id'] for x in l.entries(sort='az')],[a,b]); self.assertEqual([x['id'] for x in l.entries('clinica')],[a]); self.assertEqual([x['id'] for x in l.entries(category='General')],[b]); self.assertEqual(l.fragments(a,'evaluacion')[0].text,'Evaluación')
        old=l.load(a); l.edit(a,'Tema 2 editado','2','General'); self.assertEqual(l.load(a),old); self.assertEqual(len(l.entries(category='General')),2)
    def test_duplicate_and_invalid_atomic(self):
        data=word('TEMA 1'); a=self.lib.add('T1.docx',data,'Tema uno'); self.assertEqual(self.lib.duplicate(data),(a,'Tema uno'))
        with self.assertRaises(ValueError): self.lib.add('copy.docx',data,'Duplicado')
        with self.assertRaises(Exception): self.lib.add('bad.docx',b'invalid','Inválido')
        self.assertEqual(len(self.lib.entries()),1)
    def test_deletion_only_topic_and_links(self):
        from dataclasses import asdict
        from agora.grading import ExamConfig
        tid=self.lib.add('T1.docx',word('Tema 1'),'Tema 1'); aid=self.storage.save_attempt({'config':asdict(ExamConfig(questions=1,reserves=0)),'key':['A'],'answers':['A']}); self.storage.replace_topic_links(aid,{'1':{'topic_id':tid,'topic_name':'Tema 1','reference':'Párrafo 1'}})
        self.lib.edit(tid,'Tema nuevo'); self.assertEqual(self.storage.topic_links(aid)[aid]['1']['topic_name'],'Tema nuevo'); self.lib.delete(tid); self.assertEqual(self.storage.topic_links(aid),{}); self.assertIsNotNone(self.storage.load_attempt(aid)); self.assertEqual(self.lib.fragments(tid),[])
    def test_additive_migration_existing_database(self):
        with self.storage.connection() as db:
            db.execute('DROP TABLE study_fragments'); db.execute('DROP TABLE study_topics'); db.execute('PRAGMA user_version=8')
        a=self.storage.save_attempt({'answers':['B']}); t=self.storage.save_template('Anterior',{'key':['A']}); s=Storage(self.tmp.name)
        self.assertEqual(s.load_attempt(a)['answers'],['B']); self.assertEqual(s.templates()[0][0],t); self.assertEqual(TopicLibrary(s).entries(),[])

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from PySide6.QtWidgets import QApplication,QDialog,QPushButton
    HAS_QT=True
except ImportError: HAS_QT=False

@unittest.skipUnless(HAS_QT,'PySide6 no disponible')
class TopicUITests(unittest.TestCase):
    def test_library_navigation_and_mobile_destination(self):
        from agora.ui import MainWindow
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as d:
            s=Storage(d); w=MainWindow(s); w.show(); w.go('library'); w.select_library_tab(0); app.processEvents()
            p=w.topics_page; self.assertEqual(w.library_tabs.currentIndex(),0); dest=w.mobile_connection.destination(); self.assertEqual(dest[0],('library',0)); self.assertEqual(dest[3],20); self.assertIn('.docx',dest[2]); self.assertIn('.jpeg',dest[2]); self.assertEqual(dest[4],p.receive)
            with patch('agora.topics_ui.MetadataDialog') as dialog:
                dialog.return_value.exec.return_value=QDialog.DialogCode.Accepted; dialog.return_value.values=('Tema 56','56','Clínica'); p.receive([('T56.docx',word('TEMA 56','Ansiedad'))])
            self.assertEqual(p.count.text(),'1 / 1 temas'); p.query.setText('xyz'); self.assertEqual(p.count.text(),'0 / 1 temas'); p.query.clear(); self.assertEqual(p.count.text(),'1 / 1 temas')
            r=p.lib.entries()[0]
            with patch('agora.topics_ui.confirm',return_value=False): p.delete(r)
            self.assertEqual(len(p.lib.entries()),1)
            w.close(); w.deleteLater(); app.processEvents()
