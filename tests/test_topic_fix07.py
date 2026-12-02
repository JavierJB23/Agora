import io
import subprocess
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
from agora.topic_classifier import TopicIndex
from agora.questionnaires import Question
from agora.topics import TopicLibrary,Extracted,Fragment,extract_topic,recover_incomplete_topics
from agora.storage import Storage


class LocalRetrievalTests(unittest.TestCase):
    def index(self):
        return TopicIndex([
            ('a','Página 1','La corrosión interna del recipiente se detecta mediante ultrasonidos pulso eco.'),
            ('b','Página 1','La técnica para detectar la corrosión interna del recipiente se describe en otra norma.'),
            ('b','Página 2','Pulso de ultrasonidos. La inspección visual se usa en el recipiente.'),
            ('c','Página 1','Los líquidos penetrantes detectan discontinuidades superficiales.')],
            {'a':'Ensayos no destructivos','b':'Diseño de recipientes','c':'Inspección superficial'},scoped=True)
    def test_local_recovery_generic_engineering(self):
        idx=self.index(); q=Question('1','¿Qué técnica se utiliza para detectar la corrosión interna del recipiente?',{'A':'Ultrasonidos pulso eco','B':'Inspección visual','C':'Líquidos penetrantes'},'Página 1')
        previous=idx._scoped_subject(q,'A') or idx._find(q,'A')
        previous=idx._lexical_fallback(q,'A',previous) if previous.state not in ('topic','strong') else previous
        self.assertNotIn(previous.state,('topic','strong'))
        result=idx.find(q,'A'); self.assertIn(result.state,('topic','strong')); self.assertEqual(result.candidates[0].topic_id,'a')
    def test_adjacent_word_paragraphs_restore_context(self):
        idx=TopicIndex([('a','Párrafo 1','La corrosión interna del recipiente se detecta mediante:'),('a','Párrafo 2','Ultrasonidos pulso eco.'),('b','Párrafo 1','La técnica para detectar la corrosión interna del recipiente se describe en otra norma.'),('b','Párrafo 2','Pulso de ultrasonidos. La inspección visual se usa en el recipiente.'),('c','Párrafo 1','Los líquidos penetrantes detectan discontinuidades superficiales.')],{'a':'A','b':'B','c':'C'})
        q=Question('1','¿Qué técnica se utiliza para detectar la corrosión interna del recipiente?',{'A':'Ultrasonidos pulso eco','B':'Inspección visual','C':'Líquidos penetrantes'},'Página 1')
        old=idx._find(q,'A'); old=idx._lexical_fallback(q,'A',old) if old.state not in ('topic','strong') else old
        self.assertNotIn(old.state,('topic','strong'))
        self.assertEqual(idx.find(q,'A').state,'topic'); self.assertEqual(idx.find(q,'A').candidates[0].topic_id,'a')
    def test_separate_opposition_legal(self):
        idx=TopicIndex([('a','1','El recurso de alzada se interpone contra resoluciones que no ponen fin a la vía administrativa. Su resolución corresponde al superior jerárquico.'),('b','1','El recurso potestativo de reposición procede contra actos que ponen fin a la vía administrativa. Se resuelve por el mismo órgano.'),('c','1','La responsabilidad patrimonial requiere un daño efectivo e individualizado.')],{'a':'Recursos ordinarios','b':'Reposición','c':'Responsabilidad'})
        q=Question('1','¿Qué recurso resuelve el superior jerárquico del órgano que dictó el acto?',{'A':'Recurso de alzada','B':'Reposición','C':'Responsabilidad patrimonial'},'1')
        result=idx.find(q,'A'); self.assertIn(result.state,('topic','strong')); self.assertEqual(result.candidates[0].topic_id,'a')
    def test_ambiguity_and_unrelated_questions_remain_unlinked(self):
        idx=TopicIndex([('a','1','La corrosión interna del recipiente se detecta mediante ultrasonidos pulso eco.'),('b','1','La corrosión interna del recipiente se detecta mediante ultrasonidos pulso eco.')],{'a':'A','b':'B'},scoped=True)
        q=Question('1','¿Qué técnica detecta la corrosión interna del recipiente?',{'A':'Ultrasonidos pulso eco','B':'Inspección visual','C':'Líquidos penetrantes'},'1')
        self.assertNotIn(idx.find(q,'A').state,('topic','strong'))
        q=Question('2','¿Qué planeta tiene anillos de hielo?',{'A':'Saturno','B':'Ultrasonidos pulso eco','C':'Marte'},'1')
        self.assertNotIn(self.index().find(q,'A').state,('topic','strong'))
    def test_number_scope_does_not_assign_unknown_single_topic(self):
        idx=TopicIndex([('a','1','El recurso de alzada se interpone contra resoluciones administrativas.')],{'a':'Tema 1'},scoped=True)
        q=Question('1','¿Qué planeta tiene anillos?',{'A':'Saturno','B':'Marte','C':'Venus'},'1')
        self.assertNotIn(idx.find(q,'A').state,('topic','strong'))


