"""Offline location regression tests: python -m unittest discover -s tests -v."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from services.document_processor import DocumentProcessor
from tools.extract_text import TextExtractor

# Avoid importing the embedding library or loading/downloading its model.
with patch.dict(sys.modules, {"tools.semantic_scanner": Mock()}):
    from services import risk_analyzer


class DocumentLocationTests(unittest.TestCase):
    def setUp(self):
        self.processor = DocumentProcessor()
        with patch.object(risk_analyzer, "SemanticScanner"):
            self.analyzer = risk_analyzer.RiskAnalyzer()

    def test_spaces_and_blank_lines(self):
        self.assertEqual(
            self.processor.clean_pages([(3, "\n  Heading\t text  \n \t\n  No\u00a0 refund.  \n")]),
            [(3, "\nHeading text\n\nNo refund.\n")],
        )

    def test_line_endings(self):
        for ending in ("\n", "\r\n", "\r", "\v", "\f", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"):
            with self.subTest(ending=repr(ending)):
                self.assertEqual(
                    self.processor.clean_pages([(1, ending.join(("Title", "No refund.")))]),
                    [(1, "Title\nNo refund.")],
                )

    def test_hyphenated_wrap_keeps_later_line_numbers(self):
        for ending in ("\n", "\r\n", "\r"):
            with self.subTest(ending=repr(ending)):
                raw = ending.join(("Payment is non- \t", "  refundable.", "Service charge applies."))
                cleaned = self.processor.clean_pages([(4, raw)])
                self.assertEqual(cleaned, [(4, "Payment is nonrefundable.\n\nService charge applies.")])
                flags = {f["category"]: f for f in self.analyzer.scan(cleaned)}
                self.assertEqual(flags["non_refundable"]["line"], 1)
                self.assertEqual(flags["hidden_fees"]["line"], 3)

    def test_word_wrapped_more_than_once(self):
        self.assertEqual(
            self.processor.clean_pages([(1, "indem-\nnifi-\ncation\nNext line")]),
            [(1, "indemnification\n\n\nNext line")],
        )

    def test_wrap_preserves_remaining_text_on_continuation_line(self):
        self.assertEqual(
            self.processor.clean_pages([(1, "non-\nrefundable payment.\nNext line")]),
            [(1, "nonrefundable\npayment.\nNext line")],
        )

    def test_wrap_keeps_findings_on_continuation_and_later_lines(self):
        for ending in ("\n", "\r\n", "\r", "\v", "\f", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"):
            with self.subTest(ending=repr(ending)):
                raw = ending.join(("Payment is non-", "refundable. Service\tcharge applies.", "Automatic renewal."))
                pages = self.processor.clean_pages([(5, raw)])
                self.assertEqual(pages, [(5, "Payment is nonrefundable.\nService charge applies.\nAutomatic renewal.")])
                flags = {f["category"]: f for f in self.analyzer.scan(pages)}
                for category, line in (("non_refundable", 1), ("hidden_fees", 2), ("auto_renewal", 3)):
                    self.assertEqual((flags[category]["page"], flags[category]["line"]), (5, line))
                self.assertEqual(self.analyzer.find_location("Service charge applies.", pages), (5, 2))

    def test_empty_pages_keep_their_page_numbers(self):
        self.assertEqual(self.processor.clean_pages([(2, ""), (3, " \t")]), [(2, ""), (3, "")])
        self.assertEqual(self.analyzer.scan([(2, ""), (3, "")]), [])

    def test_keeps_inline_hyphens_and_paragraph_and_page_boundaries(self):
        pages = [(2, "non-refundable\nword-\n\nnext\nlist -\nitem\nend-"), (5, "start")]
        self.assertEqual(self.processor.clean_pages(pages), pages)

    def test_page_references_and_page_local_lines(self):
        pages = [(2, "Title\n\nNo refund."), (7, "Header\nNo refund.\nService charge.")]
        flags = {f["category"]: f for f in self.analyzer.scan(self.processor.clean_pages(pages))}
        self.assertEqual((flags["non_refundable"]["page"], flags["non_refundable"]["line"]), (2, 3))
        self.assertEqual(flags["non_refundable"]["pages"], {2, 7})
        self.assertEqual((flags["hidden_fees"]["page"], flags["hidden_fees"]["line"]), (7, 3))

    def test_semantic_location_ignores_blank_lines(self):
        pages = self.processor.clean_pages([(6, "\nHeading\n\nNo refund.")])
        self.assertEqual(self.analyzer.find_location("No refund.", pages), (6, 4))
        self.assertEqual(self.analyzer.find_location("Unrelated sentence.", pages), ("", ""))

    def test_process_document_combines_pages(self):
        pages = [(2, "Title\nNo refund."), (8, "\nService\tcharge.")]
        with patch.object(self.processor.extractor, "extract_text_with_pages", return_value=pages):
            cleaned, text = self.processor.process_document("unused.pdf")
        self.assertEqual(cleaned, [(2, "Title\nNo refund."), (8, "\nService charge.")])
        self.assertEqual(text, "Title\nNo refund.\n\nService charge.")

    def test_txt_extraction_through_scan(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "contract.txt"
            path.write_bytes(b"Header\r\n\r\nNo\trefund.\r\n")
            self.assertEqual(TextExtractor().extract_text_with_pages(str(path)), [(1, "Header\n\nNo\trefund.\n")])
            pages, _ = self.processor.process_document(path)
        flag, = self.analyzer.scan(pages)
        self.assertEqual((flag["page"], flag["line"], flag["pages"]), (1, 3, {1}))


if __name__ == "__main__":
    unittest.main()
