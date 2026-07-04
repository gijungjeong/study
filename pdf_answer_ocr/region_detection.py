"""Detect text-line regions on a page image using Tesseract's layout analysis.

Tesseract's connected-component based layout analysis finds word/line boxes
reasonably well even when its own character recognition on handwriting is
unreliable, so we use it purely as a region detector here. The actual text
recognition is done later per-region by whichever OCR engine is chosen for
that region's classified type (see pipeline.py).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np
import pytesseract
from pytesseract import Output


@dataclass
class TextLine:
    bbox: tuple[int, int, int, int]  # x, y, w, h
    mean_conf: float
    words: list[str] = field(default_factory=list)


def detect_lines(page_image: np.ndarray, lang: str = "kor+eng", min_conf: float = -1) -> list[TextLine]:
    """Group Tesseract word boxes into line-level regions, in reading order."""
    gray = cv2.cvtColor(page_image, cv2.COLOR_BGR2GRAY) if page_image.ndim == 3 else page_image
    data = pytesseract.image_to_data(gray, lang=lang, output_type=Output.DICT)

    lines: dict[tuple[int, int, int], dict] = {}
    n = len(data["text"])
    for i in range(n):
        text = data["text"][i].strip()
        conf = float(data["conf"][i])
        if not text or conf < min_conf:
            continue
        key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
        x, y, w, h = data["left"][i], data["top"][i], data["width"][i], data["height"][i]
        entry = lines.setdefault(key, {"x0": x, "y0": y, "x1": x + w, "y1": y + h, "confs": [], "words": []})
        entry["x0"] = min(entry["x0"], x)
        entry["y0"] = min(entry["y0"], y)
        entry["x1"] = max(entry["x1"], x + w)
        entry["y1"] = max(entry["y1"], y + h)
        entry["confs"].append(conf)
        entry["words"].append(text)

    result = []
    for entry in lines.values():
        bbox = (entry["x0"], entry["y0"], entry["x1"] - entry["x0"], entry["y1"] - entry["y0"])
        mean_conf = sum(entry["confs"]) / len(entry["confs"])
        result.append(TextLine(bbox=bbox, mean_conf=mean_conf, words=entry["words"]))

    # Reading order: top-to-bottom, then left-to-right.
    result.sort(key=lambda ln: (ln.bbox[1], ln.bbox[0]))
    return result
