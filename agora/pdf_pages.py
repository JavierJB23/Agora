"""Rasterize only textless pages, distinguishing truly blank pages from scans."""
def layout_text(page):
    """An entirely empty PDF page may omit /Contents, not just contain empty text."""
    try:
        if page.get('/Contents') is None or page.get_contents() is None:
            return ''
        text=page.extract_text(extraction_mode='layout') or ''
        return text if text.strip() else (page.extract_text() or '')
    except (ValueError,TypeError,KeyError,IndexError,NotImplementedError,AttributeError):
        # A malformed layout/font can defeat layout mode even with a usable
        # text layer. Preserve the native text instead of rejecting the page.
        return page.extract_text() or ''


def textless_page_image(data,index):
    import numpy as np
    import pypdfium2 as pdfium
    doc=pdfium.PdfDocument(data)
    try:
        page=doc[index]
        try:
            w,h=page.get_size()
            bitmap=page.render(scale=min(3,2400/max(w,h)),draw_annots=False,may_draw_forms=False)
            try: image=np.array(bitmap.to_pil().convert('RGB'))
            finally: bitmap.close()
            # Ignore blank white paper, not actual text/images. Tiny scanner specks
            # may be treated as blank; larger unreadable content requires review.
            dark=(image.min(axis=2)<220)
            return None if dark.sum()<max(10,dark.size*.00005) else image
        finally: page.close()
    finally: doc.close()
