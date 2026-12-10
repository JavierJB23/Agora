import io, unittest
from reportlab.pdfgen import canvas
from agora.answer_import import extract_key,parse_pages,parse_document_pages,resolve_crossed
from agora.questionnaires import extract_questions


def pdf(pages):
    b=io.BytesIO(); c=canvas.Canvas(b)
    for lines in pages:
        for i,line in enumerate(lines): c.drawString(55,780-20*i,line)
        c.showPage()
    c.save(); return b.getvalue()


class DocumentImportRC2(unittest.TestCase):
    def test_six_columns_lowercase(self):
        rows=['Pruebas selectivas','Primer ejercicio','RESPUESTAS EJERCICIO MODELO A']
        rows+=['    '.join(f'{i+j*3} {"abc"[(i+j)%3]}' for j in range(6)) for i in range(1,4)]
        k=extract_key(pdf([rows]),'clave.pdf')
        self.assertEqual(k.key,["ABC"[(i+j)%3] for j in range(6) for i in range(1,4)])
    def test_institutional_multipage_annulled(self):
        k=extract_key(pdf([['Tribunal de seleccion','PLANTILLA RESPUESTAS','PREGUNTA RESPUESTA','1 A','2 ANULADA','Primer ejercicio   1'],['Tribunal de seleccion','3 B','4 C','Primer ejercicio   2']]),'clave.pdf')
        self.assertEqual(k.key,list('AXBC'))
    def test_repeated_headers_keep_all(self):
        self.assertEqual(parse_document_pages(['Respuestas correctas\n1 A\n2 B','Respuestas correctas\n3 C']).key,list('ABC'))
    def test_key_ignores_blank_page_and_cover(self):
        self.assertEqual(extract_key(pdf([['PORTADA','Examen oficial'],[],['PLANTILLA DE RESPUESTA','MODELO A','1 A','2 C'],[]]),'clave.pdf').key,list('AC'))
    def test_reject_gaps_duplicates_invalid_rows_prose(self):
        for text in ['1 A\n3 B','1 A\n1 B','1 A\n2 Z','1 A\n2 B comentario','1 A\ntexto intermedio\n2 B']:
            with self.subTest(text=text), self.assertRaises(ValueError): parse_document_pages(['PLANTILLA RESPUESTAS\n'+text])
    def test_crossed_pair_review_not_automatic(self):
        b=io.BytesIO(); c=canvas.Canvas(b); c.drawString(55,780,'PLANTILLA RESPUESTAS')
        for i,v in enumerate('ABC',1):
            y=740-20*i;c.drawString(55,y,str(i));c.drawString(95,y,v)
            if i==2:
                c.rect(55,y+3,7,1,stroke=0,fill=1);c.rect(95,y+3,8,1,stroke=0,fill=1)
        c.showPage();c.save();k=extract_key(b.getvalue(),'clave.pdf')
        self.assertEqual(k.key,list('ABC'));self.assertEqual(k.crossed,(2,));self.assertEqual(resolve_crossed(k,True).key,list('AXC'));self.assertEqual(resolve_crossed(k,False).key,list('ABC'))
    def test_question_cover_and_blank_pages(self):
        q,w=extract_questions('examen.pdf',pdf([['PRUEBAS SELECTIVAS','MODELO A'],[],['1. Pregunta primera','   A) Uno','   B) Dos'],[],['2. Pregunta segunda','   A) Tres','   B) Cuatro'],['FIN DEL EXAMEN'],[]]))
        self.assertEqual([x.number for x in q],['1','2']);self.assertEqual([x.reference for x in q],['Página 3','Página 5']);self.assertEqual(q[-1].options['B'],'Cuatro');self.assertEqual(w,[])
    def test_cover_only_rejected(self):
        with self.assertRaises(ValueError):extract_questions('examen.pdf',pdf([['PRUEBAS SELECTIVAS','MODELO A'],[]]))
    def test_blank_between_split_question(self):
        q,w=extract_questions('examen.pdf',pdf([['1. Pregunta','   A) Uno','   B) Dos'],[],['   C) Tres','2. Otra','   A) Sí','   B) No']]))
        self.assertEqual(q[0].options['C'],'Tres');self.assertEqual(q[1].reference,'Página 3')

    def test_simulacro_heading_three_columns_reserves(self):
        # Same structural layout as the S20 document, with generated answers.
        expected=''.join('ABC'[(i*7+i//4)%3] for i in range(120)); reserves='CBCBBACCC'
        b=io.BytesIO(); c=canvas.Canvas(b)
        c.drawString(55,795,'Simulacro 20, respuestas correctas')
        for i in range(45):
            y=750-i*14
            c.drawString(70,y,f'{i+1}.   {expected[i].lower()}')
            c.drawString(230,y,f'{i+46}.   {expected[i+45].lower()}')
            if i<30: c.drawString(405,y,f'{i+91}.   {expected[i+90].lower()}')
            if i==31: c.drawString(390,y,'Preguntas de reserva:')
            if 32<=i<41: c.drawString(405,y,f'{i-31}.   {reserves[i-32].lower()}')
        c.showPage(); c.save(); k=extract_key(b.getvalue(),'clave.pdf')
        self.assertEqual(''.join(k.ordinary),expected); self.assertEqual(''.join(k.reserves),reserves)
    def test_combined_reverse_heading_key(self):
        k=parse_pages(['1. ¿Pregunta?\na) X\nb) Y','Simulacro 20, respuestas correctas\n1. B\n2. A'])
        self.assertEqual(k.key,list('BA'))
    def test_damaged_last_row_never_silently_removed(self):
        for text in ['1 A\n2 ANULAD','1 A\n2 LETRA DESCONOCIDA','1 A\n2. respuesta sin letra']:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_document_pages(['PLANTILLA RESPUESTAS\n'+text])
    def test_multiple_models_not_combined(self):
        with self.assertRaises(ValueError):
            parse_document_pages(['PLANTILLA RESPUESTAS\nMODELO A\n1 A','PLANTILLA RESPUESTAS\nMODELO B\n2 B'])

    def test_pdf_pages_without_contents(self):
        from pypdf import PdfReader,PdfWriter
        source=PdfReader(io.BytesIO(pdf([['PRUEBAS SELECTIVAS','MODELO A'],['1. Pregunta','   A) Uno','   B) Dos'],['2. Otra','   A) Tres','   B) Cuatro'],['Respuestas correctas','1 A','2 B']])))
        writer=PdfWriter();writer.add_blank_page(595,842)
        for page in source.pages:
            writer.add_page(page);writer.add_blank_page(595,842)
        buf=io.BytesIO();writer.write(buf); data=buf.getvalue()
        q,w=extract_questions('examen.pdf',data)
        self.assertEqual([x.reference for x in q],['Página 4','Página 6']);self.assertEqual(w,[])
        self.assertEqual(extract_key(data,'examen.pdf').key,list('AB'))

    def test_bad_row_on_separate_page_not_ignored(self):
        with self.assertRaises(ValueError):
            parse_document_pages(['PLANTILLA RESPUESTAS\n1 A','2 Z'])
