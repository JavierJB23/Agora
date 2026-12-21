import sys
import traceback
from pathlib import Path
from tempfile import TemporaryDirectory


def create_app():
    from PySide6.QtWidgets import QApplication
    from PySide6.QtGui import QFont
    app = QApplication([sys.argv[0]])
    app.setApplicationName('Ágora')
    app.setOrganizationName('Agora')
    app.setStyle('Fusion')
    app.setFont(QFont('Segoe UI', 10))
    return app


def smoke_test(report):
    """Exercise the bundled EXE itself, with disposable data and no dialogs."""
    try:
        report.write_text('START\n', encoding='utf-8')
        import numpy as np
        import cv2 as cv
        from PIL import Image
        from pypdf import PdfWriter
        from io import BytesIO
        from agora import omr
        from agora.storage import Storage
        from agora.ui import MainWindow
        app = create_app()
        with TemporaryDirectory() as folder:
            w = MainWindow(Storage(folder))
            w.show()
            app.processEvents()
            # 08A: verify the packaged study library and its original/text archive.
            from agora.topics import TopicLibrary
            from reportlab.pdfgen import canvas
            topic_buf=BytesIO(); topic_pdf=canvas.Canvas(topic_buf); topic_pdf.drawString(60,700,'Tema 1 - Prueba de biblioteca'); topic_pdf.save()
            topic_lib=TopicLibrary(w.storage); topic_id=topic_lib.add('tema.pdf',topic_buf.getvalue(),'Tema 1','1')
            w.go('library'); w.select_library_tab(0); app.processEvents()
            if not topic_lib.fragments(topic_id) or w.topics_page.count.text()!='1 / 1 temas':
                raise RuntimeError('Prueba de biblioteca de temas incorrecta')
            topic_lib.delete(topic_id)
            w.go('progress'); app.processEvents()
            w.go('errors'); app.processEvents()
            w.go('automatic')
            app.processEvents()
            im = np.full((omr.HEIGHT, omr.WIDTH, 3), 250, np.uint8)
            for _, xs, y in omr.locations(0):
                for x in xs:
                    cv.circle(im, (x, y), 10, (60, 60, 60), 2)
            _, xs, y = next(iter(omr.locations(0)))
            x = xs[1]
            cv.line(im, (x-7, y-7), (x+7, y+7), (20, 40, 120), 3)
            cv.line(im, (x-7, y+7), (x+7, y-7), (20, 40, 120), 3)
            buf = BytesIO()
            Image.fromarray(im).save(buf, format='PNG')
            images = omr.decode('test.png', buf.getvalue())
            marks = omr.scan(omr.align(images[0]), 0)
            if len(marks) != 120 or marks[0].suggestion != 'B':
                raise RuntimeError('Prueba de lectura OMR incorrecta')
            # Exercise the new independent circle detector and the WebP
            # codec inside the packaged executable (not only the unit tests).
            from agora.optical_consensus import reserve_positions
            reserve_img=np.full((omr.HEIGHT,omr.WIDTH,3),235,np.uint8)
            for col in range(3):
                for row in range(3):
                    y=135+row*32+col*4
                    for j in range(3):
                        x=200+col*325+j*32
                        cv.circle(reserve_img,(x,y),10,(110,45,68),2)
                        cv.putText(reserve_img,'ABC'[j],(x-4,y+4),cv.FONT_HERSHEY_SIMPLEX,.32,(110,45,68),1,cv.LINE_AA)
                        if j==col and row!=2:
                            cv.line(reserve_img,(x-6,y-6),(x+6,y+6),(15,30,125),3)
                            cv.line(reserve_img,(x-6,y+6),(x+6,y-6),(15,30,125),3)
            webp=BytesIO(); Image.fromarray(reserve_img).save(webp,format='WEBP',lossless=True)
            reserve_img=omr.decode('reservas.webp',webp.getvalue())[0]
            detected=reserve_positions(reserve_img)
            if [n for n,_ in detected]!=[f'R{i}' for i in range(1,10)]:
                raise RuntimeError('Prueba del nuevo lector de círculos incorrecta')
            # Verify actual bundled semantic inference before publishing the EXE.
            from agora.semantic_recovery import Encoder
            vectors=Encoder().encode(['El corazón bombea sangre.','El músculo cardíaco impulsa sangre.','Saturno orbita el Sol.'])
            if vectors.shape!=(3,384) or float(vectors[0]@vectors[1])<=float(vectors[0]@vectors[2]):
                raise RuntimeError('Prueba semántica local incorrecta')
            # Exercise the bundled executable and language data, not merely the Python module.
            from agora.number_ocr import recognize
            sample = np.full((120,420),255,np.uint8)
            cv.putText(sample,'123',(50,84),cv.FONT_HERSHEY_SIMPLEX,2,0,3)
            if not any(x[0]=='123' for x in recognize(sample,7)):
                raise RuntimeError('Prueba OCR del motor incluido incorrecta')
            # New reader: four physical cells per row, independent of valid options.
            sq = np.full((omr.HEIGHT, omr.WIDTH, 3), 250, np.uint8)
            for j in range(10):
                y = 300+j*30
                cv.rectangle(sq, (100,y-15), (275,y+15), (40,40,40), 2)
                cv.putText(sq,str(j+1),(104,y+4),cv.FONT_HERSHEY_SIMPLEX,.5,(40,40,40),1)
                for k in range(4):
                    x = 145+k*35
                    cv.rectangle(sq,(x-10,y-10),(x+10,y+10),(40,40,40),2)
                    if j==0 and k==2:
                        cv.line(sq,(x-6,y-6),(x+6,y+6),(20,40,120),2)
                        cv.line(sq,(x-6,y+6),(x+6,y-6),(20,40,120),2)
            square_view,newmarks=omr.automatic_page(sq,10,0,3)
            if len(newmarks)!=10 or len(newmarks[0].scores)!=4 or omr.proposed(newmarks[0])!='C':
                raise RuntimeError('Prueba del lector de cuadrados incorrecta')
            from agora.optical_archive import record,unpack
            if not newmarks[0].quad or omr.crop_image(square_view,newmarks[0]).shape[1]<40:
                raise RuntimeError('Prueba de recorte horizontal incorrecta')
            if unpack(record(sq,square_view,newmarks),0)[2]!=newmarks:
                raise RuntimeError('Prueba de guardado de lectura flexible incorrecta')
            # 06E: verify a printed model through the same production entrypoint.
            from agora.models import PRESETS
            from agora.model_reader import ModelReader,own_references
            from agora.grading import ExamConfig
            ref=next(own_references(PRESETS[3])); sample=ref.image.copy()
            x,y,cw,ch=ref.rows[0][1][1]
            cv.line(sample,(round(x-cw*.25),round(y-ch*.25)),(round(x+cw*.25),round(y+ch*.25)),(20,40,130),2)
            cv.line(sample,(round(x-cw*.25),round(y+ch*.25)),(round(x+cw*.25),round(y-ch*.25)),(20,40,130),2)
            _,model_marks=ModelReader(folder).read(sample,ExamConfig(questions=20,reserves=0))
            if len(model_marks)!=20 or omr.proposed(model_marks[0])!='B' or model_marks[0].model_name!='Ágora Repaso':
                raise RuntimeError('Prueba de reconocimiento de modelo Ágora incorrecta')
            pdf = PdfWriter()
            pdf.add_blank_page(width=595, height=842)
            buf = BytesIO()
            pdf.write(buf)
            if len(omr.decode('test.pdf', buf.getvalue())) != 1:
                raise RuntimeError('Prueba de render PDF incorrecta')
            from agora.answer_import import ImportedKey
            from agora.grading import evaluate
            m=w.automatic; m.install_key(ImportedKey(('B',),()),'test.pdf',3); m.next_entry()
            m.reader.install(0,images[0],omr.align(images[0]),marks); m.optical_changed()
            if m.answers!=['B']: raise RuntimeError('Integración del lector incorrecta')
            m.result=evaluate(m.config,m.key,m.answers); m.move_stage(3)
            if m.result.correct!=1 or not m.save_progress(): raise RuntimeError('Corrección automática incorrecta')
            aid=m.attempt_id
            if not m.start_new() or not m.open_saved(aid): raise RuntimeError('Recuperación del simulacro incorrecta')
            m.move_stage(2)
            if not np.array_equal(m.reader.images[0],images[0]) or m.reader.marks[0]!=marks or m.answers!=['B']: raise RuntimeError('Recuperación de imágenes o respuestas incorrecta')
            from agora.models import PRESETS,pdf_bytes,ModelLibrary
            from agora.models_ui import render_page
            import pypdfium2 as pdfium
            w.go('library'); w.select_library_tab(2)
            model=PRESETS[0]; generated=pdf_bytes(model)
            doc=pdfium.PdfDocument(generated)
            try:
                if len(doc)!=2: raise RuntimeError('Paginación del modelo incorrecta')
            finally: doc.close()
            if render_page(generated,0).isNull(): raise RuntimeError('Vista previa del modelo incorrecta')
            lib=ModelLibrary(folder); mid=lib.save(model)
            if lib.entries()[0][1]!=model: raise RuntimeError('Persistencia de modelos incorrecta')
            lib.delete(mid)
            w.go('home')
            w.close()
            app.processEvents()
        report.write_text('OK\nNumPy '+np.__version__+'\nOpenCV '+cv.__version__+'\nQt, ventana, OMR círculos y cuadrados, OCR local, PNG, WebP y PDF, detector alternativo: OK\n', encoding='utf-8')
        return 0
    except Exception:
        report.write_text(traceback.format_exc(), encoding='utf-8')
        return 1


def main():
    if len(sys.argv) == 3 and sys.argv[1] == '--smoke-test':
        return smoke_test(Path(sys.argv[2]))
    app = create_app()
    from PySide6.QtWidgets import QMessageBox
    try:
        from agora.storage import Storage
        from agora.ui import MainWindow
        w = MainWindow(Storage())
        w.show()
    except Exception as exc:
        QMessageBox.critical(None, 'Ágora — Error de inicio', str(exc))
        return 1
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
