#!/usr/bin/env python3
"""Triage, convert and validate a PDF as agent-ready Markdown.

Subcommands:
  triage   <pdf>                  JSON report: text layer per page, scans, title, engine choice.
  convert  <pdf> [--out-dir DIR]  Write <snake_case_title>.md and <snake_case_title>_assets/.
  validate <md> <pdf>             Check coverage, headings, image links and tables. Exit 1 on errors.

Needs PyMuPDF and pymupdf4llm (`pip install pymupdf4llm`). Uses `ocrmypdf` for scanned pages
when it is on PATH. Standard library otherwise.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

try:
    import pymupdf  # PyMuPDF >= 1.24
except ImportError:  # pragma: no cover - old installs
    try:
        import fitz as pymupdf  # type: ignore
    except ImportError:
        sys.exit("PyMuPDF is missing. Install it: pip install pymupdf4llm")

LIGATURES = {
    "ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi",
    "ﬄ": "ffl", "ﬅ": "st", "ﬆ": "st", "­": "",
}
JUNK_TITLES = re.compile(r"^(untitled|document\d*|microsoft word\s*-?.*|slide \d+|\(unspecified\))$", re.I)
PAGE_NUMBER_LINE = re.compile(r"^\s*(?:page\s*)?[-–—]?\s*\d{1,4}\s*(?:(?:of|/)\s*\d{1,4})?\s*[-–—]?\s*$", re.I)
IMAGE_LINK = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)")
SCANNED_MIN_CHARS = 40
SCANNED_IMAGE_COVER = 0.6


# --------------------------------------------------------------------------- helpers

def slugify(text: str) -> str:
    """'QueAudit System Architecture v2.1' -> 'queaudit_system_architecture_v2_1'."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[\s\-/\\.]+", "_", text.lower())
    text = re.sub(r"[^a-z0-9_]", "", text)
    text = re.sub(r"_+", "_", text).strip("_")
    return text[:80].rstrip("_") or "document"


def clean_title(raw: str | None) -> str | None:
    if not raw:
        return None
    t = re.sub(r"\s+", " ", raw).strip()
    t = re.sub(r"^microsoft (word|powerpoint|excel)\s*-\s*", "", t, flags=re.I)
    t = re.sub(r"\.(docx?|pptx?|xlsx?|pdf|odt|rtf)$", "", t, flags=re.I).strip()
    if len(t) < 3 or JUNK_TITLES.match(t):
        return None
    return t


def first_heading(chunks: list[tuple[int, str]]) -> str | None:
    """First Markdown heading of the converted text (best title source for OCR output)."""
    for _, text in chunks:
        for m in re.finditer(r"^#{1,6}\s+(.+?)\s*$", text, flags=re.M):
            title = clean_title(heading_text(m.group(1)))
            if title:
                return title
    return None


def first_page_title(doc) -> str | None:
    """Largest-font text in the top 60 % of the first page with text."""
    for page in doc.pages(0, min(3, doc.page_count)):
        spans = []
        limit = page.rect.height * 0.6
        for block in page.get_text("dict").get("blocks", []):
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    if span["text"].strip() and span["bbox"][1] < limit:
                        spans.append((round(span["size"], 1), span["bbox"][1], span["text"].strip()))
        if not spans:
            continue
        top = max(s[0] for s in spans)
        words = [s[2] for s in sorted(spans, key=lambda s: s[1]) if s[0] == top]
        return clean_title(" ".join(words)[:200])
    return None


def resolve_title(doc, pdf: Path) -> tuple[str, str]:
    meta = clean_title((doc.metadata or {}).get("title"))
    if meta:
        return meta, "metadata"
    body = first_page_title(doc)
    if body:
        return body, "first-page-largest-font"
    return pdf.stem.replace("_", " ").replace("-", " "), "filename"


def parse_pages(spec: str | None, count: int) -> list[int] | None:
    """'1-3,7' (1-based) -> [0, 1, 2, 6]."""
    if not spec:
        return None
    out: set[int] = set()
    for part in spec.split(","):
        a, _, b = part.strip().partition("-")
        lo, hi = int(a), int(b or a)
        out.update(range(max(lo, 1) - 1, min(hi, count)))
    return sorted(out)


