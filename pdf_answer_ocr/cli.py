"""Command-line entry point.

Example:
    python -m pdf_answer_ocr.cli answers.pdf --out result.json --debug-dir debug/
"""

from __future__ import annotations

import argparse
import sys

from .ocr_engines import build_engine
from .pipeline import process_pdf, write_csv, write_json


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", help="Path to the scanned answer-sheet PDF")
    parser.add_argument("--out", default="result.json", help="Output path (.json or .csv)")
    parser.add_argument("--format", choices=["json", "csv"], default=None, help="Defaults to --out's extension")
    parser.add_argument("--dpi", type=int, default=300, help="Rendering resolution for scanned pages")
    parser.add_argument("--lang", default="kor+eng", help="Tesseract language(s) for region detection")
    parser.add_argument(
        "--question-engine", choices=["tesseract", "easyocr"], default="tesseract", help="OCR engine for printed question regions"
    )
    parser.add_argument(
        "--answer-engine", choices=["tesseract", "easyocr"], default="tesseract", help="OCR engine for handwritten answer regions"
    )
    parser.add_argument("--conf-threshold", type=float, default=65.0, help="Tesseract confidence above which a line is 'printed'")
    parser.add_argument("--stroke-cv-threshold", type=float, default=0.55, help="Stroke-width CV above which a line is 'handwritten'")
    parser.add_argument("--debug-dir", default=None, help="If set, write per-page overlay images showing classification")
    args = parser.parse_args(argv)

    out_format = args.format or ("csv" if args.out.lower().endswith(".csv") else "json")

    question_engine = build_engine(args.question_engine)
    answer_engine = (
        question_engine if args.answer_engine == args.question_engine else build_engine(args.answer_engine)
    )

    blocks = process_pdf(
        args.pdf,
        question_engine=question_engine,
        answer_engine=answer_engine,
        dpi=args.dpi,
        lang=args.lang,
        conf_threshold=args.conf_threshold,
        stroke_cv_threshold=args.stroke_cv_threshold,
        debug_dir=args.debug_dir,
    )

    if out_format == "csv":
        write_csv(blocks, args.out)
    else:
        write_json(blocks, args.out)

    print(f"Wrote {len(blocks)} blocks to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
