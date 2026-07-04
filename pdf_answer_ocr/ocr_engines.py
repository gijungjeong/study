"""Pluggable OCR engines used to recognize text within a classified region.

Tesseract is the default for both question and answer regions since it
requires no extra runtime dependencies. EasyOCR (optional, heavier) can be
swapped in -- particularly for answer/handwritten regions -- if it is
installed, since its deep-learning recognizer is often more robust than
Tesseract on messy handwriting.
"""

from __future__ import annotations

from typing import Protocol

import numpy as np
import pytesseract


class OCREngine(Protocol):
    def recognize_text(self, image: np.ndarray) -> str: ...


class TesseractEngine:
    def __init__(self, lang: str = "kor+eng", config: str = "--psm 7"):
        self.lang = lang
        self.config = config

    def recognize_text(self, image: np.ndarray) -> str:
        if image.size == 0:
            return ""
        return pytesseract.image_to_string(image, lang=self.lang, config=self.config).strip()


class EasyOCREngine:
    """Wraps easyocr.Reader. Import is deferred so it's fully optional."""

    def __init__(self, langs: list[str] | None = None, gpu: bool = False):
        try:
            import easyocr
        except ImportError as exc:
            raise ImportError(
                "easyocr is not installed. Run `pip install easyocr` to use EasyOCREngine, "
                "or use TesseractEngine instead."
            ) from exc
        self._reader = easyocr.Reader(langs or ["ko", "en"], gpu=gpu)

    def recognize_text(self, image: np.ndarray) -> str:
        if image.size == 0:
            return ""
        results = self._reader.readtext(image, detail=0, paragraph=True)
        return " ".join(results).strip()


def build_engine(name: str, **kwargs) -> OCREngine:
    """Factory used by the CLI to select an engine by name."""
    if name == "tesseract":
        return TesseractEngine(**kwargs)
    if name == "easyocr":
        return EasyOCREngine(**kwargs)
    raise ValueError(f"Unknown OCR engine: {name!r} (expected 'tesseract' or 'easyocr')")