def page_profile(page) -> dict:
    text = page.get_text().strip()
    area = abs(page.rect) or 1
    cover = 0.0
    for info in page.get_image_info():
        r = pymupdf.Rect(info["bbox"]) & page.rect
        cover += abs(r)
    cover = min(cover / area, 1.0)
    if len(text) >= SCANNED_MIN_CHARS:
        kind = "text"
    elif cover >= SCANNED_IMAGE_COVER:
        kind = "scanned"
    elif page.get_drawings() or cover > 0:
        kind = "graphic"
    else:
        kind = "empty"
    return {"page": page.number + 1, "chars": len(text), "image_cover": round(cover, 2), "kind": kind}


def split_fences(md: str):
    """Yield (is_code, chunk) so transforms skip fenced code."""
    buf, code = [], False
    for line in md.splitlines(keepends=True):
        if line.lstrip().startswith("```"):
            if not code:
                if buf:
                    yield False, "".join(buf)
                buf, code = [line], True
            else:
                buf.append(line)
                yield True, "".join(buf)
                buf, code = [], False
            continue
        buf.append(line)
    if buf:
        yield code, "".join(buf)


def on_prose(md: str, fn) -> str:
    return "".join(chunk if code else fn(chunk) for code, chunk in split_fences(md))


# --------------------------------------------------------------------------- triage

def triage(pdf: Path) -> dict:
    doc = pymupdf.open(pdf)
    encrypted = bool(doc.needs_pass)
    if encrypted and not doc.authenticate(""):
        return {"file": str(pdf), "encrypted": True, "error": "password required"}
    pages = [page_profile(p) for p in doc]
    kinds = collections.Counter(p["kind"] for p in pages)
    title, source = resolve_title(doc, pdf)
    scanned = [p["page"] for p in pages if p["kind"] == "scanned"]
    if scanned and shutil.which("ocrmypdf"):
        ocr = "ocrmypdf"
    elif scanned:
        ocr = "pymupdf4llm-tesseract" if shutil.which("tesseract") else "unavailable"
    else:
        ocr = "not-needed"
    return {
        "file": str(pdf),
        "pages": doc.page_count,
        "encrypted": encrypted,
        "title": title,
        "title_source": source,
        "slug": slugify(title),
        "has_outline": bool(doc.get_toc()),
        "page_kinds": dict(kinds),
        "scanned_pages": scanned,
        "ocr": ocr,
        "per_page": pages,
    }


# --------------------------------------------------------------------------- convert

def run_ocr(pdf: Path, workdir: Path, force: bool) -> Path:
    out = workdir / "ocr.pdf"
    cmd = ["ocrmypdf", "--force-ocr" if force else "--skip-text", "--output-type", "pdf",
           "--quiet", str(pdf), str(out)]
    subprocess.run(cmd, check=True)
    return out


def to_chunks(doc, pages, assets: Path, dpi: int, use_ocr: bool, keep_headers: bool) -> list[tuple[int, str]]:
    import pymupdf4llm  # imported late so `triage` works without it

    assets.mkdir(parents=True, exist_ok=True)
    kwargs = dict(page_chunks=True, write_images=True, image_path=str(assets), image_format="png",
                  dpi=dpi, pages=pages, force_text=True, show_progress=False, filename="img",
                  header=keep_headers, footer=keep_headers, use_ocr=use_ocr)
    chunks = pymupdf4llm.to_markdown(doc, **kwargs)
    out = []
    for i, ch in enumerate(chunks):
        meta = ch.get("metadata", {})
        number = meta.get("page_number") or meta.get("page") or ((pages[i] + 1) if pages else i + 1)
        out.append((int(number), ch.get("text", "")))
    return out


def norm_line(line: str) -> str:
    """Compare header/footer lines without emphasis marks or changing numbers."""
    return re.sub(r"\d+", "#", re.sub(r"[*_`]", "", line)).strip().lower()


