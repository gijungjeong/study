import cv2
import numpy as np

from pdf_answer_ocr.classify import stroke_width_cv


def _uniform_stroke_image():
    img = np.full((80, 400), 255, dtype=np.uint8)
    cv2.putText(img, "PRINTED TEXT", (10, 55), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (0,), 3, cv2.LINE_AA)
    return img


def _irregular_stroke_image():
    img = np.full((80, 400), 255, dtype=np.uint8)
    rng = np.random.RandomState(0)
    x = 10
    while x < 380:
        pts = [(x + rng.randint(0, 20), 40 + rng.randint(-25, 25)) for _ in range(4)]
        x = pts[-1][0]
        thickness = int(rng.randint(1, 6))
        cv2.polylines(img, [np.array(pts, dtype=np.int32)], False, (0,), thickness, cv2.LINE_AA)
    return img


def test_printed_text_has_lower_stroke_cv_than_handwriting():
    printed_cv = stroke_width_cv(_uniform_stroke_image())
    handwritten_cv = stroke_width_cv(_irregular_stroke_image())

    assert printed_cv is not None
    assert handwritten_cv is not None
    assert printed_cv < handwritten_cv


def test_empty_crop_returns_none():
    assert stroke_width_cv(np.full((80, 400), 255, dtype=np.uint8)) is None
    assert stroke_width_cv(np.zeros((0, 0), dtype=np.uint8)) is None
