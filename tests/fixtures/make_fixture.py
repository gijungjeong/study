"""Generates a synthetic single-page PDF with a clean printed question block
and a jittered/irregular-stroke block that mimics handwriting, so the
classification pipeline can be tested without real scanned answer sheets.
"""

from __future__ import annotations

import random

import cv2
import fitz
import numpy as np


def make_page_image(width: int = 620, height: int = 877) -> np.ndarray:
    img = np.full((height, width), 255, dtype=np.uint8)

    # Printed-looking question: uniform-thickness strokes via cv2 putText (a
    # designed font => very regular stroke width).
    cv2.putText(img, "Q1. What is 2 + 2?", (40, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,), 2, cv2.LINE_AA)
    cv2.putText(img, "Q2. Name the capital of France.", (40, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,), 2, cv2.LINE_AA)

    # Handwriting-like answer: jittered polylines with variable thickness,
    # simulating irregular stroke width and baseline wobble.
    rng = random.Random(0)
    y_base = 200
    x = 40
    while x < width - 100:
        pts = []
        for _ in range(4):
            x += rng.randint(15, 35)
            y = y_base + rng.randint(-18, 18)
            pts.append((x, y))
        thickness = rng.randint(1, 5)
        cv2.polylines(img, [np.array(pts, dtype=np.int32)], False, (0,), thickness, cv2.LINE_AA)

    return img


def write_pdf(image: np.ndarray, out_path: str) -> None:
    ok, buf = cv2.imencode(".png", image, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    assert ok
    doc = fitz.open()
    page = doc.new_page(width=image.shape[1], height=image.shape[0])
    rect = fitz.Rect(0, 0, image.shape[1], image.shape[0])
    page.insert_image(rect, stream=buf.tobytes())
    doc.save(out_path)
    doc.close()


if __name__ == "__main__":
    write_pdf(make_page_image(), "tests/fixtures/sample.pdf")
