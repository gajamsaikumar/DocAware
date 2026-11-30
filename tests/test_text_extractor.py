"""Offline PDF extraction tests; no OCR tools or model downloads required."""
import sys
import unittest
from unittest.mock import MagicMock, Mock, patch

from tools.extract_text import TextExtractor


class PdfExtractionTests(unittest.TestCase):
    def extract_pages(self, texts, modules):
        pdfplumber = MagicMock()
        pdf = pdfplumber.open.return_value.__enter__.return_value
        pdf.pages = [Mock(extract_text=Mock(return_value=text)) for text in texts]
        with patch.dict(sys.modules, {"pdfplumber": pdfplumber, **modules}):
            return TextExtractor().extract_text_with_pages("contract.pdf")

    def test_text_pdf_does_not_require_ocr_dependencies(self):
        pages = self.extract_pages(
            ["Header\nNo refund.", "Service charge."],
            {"pdf2image": None, "pytesseract": None},
        )
        self.assertEqual(pages, [(1, "Header\nNo refund."), (2, "Service charge.")])

    def test_missing_ocr_dependency_keeps_other_pages_and_page_numbers(self):
        with patch("builtins.print") as warning:
            pages = self.extract_pages(
                ["First page", None, "Third page"], {"pdf2image": None},
            )
        self.assertEqual(pages, [(1, "First page"), (2, ""), (3, "Third page")])
        warning.assert_called_once()
        self.assertIn("OCR failed on page 2", warning.call_args.args[0])

    def test_ocr_runs_only_for_page_without_text(self):
        pdf2image = Mock()
        pytesseract = Mock()
        image = object()
        pdf2image.convert_from_path.return_value = [image]
        pytesseract.image_to_string.return_value = "Scanned clause"
        pages = self.extract_pages(
            ["First page", None, "Third page"],
            {"pdf2image": pdf2image, "pytesseract": pytesseract},
        )
        self.assertEqual(pages, [(1, "First page"), (2, "Scanned clause"), (3, "Third page")])
        pdf2image.convert_from_path.assert_called_once_with("contract.pdf", first_page=2, last_page=2)
        pytesseract.image_to_string.assert_called_once_with(image)


if __name__ == "__main__":
    unittest.main()
