"""Render PDF pages (including scanned image-only PDFs) to numpy image arrays."""

from __future__ import annotations

import numpy as np
import fitz  # PyMuPDF


def render_pdf_pages(pdf_path: str, dpi: int = 300) -> list[np.ndarray]:
    """Render every page of ``pdf_path`` to a BGR numpy array at the given DPI."""
    zoom = dpi / 72.0
    matrix = fitz.Matrix(zoom, zoom)
    pages = []
    with fitz.open(pdf_path) as doc:
        for page in doc:
            pix = page.get_pixmap(matrix=matrix, colorspace=fitz.csRGB)
            img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
            # RGB -> BGR for OpenCV conventions used elsewhere in the pipeline.
            pages.append(img[:, :, ::-1].copy())
    return pages
