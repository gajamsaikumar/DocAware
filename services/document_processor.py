import re
import os
import pytesseract
from tools.extract_text import TextExtractor

class DocumentProcessor:
    """Handles document text extraction, cleaning, and preprocessing."""

    def __init__(self):
        tesseract_path = os.getenv("TESSERACT_PATH")
        if tesseract_path:
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
        self.extractor = TextExtractor()

    def clean_pages(self, page_texts):
        """Normalise spaces and wrapped words without shifting page line numbers."""

        clean_page_texts = []
        for page_num, page in page_texts:
            # Recognise the same line boundaries as RiskAnalyzer.splitlines().
            lines = [re.sub(r'\s+', ' ', line).strip()
                     for line in re.split(r'\r\n|[\n\r\v\f\x1c-\x1e\x85\u2028\u2029]', page)]

            # Move a wrapped word's continuation onto its starting line, keeping
            # the continuation line slot so later findings retain their location.
            # Work backwards to handle words wrapped across several lines.
            for i in range(len(lines) - 2, -1, -1):
                if re.search(r'\w-$', lines[i]):
                    continuation = re.match(r'(\w+\S*)\s*(.*)', lines[i + 1])
                    if continuation:
                        lines[i] = lines[i][:-1] + continuation.group(1)
                        lines[i + 1] = continuation.group(2)

            clean_page_texts.append((page_num, '\n'.join(lines)))

        return clean_page_texts

    def process_document(self, file_path):
        """Extract, clean, and combine document text for downstream analysis."""

        page_texts = self.extractor.extract_text_with_pages(str(file_path))
        clean_page_texts = self.clean_pages(page_texts)
        clean_text = "\n".join([t for _, t in clean_page_texts])

        return clean_page_texts, clean_text
