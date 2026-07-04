"""Classify a text line as printed (question) or handwritten (answer).

Layouts vary from sheet to sheet, so we can't rely on fixed positions.
Instead we classify each detected line by *content*, combining two signals:

1. Tesseract's own OCR confidence for the line. Tesseract is trained on
   printed fonts, so it tends to score printed text much higher than
   handwriting even when the handwriting recognition itself is garbage.
2. Stroke-width regularity. Printed glyphs come from a fixed-width font
   design, so the stroke thickness barely varies along a character.
   Handwriting varies with pen pressure and speed, so stroke width has much
   higher variance. We estimate this with a distance-transform ridge
   approximation (a cheap stand-in for a full stroke-width transform).

The two signals are combined into a label. Thresholds are exposed as
parameters because "printed vs handwritten" separability depends on scan
quality and pen type -- tune them against real samples (see
``pipeline.save_debug_overlay`` to visualize classification on a page).
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from .region_detection import TextLine

QUESTION = "question"
ANSWER = "answer"
UNCERTAIN = "uncertain"


@dataclass
class Classification:
    label: str
    mean_conf: float
    stroke_cv: float | None


def stroke_width_cv(gray_crop: np.ndarray) -> float | None:
    """Coefficient of variation of stroke width within a cropped region.

    Lower values indicate a uniform (printed) stroke width; higher values
    indicate irregular (handwritten) strokes. Returns None if the crop has
    too little foreground signal to estimate reliably.
    """
    if gray_crop.size == 0:
        return None
    _, binary = cv2.threshold(gray_crop, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    if cv2.countNonZero(binary) < 20:
        return None

    dist = cv2.distanceTransform(binary, cv2.DIST_L2, 5)
    kernel = np.ones((3, 3), np.uint8)
    local_max = cv2.dilate(dist, kernel)
    ridge_mask = (dist == local_max) & (dist > 0)
    ridge_values = dist[ridge_mask]
    if ridge_values.size < 5:
        return None

    mean = float(ridge_values.mean())
    if mean == 0:
        return None
    return float(ridge_values.std() / mean)


def classify_line(
    page_gray: np.ndarray,
    line: TextLine,
    conf_threshold: float = 65.0,
    stroke_cv_threshold: float = 0.55,
) -> Classification:
    """Classify a single detected line as question/answer/uncertain."""
    x, y, w, h = line.bbox
    crop = page_gray[y : y + h, x : x + w]
    cv = stroke_width_cv(crop)

    if line.mean_conf >= conf_threshold and (cv is None or cv < stroke_cv_threshold):
        label = QUESTION
    elif cv is not None and cv >= stroke_cv_threshold:
        label = ANSWER
    elif line.mean_conf >= conf_threshold * 0.7:
        label = QUESTION
    elif line.mean_conf > 0:
        label = ANSWER
    else:
        label = UNCERTAIN

    return Classification(label=label, mean_conf=line.mean_conf, stroke_cv=cv)
