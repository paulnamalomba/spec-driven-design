---
name: convert-pdf-to-md
description: Converts a .pdf into agent-ready Markdown (.md) for developers and agents. Keeps the heading hierarchy, lists, tables and figures, OCRs scanned pages, adds page markers for citations, names the file in snake_case from the document title, and validates the result against the PDF.
---

# Skill: PDF to Markdown for developers and agents

## Purpose

Turn a `.pdf` into one Markdown file that a developer can read and an agent can search, quote and cite. The output is a faithful **transcript** of the document, not a summary. It has:

- a snake_case filename taken from the document title;
- one H1 (the title) and a heading ladder with no skipped levels;
- lists, pipe tables, bold and italic text;
- figures extracted to `{slug}_assets/` and linked at the place they appear;
- `<!-- page: N -->` markers, so a reader can cite "page 14";
- YAML front matter with the title, source file, page count, date and converter.

## Rules

1. **Transcript, not summary.** Keep every word, number, list item, table cell, caption and footnote. Keep the source wording as it is, typos included.
2. **One source of truth.** The PDF wins any disagreement. A fix you make in the review must match the page.
3. **Leave the source in place.** Write the output beside the PDF unless the user names another folder. Overwrite an earlier conversion only when the user asks for it (`--force`).
4. **Report gaps honestly.** If a page cannot be read (an unreadable scan, a flattened chart), say which page and why. Keep a visible note at that place: `> [!NOTE] Page 7: chart image only; values not extractable.`

## Setup

The converter is this skill's `scripts/pdf_to_md.py`. It uses PyMuPDF and `pymupdf4llm`, and uses `ocrmypdf` for scanned pages when it is on `PATH`.

```bash
python3 -m venv .venv-pdf && .venv-pdf/bin/pip install pymupdf4llm   # once per machine or project
PY=.venv-pdf/bin/python
SCRIPT=<this skill folder>/scripts/pdf_to_md.py
```

Put the virtual environment in a scratch or ignored folder, not in the user's repository. If Python packages cannot be installed, use the [fallback](#fallback-without-pymupdf4llm).

## Steps

### Step 1: Triage

```bash
$PY $SCRIPT triage input.pdf
```

The JSON report gives the page count, encryption, the title and its source (`metadata`, `first-page-largest-font` or `filename`), the slug, the page kinds (`text`, `scanned`, `graphic`, `empty`) and the OCR route.

- **Encrypted and needs a password:** stop and ask the user for the password or an unlocked copy.
- **Scanned pages with `"ocr": "unavailable"`:** tell the user that OCR needs `ocrmypdf` (preferred) or `tesseract`. Convert the text pages and flag the scanned ones.
- **Weak title** (a file-name title, or a fragment such as one word): read page 1 and choose the real title. Pass it with `--title` in Step 2.

**Done when** you know the title, the slug, and which pages need OCR.

### Step 2: Convert

```bash
$PY $SCRIPT convert input.pdf [--out-dir DIR] [--title "Real Title"]
```

| Option | Use |
| --- | --- |
| `--title`, `--name` | Override the title, or only the slug source. |
| `--pages 1-5,9` | Convert part of a long document (1-based). |
| `--ocr auto\|force\|off` | `auto` OCRs only when scanned pages exist. Use `force` when the text layer is garbage (wrong characters, `(cid:N)`). |
| `--keep-headers` | Keep running headers and footers. They are dropped by default. |
| `--no-page-markers`, `--no-front-matter` | Only when the user asks for plain Markdown. |
| `--dpi`, `--min-image-px` | Figure resolution (default 150) and the size below which images count as decoration (default 24 px). |
| `--force` | Replace an earlier conversion. |

The script:

1. OCRs scanned pages with `ocrmypdf --skip-text` (or `--force-ocr`) into a temporary copy. The source PDF is never changed.
2. Converts with `pymupdf4llm`, page by page. Its layout engine sets the reading order for multi-column pages, finds headings and tables, and drops page headers and footers.
3. Removes lines that repeat at the top or bottom of most pages, and bare page numbers.
4. Repairs the text: ligatures (`ﬁ` to `fi`), soft hyphens, words split across lines, spaces before punctuation, loose lists, stray bullet glyphs. Fenced code stays as it is.
5. Moves figures to `{slug}_assets/page{NNN}_img{NN}.png` and links them as `![alt](./{slug}_assets/...)`. Decorative images are deleted.
6. Normalises headings. It removes emphasis inside headings and makes the title the only H1. If the body also uses H1, every body heading moves down one level. Level jumps (H2 to H5) are clamped.