def strip_running_lines(pages: list[tuple[int, str]]) -> tuple[list[tuple[int, str]], list[str]]:
    """Drop lines repeated at the top or bottom of most pages, and bare page numbers."""
    if len(pages) < 3:
        return pages, []
    def edge_indexes(lines: list[str]) -> set[int]:
        nonblank = [i for i, l in enumerate(lines) if l.strip()]
        depth = 2 if len(nonblank) >= 6 else 1  # short pages: only the outermost lines
        return set(nonblank[:depth] + nonblank[-depth:])

    edge = collections.Counter()
    for _, text in pages:
        lines = text.splitlines()
        for key in {norm_line(lines[i]) for i in edge_indexes(lines)}:
            edge[key] += 1
    threshold = max(3, int(len(pages) * 0.5))
    running = {k for k, v in edge.items()
               if v >= threshold and k and not k.startswith(("#", "|", "!["))}  # never headings/tables/images
    removed = sorted(running)
    cleaned = []
    for number, text in pages:
        lines = text.splitlines()
        edges = edge_indexes(lines)
        keep = [l for i, l in enumerate(lines)
                if not (i in edges and (norm_line(l) in running or PAGE_NUMBER_LINE.match(l)))]
        cleaned.append((number, "\n".join(keep)))
    return cleaned, removed


def tidy_prose(text: str) -> str:
    for k, v in LIGATURES.items():
        text = text.replace(k, v)
    text = re.sub(r"([a-z])-\n([a-z])", r"\1\2", text)                 # line-break hyphenation
    text = re.sub(r"(\*\*|__|\*|_) +([.,;:!?)])", r"\1\2", text)       # '_x_ .' -> '_x_.'
    text = re.sub(r"[ \t]+\n", "\n", text)                             # trailing spaces
    item = r"[ \t]*(?:[-*+]|\d+[.)])[ \t]"
    text = re.sub(r"^([ \t]*[-*+][ \t])[\u00ab\u00bb\u2022\u00b7\u25cf\u25aa\u25cb\u25e6\u25a0\u25a1\u27a2\u27a4\u2713\u2714\u2013-][ \t]+",
                  r"\1", text, flags=re.M)                             # '- • x' / OCR '- « x'
    text = re.sub(rf"(^{item}.*)\n\n(?={item})", r"\1\n", text, flags=re.M)  # tight lists
    return text


def heading_text(raw: str) -> str:
    t = raw.strip()
    for _ in range(3):  # '**_x_**' -> 'x'
        t = re.sub(r"^(\*\*|__|\*|_)(.+?)\1$", r"\2", t).strip()
    return t


def normalise_headings(md: str, title: str) -> str:
    """Strip emphasis in headings, keep one H1 (the title), never skip a level.

    When body sections are also H1, every body heading moves down one level so the
    hierarchy survives (H1 -> H2, H2 -> H3, ...).
    """
    heads = [(len(m.group(1)), heading_text(m.group(2)))
             for code, chunk in split_fences(md) if not code
             for m in re.finditer(r"^(#{1,6})\s*(.+?)\s*$", chunk, flags=re.M)]
    is_title = lambda txt: txt.lower() == title.lower()
    body_h1 = sum(lvl == 1 and not is_title(txt) for lvl, txt in heads)
    shift = 1 if body_h1 else 0
    out, prev, seen_h1 = [], 1, False
    for code, chunk in split_fences(md):
        if code:
            out.append(chunk)
            continue
        lines = []
        for line in chunk.splitlines(keepends=True):
            m = re.match(r"^(#{1,6})\s*(.+?)\s*$", line)
            if not m:
                lines.append(line)
                continue
            level, text = len(m.group(1)), heading_text(m.group(2))
            if is_title(text) and not seen_h1:  # the title heading becomes the one H1
                seen_h1, prev = True, 1
                lines.append(f"# {text}\n")
                continue
            level = max(2, min(level + shift, prev + 1, 6))
            prev = level
            lines.append(f"{'#' * level} {text}\n")
        out.append("".join(lines))
    body = "".join(out)
    if not seen_h1:
        body = f"# {title}\n\n{body.lstrip()}"
    return body


def relink_images(text: str, number: int, assets: Path, counter: collections.Counter) -> str:
    def repl(m):
        src = Path(m.group(2))
        found = assets / src.name
        if not found.exists():
            return m.group(0)
        counter[number] += 1
        name = f"page{number:03d}_img{counter[number]:02d}{found.suffix.lower()}"
        found.rename(assets / name)
        alt = m.group(1).strip() or f"Figure on page {number}"
        return f"![{alt}](./{assets.name}/{name})"
    return IMAGE_LINK.sub(repl, text)


def drop_tiny_images(assets: Path, min_px: int) -> set[str]:
    gone = set()
    for f in assets.glob("*"):
        try:
            pix = pymupdf.Pixmap(str(f))
            if pix.width < min_px and pix.height < min_px:
                f.unlink()
                gone.add(f.name)
        except Exception:
            pass
    return gone


