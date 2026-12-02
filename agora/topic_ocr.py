"""Local printed-text recovery for study material, separate from answer OMR."""
from io import BytesIO
import os, subprocess, re
from PIL import Image, ImageOps
from .number_ocr import engine


def printed_text(image):
    """Suppress coloured markup where possible; never read PDF annotation objects."""
    exe, extra = engine()
    if not exe:
        return ''
    try:
        import numpy as np
        im = ImageOps.exif_transpose(image).convert('RGB')
        if min(im.size)<40: return ''
        im.thumbnail((2600,3400))
        # Max-channel luminance keeps neutral dark type while suppressing bright
        # highlighting and most coloured pen strokes. Black ink is not separable.
        gray=Image.fromarray(np.asarray(im).max(axis=2).astype('uint8'))
        gray=ImageOps.autocontrast(gray,cutoff=1)
        buf=BytesIO(); gray.save(buf,format='PNG')
        result=subprocess.run([exe,'stdin','stdout',*extra,'-l','spa+eng','--psm','3'],input=buf.getvalue(),capture_output=True,timeout=45,env=dict(os.environ,OMP_THREAD_LIMIT='1'),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if result.returncode: return ''
        value=result.stdout.decode('utf-8',errors='replace').strip()
        return value if len(re.findall(r'[^\W\d_]{2,}',value))>=3 else ''
    except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired):
        return ''


def pdf_page_text(data,index):
    import pypdfium2 as pdfium
    doc=pdfium.PdfDocument(data)
    try:
        page=doc[index]
        try:
            # Render without comments, stamps, highlights, or annotation ink.
            width,height=page.get_size()
            scale=min(3.0,2600/max(1,width),3400/max(1,height))
            bitmap=page.render(scale=scale,draw_annots=False,may_draw_forms=False)
            try: return printed_text(bitmap.to_pil())
            finally: bitmap.close()
        finally: page.close()
    finally: doc.close()