**Done when** the command prints its JSON summary. Note `running_lines_removed`: if it lists real content, run again with `--keep-headers` and remove the headers by hand.

### Step 3: Review against the PDF

The script gets the structure mostly right. The review finds what it cannot. Open the Markdown next to the PDF. Use `pdftotext -f N -l N -layout input.pdf -` or render a page to check one page.

Check each page section for these defect classes, and fix them in the Markdown:

| Defect | Fix |
| --- | --- |
| **Merged or split headings** (`## Title** **1. Intro`, a heading cut over two lines) | Split or join so each heading is one line at the right level. Match the source numbering (`1`, `1.1`, `1.1.1` are H2, H3, H4 under the title). |
| **False headings** (bold body lines or figure labels shown as headings) | Change them back to paragraphs or `**bold**`. |
| **Tables** with shifted cells, a missing header row or merged cells | Rebuild the pipe table from the page. For merged cells, repeat the value in each cell, or use an HTML `<table>` when repeating would mislead. Keep a table that spans pages as one table, after the first marker. |
| **Reading order** (columns mixed, sidebars inside a paragraph) | Restore the source order. Put sidebars and callouts after the paragraph as `>` blockquotes. |
| **Figures** with the caption detached or no image (vector drawings) | Put the caption directly under the image as the alt text and an italic line. For a vector diagram with no image, add a `> [!NOTE]` that describes it, or render the region (`pdftoppm -r 150 -f N -l N -png`). |
| **Lists** with lost numbering or nesting | Restore `1.` numbering and two-space nesting from the page. |
| **Code, commands, formulas** | Put code and console text in fenced blocks with a language tag. Write formulas as `$...$` / `$$...$$` LaTeX, or keep them as text when the user's renderer has no LaTeX. |
| **Footnotes and links** | Use `[^n]` footnotes at the end of the section. Keep URLs as Markdown links. |
| **OCR errors** (`rn` for `m`, `0` for `O`, broken words) | Correct them from the image. Keep anything unclear as is, with a `<!-- ocr? -->` marker. |

Scope: review every page of a document of 30 pages or fewer. For a longer document, review every page with a table, figure, formula, code or OCR, plus the first page, the last page and every tenth page. Name the reviewed pages in the report.

**Done when** every page in scope has been compared with the PDF and every defect class above has been fixed or reported.

### Step 4: Validate

```bash
$PY $SCRIPT validate output.md input.pdf
```

The command exits with 1 on errors. It checks:

- **Text coverage:** the share of PDF words found in the Markdown. Running headers and footers are excluded. The default floor is 95 % (`--min-coverage`).
- **Headings:** a space after `#`, no level deeper than 6, no skipped level, exactly one H1.
- **Image links:** every local image link resolves.
- **Tables:** a separator row and the same column count in every row.
- **Characters:** replacement characters (`�`), unmapped glyphs (`(cid:N)`) and leftover ligatures.
- **Page markers:** one marker per page.

For a scanned PDF, the coverage check reports "too small to measure". Your Step 3 review then stands in for it.

**Done when** the command exits with 0 and every warning is fixed or explained in the report. Run it again after each fix in Step 3.

### Step 5: Report

Tell the user:

- the output path and the assets folder, with the image count;
- the title and its source, and the OCR route used;
- the coverage figure and any warnings left, with the reason for each;
- the pages reviewed, and any pages or elements that could not be transcribed.

## Fallback without pymupdf4llm

Use this only when the packages cannot be installed. It costs more review work.

1. Text: `pdftotext -layout input.pdf -` (Poppler). For scans, run `ocrmypdf --skip-text input.pdf ocr.pdf` first.
2. Title: `pdfinfo input.pdf` (the `Title:` line), else the first page.
3. Figures: `pdfimages -png -p input.pdf {slug}_assets/img` writes the embedded images with page numbers.
4. Build the Markdown by hand to the same output contract. Then run Steps 3 to 5. Without PyMuPDF the `validate` command cannot run, so do its checks by hand.

For documents dense with formulas or complex tables, `docling` or `marker` give better results when they are already installed. Use their Markdown as the Step 2 output, then run Steps 3 to 5.

## Output contract

```text
<out-dir>/
├── <slug>.md          # front matter, # Title, <!-- page: N --> sections
└── <slug>_assets/     # page001_img01.png, ... (omitted when the PDF has no figures)
```

The slug rule follows `convert-docx-to-md`: lowercase; spaces, hyphens, slashes and dots become `_`; other non-alphanumeric characters are removed. "QueAudit System Architecture v2.1" becomes `queaudit_system_architecture_v2_1.md`.