class PrintedTextTests(unittest.TestCase):
    def test_native_pdf_comments_not_indexed_and_text_preserved(self):
        from reportlab.pdfgen.canvas import Canvas
        from pypdf import PdfReader,PdfWriter
        from pypdf.annotations import Text
        b=io.BytesIO(); c=Canvas(b); c.drawString(40,760,'Texto original de un tema de derecho administrativo que debe permanecer legible y completo.'); c.line(40,757,530,757); c.save()
        w=PdfWriter(); w.add_page(PdfReader(io.BytesIO(b.getvalue())).pages[0]); w.add_annotation(0,Text(rect=(40,700,60,720),text='COMENTARIO PRIVADO AJENO')); out=io.BytesIO(); w.write(out)
        with patch('agora.topic_ocr.pdf_page_text') as ocr:
            parsed=extract_topic('tema.pdf',out.getvalue()); ocr.assert_not_called()
        self.assertIn('Texto original',parsed.fragments[0].text); self.assertNotIn('COMENTARIO PRIVADO',parsed.fragments[0].text)
    def test_ocr_sparse_and_missing_pages_recovered(self):
        from reportlab.pdfgen.canvas import Canvas
        b=io.BytesIO(); c=Canvas(b); c.drawString(40,760,'Tema 7'); c.showPage(); c.showPage(); c.save()
        text='El texto reconocido permite consultar el contenido completo del tema de derecho.'
        with patch('agora.topic_ocr.pdf_page_text',side_effect=[text,text+' Segunda página.']) as ocr:
            parsed=extract_topic('tema.pdf',b.getvalue())
        self.assertEqual(ocr.call_count,2); self.assertEqual(parsed.status,'ready'); self.assertEqual(len(parsed.fragments),2); self.assertIn('OCR local: 2',parsed.detail)
    def test_repair_archived_document_preserves_original_and_existing_fragments(self):
        from reportlab.pdfgen.canvas import Canvas
        b=io.BytesIO(); c=Canvas(b); c.drawString(40,760,'Texto original de una página sobre la administración pública y su funcionamiento.'); c.showPage(); c.showPage(); c.save(); data=b.getvalue()
        with TemporaryDirectory() as d:
            s=Storage(d); lib=TopicLibrary(s); old=Fragment('Página 1','Texto previo conservado incluso si una nueva extracción resulta distinta y contiene más palabras.')
            tid=lib.add('tema.pdf',data,'Tema 7','7',extracted=Extracted((old,),'partial'))
            with patch('agora.topic_ocr.pdf_page_text',return_value='Se recupera una nueva página con texto de la materia objeto de estudio.'):
                self.assertEqual(recover_incomplete_topics(s),1)
            self.assertEqual(lib.load(tid),('tema.pdf',data)); self.assertEqual(lib.fragments(tid)[0],old); self.assertEqual(len(lib.fragments(tid)),2); self.assertEqual(lib.entries()[0]['status'],'ready')
    def test_real_printed_image_ocr(self):
        from PIL import Image,ImageDraw,ImageFont
        from agora.number_ocr import engine
        exe,extra=engine()
        if not exe: self.skipTest('OCR no instalado')
        langs=subprocess.run([exe,*extra,'--list-langs'],capture_output=True,timeout=10).stdout.decode(errors='replace')
        if 'spa' not in langs.splitlines(): self.skipTest('Datos OCR spa no instalados')
        im=Image.new('RGB',(1400,450),'white'); draw=ImageDraw.Draw(im)
        # Pillow ships a scalable default font; no OS-specific font path.
        font=ImageFont.load_default(size=40)
        draw.rectangle((50,85,1100,145),fill=(255,240,30)); draw.text((55,90),'La corrosión interna del recipiente.',font=font,fill='black')
        draw.text((55,180),'El ensayo permite detectar discontinuidades.',font=font,fill='black'); draw.line((55,230,1100,230),fill=(255,0,0),width=4)
        buf=io.BytesIO(); im.save(buf,format='PNG'); parsed=extract_topic('tema.png',buf.getvalue())
        self.assertEqual(parsed.status,'ready'); self.assertIn('recipiente',parsed.fragments[0].text.lower()); self.assertIn('discontinuidades',parsed.fragments[0].text.lower())
        pdf=io.BytesIO(); im.save(pdf,format='PDF',resolution=150)
        scanned=extract_topic('escaneado.pdf',pdf.getvalue())
        self.assertEqual(scanned.status,'ready'); self.assertIn('recipiente',scanned.fragments[0].text.lower()); self.assertIn('OCR local: 1',scanned.detail)

if __name__=='__main__': unittest.main()
