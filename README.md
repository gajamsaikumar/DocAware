# 🦞 DocAware

**Upload a contract, find clauses that may need a closer look, and ask questions about the document.**

DocAware is a Streamlit project built for the DataVita OpenClaw Challenge. It combines an OpenClaw scan with local text analysis, then presents potential findings alongside the document.

One engineering detail I worked on was preserving useful source locations. PDF extraction can split words across lines or introduce inconsistent spacing. DocAware cleans that text while retaining page and line positions in the extracted text, so findings remain easier to check against the original.

![DocAware architecture](docsarchitecture.png)

## What it does

- Accepts PDF, DOCX and TXT files.
- Extracts PDF text page by page, with OCR fallback for scanned PDFs when the required tools are installed. DOCX and TXT content is treated as one page.
- Uses an OpenClaw agent to look for potential contract red flags.
- If the agent returns no findings, runs local regex and sentence-embedding checks.
- Displays detected clauses, a rule-based risk summary and a PDF preview.
- Provides suggested follow-up questions and a Mistral-powered document Q&A assistant.

## How the scan works

1. `DocumentProcessor` extracts and cleans text while retaining page boundaries.
2. DocAware asks the OpenClaw agent to return potential findings as structured JSON.
3. If no findings are returned, local checks use regex patterns and the `all-MiniLM-L6-v2` sentence-embedding model. Regex checks match text patterns; sentence embeddings compare sentences by meaning.
4. Similar findings are combined, then the dashboard displays their categories and a rule-based score.
5. Users can ask follow-up questions about the document and scan results.

The cleaner normalises spacing within each line and joins words split by hyphenated line wraps. It keeps the continuation line's place, including a blank line when needed, so findings later on the page retain their line numbers.

Regex findings include page and line positions from the extracted text. Semantic matches and agent-provided locations can be approximate or unavailable. Extracted line numbers may differ from the original document's visual layout, so check each result against the original.

## Regression tests

The text-cleaning regression tests cover spacing, different line endings, wrapped words and findings later in the document. After installing the Python dependencies, run them with:

```sh
python -m unittest discover -s tests -v
```

These tests run offline without loading the sentence-embedding model. They check text cleaning and location handling; they do not establish the accuracy of contract-risk detection, OCR or live OpenClaw and Mistral responses.

## Built with

Python · Streamlit · OpenClaw · Mistral API · sentence-transformers · scikit-learn · PyMuPDF · pdfplumber · python-docx · Tesseract OCR · Docker

## Run locally

### Prerequisites

Before running DocAware, ensure you have:

- Python 3.10+
- OpenClaw installed locally
- A Mistral API key
- Tesseract OCR (optional, for scanned PDF support)

### Setup

Clone the repository:

```bash
git clone https://github.com/gajamsaikumar/DocAware.git
cd DocAware
```

Create and activate a virtual environment:

**Windows Command Prompt**

```bat
python -m venv venv
venv\Scripts\activate
```

**macOS / Linux**

```sh
python3 -m venv venv
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```env
MISTRAL_API_KEY=your_api_key_here
```

Optional (Windows OCR support):

```env
TESSERACT_PATH=C:\Program Files\Tesseract-OCR\tesseract.exe
```

### Running the application

Start OpenClaw in one terminal:

```bash
openclaw gateway --force
```

Run DocAware in a second terminal:

```bash
python -m streamlit run app.py
```

---

Open the application:

```text
http://localhost:8501
```

For scanned PDF support, also install Tesseract OCR, Poppler and the optional Python dependency `pdf2image`. OCR means optical character recognition: converting text in images into machine-readable text. Tesseract and Poppler must be available to the application.

```sh
python -m pip install pdf2image
```

## Limitations

DocAware highlights potential issues for further investigation; it does not provide legal advice. Its score is based on detected categories, not a validated measure of legal risk. Extraction quality, OCR, model output and external service availability can affect the results.