def convert(args) -> dict:
    pdf = Path(args.pdf).resolve()
    out_dir = Path(args.out_dir or pdf.parent).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    report = triage(pdf)
    if report.get("error"):
        sys.exit(f"{pdf.name}: {report['error']}")

    with tempfile.TemporaryDirectory() as tmp:
        source, ocr_used = pdf, "none"
        need_ocr = args.ocr == "force" or (args.ocr == "auto" and report["scanned_pages"])
        if need_ocr and shutil.which("ocrmypdf"):
            source, ocr_used = run_ocr(pdf, Path(tmp), args.ocr == "force"), "ocrmypdf"
        elif need_ocr:
            ocr_used = "pymupdf4llm-tesseract"
        doc = pymupdf.open(source)
        if doc.needs_pass:
            doc.authenticate("")
        pages = parse_pages(args.pages, doc.page_count)
        staged = Path(tmp) / "assets"  # final name depends on the title, known after conversion
        chunks = to_chunks(doc, pages, staged, args.dpi, ocr_used == "pymupdf4llm-tesseract", args.keep_headers)

        title, title_source = report["title"], report["title_source"]
        if ocr_used != "none" and title_source != "metadata":  # OCR font sizes are unreliable
            heading = first_heading(chunks)
            if heading:
                title, title_source = heading, "first-heading-after-ocr"
        if args.title:
            title, title_source = args.title, "argument"
        slug = slugify(args.name or title)
        md_path, assets = out_dir / f"{slug}.md", out_dir / f"{slug}_assets"
        if (md_path.exists() or assets.exists()) and not args.force:
            sys.exit(f"{md_path} or {assets} exists. Pass --force to overwrite.")
        if assets.exists():
            shutil.rmtree(assets)
        shutil.move(str(staged), str(assets))

    removed: list[str] = []
    if not args.keep_headers:
        chunks, removed = strip_running_lines(chunks)
    tiny = drop_tiny_images(assets, args.min_image_px)
    counter: collections.Counter = collections.Counter()
    parts = []
    for number, text in chunks:
        text = IMAGE_LINK.sub(lambda m: "" if Path(m.group(2)).name in tiny else m.group(0), text)
        text = relink_images(text, number, assets, counter)
        text = on_prose(text, tidy_prose).strip()
        marker = f"<!-- page: {number} -->\n\n" if not args.no_page_markers else ""
        parts.append(marker + text if text else marker.rstrip())
    body = normalise_headings("\n\n".join(parts), title)
    body = re.sub(r"\n{3,}", "\n\n", body).strip() + "\n"

    import pymupdf4llm
    front = {
        "title": title,
        "source": pdf.name,
        "pages": report["pages"] if pages is None else f"{len(pages)} of {report['pages']}",
        "converted": dt.date.today().isoformat(),
        "converter": f"pymupdf4llm {pymupdf4llm.__version__}" + (f" + {ocr_used}" if ocr_used != "none" else ""),
    }
    header = "---\n" + "".join(f"{k}: {json.dumps(v, ensure_ascii=False)}\n" for k, v in front.items()) + "---\n\n"
    md_path.write_text(header + body if not args.no_front_matter else body, encoding="utf-8")
    if assets.exists() and not any(assets.iterdir()):
        assets.rmdir()
    return {
        "markdown": str(md_path),
        "assets": str(assets) if assets.exists() else None,
        "images": sum(counter.values()),
        "title": title,
        "title_source": title_source,
        "ocr": ocr_used,
        "running_lines_removed": removed,
        "scanned_pages": report["scanned_pages"],
    }


# --------------------------------------------------------------------------- validate

def words(text: str) -> collections.Counter:
    text = unicodedata.normalize("NFKC", text).lower().replace("-\n", "")
    return collections.Counter(re.findall(r"[a-z0-9]{2,}", text))


def strip_markdown(md: str) -> str:
    md = re.sub(r"^---\n.*?\n---\n", "", md, flags=re.S)
    md = re.sub(r"<!--.*?-->", " ", md, flags=re.S)
    md = IMAGE_LINK.sub(" ", md)
    md = re.sub(r"\]\([^)]*\)", "]", md)
    return re.sub(r"[#*_`|>\[\]]", " ", md)


