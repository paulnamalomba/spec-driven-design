"""Focused tests for pdf_to_md.py. Run: python -m unittest test_pdf_to_md (needs PyMuPDF)."""
import tempfile
import unittest
from pathlib import Path

import pdf_to_md as m


class Slug(unittest.TestCase):
    def test_skill_example(self):
        self.assertEqual(m.slugify("QueAudit System Architecture v2.1"), "queaudit_system_architecture_v2_1")

    def test_separators_accents_and_empty(self):
        self.assertEqual(m.slugify("Réseau / Design - Notes (Draft)"), "reseau_design_notes_draft")
        self.assertEqual(m.slugify("!!!"), "document")


class Title(unittest.TestCase):
    def test_junk_metadata_rejected(self):
        self.assertIsNone(m.clean_title("Untitled"))
        self.assertIsNone(m.clean_title("(unspecified)"))

    def test_office_prefix_and_extension_stripped(self):
        self.assertEqual(m.clean_title("Microsoft Word - Bid Document.docx"), "Bid Document")


class Pages(unittest.TestCase):
    def test_ranges_are_one_based_and_clamped(self):
        self.assertEqual(m.parse_pages("1-3,7,40-41", 10), [0, 1, 2, 6])
        self.assertIsNone(m.parse_pages(None, 10))


class RunningLines(unittest.TestCase):
    def test_repeated_header_and_page_numbers_removed(self):
        pages = [(n, f"ACME Confidential\n\nBody text {n}\n\nPage {n} of 4") for n in range(1, 5)]
        cleaned, removed = m.strip_running_lines(pages)
        self.assertIn("acme confidential", removed)
        for _, text in cleaned:
            self.assertNotIn("ACME", text)
            self.assertNotIn("Page", text)
            self.assertIn("Body text", text)

    def test_short_documents_untouched(self):
        pages = [(1, "Header\nBody"), (2, "Header\nBody")]
        self.assertEqual(m.strip_running_lines(pages)[0], pages)


class Prose(unittest.TestCase):
    def test_ligatures_hyphenation_and_punctuation(self):
        out = m.tidy_prose("The ﬁnal con-\nfiguration is _signed_ .\n")
        self.assertEqual(out, "The final configuration is _signed_.\n")

    def test_lists_tightened_and_stray_bullets_removed(self):
        self.assertEqual(m.tidy_prose("- « one\n\n- • two\n"), "- one\n- two\n")

    def test_code_fences_untouched(self):
        src = "```\nre-\nturn ﬁ\n```\n"
        self.assertEqual(m.on_prose(src, m.tidy_prose), src)


class Headings(unittest.TestCase):
    def test_body_h1s_shift_down_and_emphasis_stripped(self):
        md = "# **Spec**\n\n# **1. Intro**\n\n## 1.1 Scope\n"
        self.assertEqual(m.normalise_headings(md, "Spec"), "# Spec\n\n## 1. Intro\n\n### 1.1 Scope\n")

    def test_title_heading_promoted_not_duplicated(self):
        out = m.normalise_headings("## Spec\n\n## Intro\n", "Spec")
        self.assertEqual(out.count("Spec"), 1)
        self.assertTrue(out.startswith("# Spec\n"))

    def test_missing_title_prepended_and_jumps_clamped(self):
        out = m.normalise_headings("## A\n\n##### B\n", "Doc")
        self.assertEqual(out, "# Doc\n\n## A\n\n### B\n")


class Validate(unittest.TestCase):
    def test_broken_link_bad_heading_and_table(self):
        import pymupdf
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "x.pdf"
            doc = pymupdf.open()
            doc.new_page().insert_text((72, 72), "alpha beta gamma")
            doc.save(pdf)
            md = Path(tmp) / "x.md"
            md.write_text("# X\n\n##Bad\n\n![](./x_assets/none.png)\n\n|a|b|\n|c|d|\n", encoding="utf-8")
            result = m.validate(md, pdf, 0.95)
        joined = " ".join(result["errors"])
        self.assertFalse(result["ok"])
        self.assertIn("space after '#'", joined)
        self.assertIn("broken image link", joined)
        self.assertIn("header separator", joined)


if __name__ == "__main__":
    unittest.main()
