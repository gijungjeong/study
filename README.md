# study

스캔된 학생 답안지(PDF)에서 텍스트를 추출하고, **문제(인쇄 텍스트)** 와 **답안(손글씨)** 을
자동으로 구분해 구조화된 JSON/CSV로 저장하는 OCR 파이프라인입니다.

## 동작 방식

시험지마다 레이아웃이 달라 위치 기반으로는 문제/답안을 구분할 수 없기 때문에,
**내용 기반**으로 각 텍스트 줄(line)을 분류합니다.

1. `pdf_answer_ocr/pdf_to_images.py` — PDF 각 페이지를 이미지로 렌더링 (PyMuPDF)
2. `pdf_answer_ocr/region_detection.py` — Tesseract의 레이아웃 분석으로 줄 단위 영역 검출
   (문자 인식 자체가 틀려도 박스 위치는 대체로 잘 잡습니다)
3. `pdf_answer_ocr/classify.py` — 각 줄을 아래 두 신호로 분류
   - Tesseract OCR 신뢰도 (인쇄 폰트일수록 높게 나오는 경향)
   - 획 굵기 변동계수(stroke-width CV): 인쇄 글자는 획 두께가 일정하고,
     손글씨는 필압/속도에 따라 두께가 불규칙합니다 (distance transform 기반 추정)
4. `pdf_answer_ocr/ocr_engines.py` — 분류된 영역별로 실제 텍스트 인식
   (기본은 Tesseract, 손글씨용으로 EasyOCR을 선택적으로 사용 가능)
5. `pdf_answer_ocr/pipeline.py` — 같은 종류의 인접한 줄을 문단 블록으로 병합 후
   페이지별 JSON/CSV로 출력, 디버그용 오버레이 이미지 생성

⚠️ 손글씨(특히 악필) 인식은 로컬/오픈소스 엔진의 한계상 완벽하지 않습니다.
분류 임계값(`--conf-threshold`, `--stroke-cv-threshold`)은 실제 스캔 샘플에 맞춰
`--debug-dir` 오버레이 이미지를 보며 튜닝하는 것을 권장합니다.

## 설치 (uv)

```bash
# Tesseract + 한국어 언어팩 (시스템 패키지, uv와 무관하게 필요)
sudo apt-get install -y tesseract-ocr tesseract-ocr-kor

uv sync                    # 기본 의존성만 설치
uv sync --extra easyocr    # (선택) 손글씨 인식 정확도를 높이고 싶다면 EasyOCR 포함 설치
```

## 사용법

```bash
uv run pdf-answer-ocr answers.pdf \
  --out result.json \
  --dpi 300 \
  --lang kor+eng \
  --debug-dir debug/
```

`python -m pdf_answer_ocr.cli answers.pdf ...` 형태로도 동일하게 실행할 수 있습니다 (`uv run` 대신).

- `--out result.csv` 로 지정하면 CSV로 저장됩니다.
- `--answer-engine easyocr` 로 답안(손글씨) 영역만 EasyOCR로 인식할 수 있습니다.
- `--debug-dir` 를 지정하면 페이지별로 분류 결과를 박스로 표시한 이미지가 저장됩니다
  (초록색 = question, 빨간색 = answer, 회색 = uncertain). 임계값 튜닝에 사용하세요.

출력 예시 (JSON):

```json
[
  {
    "page": 1,
    "type": "question",
    "text": "1. 다음 중 옳은 것은?",
    "bbox": [80, 120, 900, 60],
    "confidence": 91.2
  },
  {
    "page": 1,
    "type": "answer",
    "text": "...",
    "bbox": [80, 200, 900, 150],
    "confidence": 22.4
  }
]
```

## 테스트

실제 스캔 답안지 없이도 회귀 테스트가 가능하도록, 인쇄 텍스트와
손글씨를 흉내 낸 합성 PDF(`tests/fixtures/sample.pdf`, `make_fixture.py`로 생성)를 사용합니다.

```bash
uv run pytest tests/ -v
```
