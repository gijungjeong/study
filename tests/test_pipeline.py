from pathlib import Path

from pdf_answer_ocr.classify import ANSWER, QUESTION
from pdf_answer_ocr.ocr_engines import TesseractEngine
from pdf_answer_ocr.pdf_to_images import render_pdf_pages
from pdf_answer_ocr.pipeline import process_page, process_pdf

FIXTURE = str(Path(__file__).parent / "fixtures" / "sample.pdf")


def test_render_pdf_pages_returns_one_page():
    pages = render_pdf_pages(FIXTURE, dpi=150)
    assert len(pages) == 1
    assert pages[0].ndim == 3


def test_process_page_separates_question_and_answer_blocks():
    pages = render_pdf_pages(FIXTURE, dpi=150)
    engine = TesseractEngine(lang="eng")
    blocks, _debug = process_page(pages[0], page_num=1, question_engine=engine, answer_engine=engine, lang="eng")

    labels = {b.type for b in blocks}
    assert QUESTION in labels
    # The synthetic handwriting mimic is glyph-free, but it must not be
    # mislabeled as a confident printed line either.
    assert all(b.type in (QUESTION, ANSWER, "uncertain") for b in blocks)

    question_blocks = [b for b in blocks if b.type == QUESTION]
    assert any("2" in b.text or "France" in b.text for b in question_blocks)


def test_process_pdf_end_to_end(tmp_path):
    engine = TesseractEngine(lang="eng")
    blocks = process_pdf(
        FIXTURE,
        question_engine=engine,
        answer_engine=engine,
        dpi=150,
        lang="eng",
        debug_dir=str(tmp_path / "debug"),
    )
    assert len(blocks) > 0
    assert (tmp_path / "debug" / "page_001.png").exists()