def validate(md_path: Path, pdf: Path, min_coverage: float) -> dict:
    md = md_path.read_text(encoding="utf-8")
    errors, warnings = [], []

    in_code, prev, h1 = False, 0, 0
    for n, line in enumerate(md.splitlines(), 1):
        if line.lstrip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if re.match(r"^#{1,6}[^#\s]", line):
            errors.append(f"line {n}: heading needs a space after '#'")
        if re.match(r"^#{7,}", line):
            errors.append(f"line {n}: heading deeper than 6 levels")
        m = re.match(r"^(#{1,6})\s", line)
        if m:
            level = len(m.group(1))
            h1 += level == 1
            if prev and level > prev + 1:
                warnings.append(f"line {n}: heading jumps from H{prev} to H{level}")
            prev = level
    if h1 != 1:
        warnings.append(f"expected one H1, found {h1}")

    for m in IMAGE_LINK.finditer(md):
        target = m.group(2)
        if re.match(r"^[a-z]+:", target):
            continue
        if not (md_path.parent / target).resolve().exists():
            errors.append(f"broken image link: {target}")

    block: list[str] = []
    for line in md.splitlines() + [""]:
        if line.lstrip().startswith("|"):
            block.append(line)
            continue
        if block:
            cols = {len(re.findall(r"(?<!\\)\|", r.strip().strip("|"))) + 1 for r in block}
            if len(block) > 1 and not re.match(r"^\s*\|?\s*:?-{3,}", block[1]):
                errors.append(f"table without a header separator: {block[0][:60]}")
            if len(cols) > 1:
                warnings.append(f"table rows have uneven column counts {sorted(cols)}: {block[0][:60]}")
            block = []

    for bad, label in (("�", "replacement characters"), ("(cid:", "unmapped (cid:N) glyphs")):
        if bad in md:
            warnings.append(f"{md.count(bad)} {label}")
    if any(k in md for k in LIGATURES if k != "­"):
        warnings.append("ligature characters left in text")

    doc = pymupdf.open(pdf)
    page_texts = [(p.number + 1, p.get_text()) for p in doc]
    _, running = strip_running_lines(page_texts)  # headers/footers are dropped on purpose
    body = "\n".join(l for _, t in page_texts for l in t.splitlines()
                     if norm_line(l) not in running and not PAGE_NUMBER_LINE.match(l))
    pdf_words = words(body)
    md_words = words(strip_markdown(md))
    total = sum(pdf_words.values())
    coverage = None
    if total < 50:
        warnings.append("PDF text layer is too small to measure coverage (scanned?); spot-check pages")
    else:
        coverage = round(sum(min(c, md_words[w]) for w, c in pdf_words.items()) / total, 3)
        if coverage < min_coverage:
            errors.append(f"text coverage {coverage:.1%} is below {min_coverage:.0%}")
    markers = len(re.findall(r"<!-- page: \d+ -->", md))
    if markers and markers != doc.page_count:
        warnings.append(f"{markers} page markers for {doc.page_count} pages")
    return {"markdown": str(md_path), "coverage": coverage, "errors": errors, "warnings": warnings,
            "ok": not errors}


# --------------------------------------------------------------------------- cli

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("triage")
    t.add_argument("pdf")
    c = sub.add_parser("convert")
    c.add_argument("pdf")
    c.add_argument("--out-dir", help="default: the PDF's folder")
    c.add_argument("--title", help="override the resolved title")
    c.add_argument("--name", help="override the output slug source")
    c.add_argument("--pages", help="1-based ranges, e.g. 1-5,9")
    c.add_argument("--ocr", choices=["auto", "force", "off"], default="auto")
    c.add_argument("--dpi", type=int, default=150, help="image render resolution")
    c.add_argument("--min-image-px", type=int, default=24, help="drop images smaller than this on both sides")
    c.add_argument("--keep-headers", action="store_true", help="keep running headers and footers")
    c.add_argument("--no-page-markers", action="store_true")
    c.add_argument("--no-front-matter", action="store_true")
    c.add_argument("--force", action="store_true", help="overwrite existing output")
    v = sub.add_parser("validate")
    v.add_argument("md")
    v.add_argument("pdf")
    v.add_argument("--min-coverage", type=float, default=0.95)
    args = ap.parse_args()

    if args.cmd == "triage":
        result = triage(Path(args.pdf))
    elif args.cmd == "convert":
        result = convert(args)
    else:
        result = validate(Path(args.md), Path(args.pdf), args.min_coverage)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if args.cmd == "validate" and not result["ok"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
