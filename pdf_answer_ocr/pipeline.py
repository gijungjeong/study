"""End-to-end pipeline: PDF -> page images -> classified text blocks -> OCR text."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass
from pathlib import Path

import cv2
import numpy as np

from .classify import ANSWER, QUESTION, classify_line
from .ocr_engines import OCREngine
from .pdf_to_images import render_pdf_pages
from .region_detection import TextLine, detect_lines

LABEL_COLORS = {QUESTION: (0, 128, 0), ANSWER: (0, 0, 220), "uncertain": (128, 128, 128)}


@dataclass
class Block:
    page: int
    type: str
    text: str
    bbox: tuple[int, int, int, int]
    confidence: float


def _merge_lines_to_blocks(
    lines: list[TextLine],
    labels: list[str],
    gap_factor: float = 1.5,
) -> list[tuple[str, tuple[int, int, int, int], list[TextLine]]]:
    """Merge consecutive same-label lines that are vertically close into blocks."""
    if not lines:
        return []

    heights = [ln.bbox[3] for ln in lines]
    median_h = sorted(heights)[len(heights) // 2] or 1
    max_gap = median_h * gap_factor

    blocks: list[tuple[str, tuple[int, int, int, int], list[TextLine]]] = []
    cur_label = labels[0]
    cur_lines = [lines[0]]

    def bbox_of(group: list[TextLine]) -> tuple[int, int, int, int]:
        x0 = min(l.bbox[0] for l in group)
        y0 = min(l.bbox[1] for l in group)
        x1 = max(l.bbox[0] + l.bbox[2] for l in group)
        y1 = max(l.bbox[1] + l.bbox[3] for l in group)
        return (x0, y0, x1 - x0, y1 - y0)

    for line, label in zip(lines[1:], labels[1:]):
        prev = cur_lines[-1]
        gap = line.bbox[1] - (prev.bbox[1] + prev.bbox[3])
        if label == cur_label and gap <= max_gap:
            cur_lines.append(line)
        else:
            blocks.append((cur_label, bbox_of(cur_lines), cur_lines))
            cur_label = label
            cur_lines = [line]
    blocks.append((cur_label, bbox_of(cur_lines), cur_lines))
    return blocks


def process_page(
    page_image: np.ndarray,
    page_num: int,
    question_engine: OCREngine,
    answer_engine: OCREngine,
    lang: str = "kor+eng",
    conf_threshold: float = 65.0,
    stroke_cv_threshold: float = 0.55,
) -> tuple[list[Block], list[tuple[str, tuple[int, int, int, int]]]]:
    """Returns (blocks, debug_line_classifications)."""
    gray = cv2.cvtColor(page_image, cv2.COLOR_BGR2GRAY) if page_image.ndim == 3 else page_image
    lines = detect_lines(page_image, lang=lang)

    labels = []
    debug = []
    for line in lines:
        result = classify_line(gray, line, conf_threshold=conf_threshold, stroke_cv_threshold=stroke_cv_threshold)
        labels.append(result.label)
        debug.append((result.label, line.bbox))

    merged = _merge_lines_to_blocks(lines, labels)

    blocks = []
    for label, bbox, group in merged:
        x, y, w, h = bbox
        crop = gray[y : y + h, x : x + w]
        engine = answer_engine if label == ANSWER else question_engine
        text = engine.recognize_text(crop)
        confidence = sum(l.mean_conf for l in group) / len(group)
        blocks.append(Block(page=page_num, type=label, text=text, bbox=bbox, confidence=confidence))

    return blocks, debug


def save_debug_overlay(page_image: np.ndarray, debug_lines: list[tuple[str, tuple[int, int, int, int]]], out_path: str) -> None:
    """Draw classified line boxes over the page image for threshold tuning."""
    overlay = page_image.copy()
    for label, (x, y, w, h) in debug_lines:
        color = LABEL_COLORS.get(label, (255, 255, 255))
        cv2.rectangle(overlay, (x, y), (x + w, y + h), color, 2)
    cv2.imwrite(out_path, overlay)


def process_pdf(
    pdf_path: str,
    question_engine: OCREngine,
    answer_engine: OCREngine,
    dpi: int = 300,
    lang: str = "kor+eng",
    conf_threshold: float = 65.0,
    stroke_cv_threshold: float = 0.55,
    debug_dir: str | None = None,
) -> list[Block]:
    pages = render_pdf_pages(pdf_path, dpi=dpi)
    all_blocks: list[Block] = []

    if debug_dir:
        Path(debug_dir).mkdir(parents=True, exist_ok=True)

    for i, page_image in enumerate(pages, start=1):
        blocks, debug_lines = process_page(
            page_image,
            page_num=i,
            question_engine=question_engine,
            answer_engine=answer_engine,
            lang=lang,
            conf_threshold=conf_threshold,
            stroke_cv_threshold=stroke_cv_threshold,
        )
        all_blocks.extend(blocks)
        if debug_dir:
            save_debug_overlay(page_image, debug_lines, str(Path(debug_dir) / f"page_{i:03d}.png"))

    return all_blocks


def write_json(blocks: list[Block], out_path: str) -> None:
    data = [asdict(b) for b in blocks]
    Path(out_path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def write_csv(blocks: list[Block], out_path: str) -> None:
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["page", "type", "text", "x", "y", "w", "h", "confidence"])
        for b in blocks:
            x, y, w, h = b.bbox
            writer.writerow([b.page, b.type, b.text, x, y, w, h, f"{b.confidence:.2f}"])
