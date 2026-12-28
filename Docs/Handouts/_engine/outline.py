"""Add bookmarks (the outline panel of a PDF viewer) to a handout PDF.

Usage: python outline.py <pdf> [<pdf> ...]

render.py calls add_outline() on every PDF it writes. Run this file directly
only for a PDF that was printed without bookmarks. Running it twice is safe:
the old outline is replaced.

Headings are found by their type style in the finished PDF, so the page and
position are always the printed ones. The sizes and colors below must match
base.css; if a heading style changes there, change it here too.

    level 1    chapter                        .ch-head
    level 2    section                        h3
    level 2-3  mission, function card, h4     .step, .fn, h4
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

INK = 0x1F2430
ACCENT = 0xB5452F
WHITE = 0xFFFFFF

CHAPTER_NUM = (10.5, WHITE)    # .ch-head .num
CHAPTER_TITLE = (15.5, INK)    # .ch-head .title
SECTION_NUM = (11.0, ACCENT)   # h3 .n
SECTION_TITLE = (11.0, INK)    # h3
MINOR_TITLE = (9.8, INK)       # h4
FUNCTION_NAME = (9.6, WHITE)   # .fn .fh .nm
MISSION_NUM = (8.6, WHITE)     # .step .sn

MARGIN_ABOVE = 10              # points left above the heading after a jump


def _join(spans) -> str:
    """Join the spans of one line into a title.

    The padding around inline code comes out as a span holding only a space.
    It is not in the source text, so it is dropped after a code font span.
    """
    parts = []
    for i, span in enumerate(spans):
        padding = not span["text"].strip() and i > 0 and spans[i - 1]["font"].startswith("Pragmasevka")
        if not padding:
            parts.append(span["text"])
    return re.sub(r"\s+", " ", "".join(parts)).strip()


def _lines(page):
    """Yield (top, style, text) for each text line, in document order."""
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            spans = [s for s in line["spans"] if s["text"].strip()]
            if not spans:
                continue
            first = spans[0]
            style = (round(first["size"], 1), first["color"]) if "Bold" in first["font"] else None
            yield line["bbox"][1], style, _join(line["spans"])


def find_headings(doc) -> list[tuple[int, str, int, float]]:
    """Return [(level, title, page number from 1, top), ...]."""
    found: list[tuple[int, str, int, float]] = []
    in_section = False
    for number, page in enumerate(doc, start=1):
        pending = None      # number box waiting for the title beside it
        previous = None     # style of a heading whose title may wrap to the next line
        for top, style, text in _lines(page):
            if style == CHAPTER_NUM and text.isdigit():
                pending, previous = ("chapter", text, top), None
            elif style == MISSION_NUM and text.isdigit():
                pending, previous = ("mission", text, top), None
            elif pending and pending[0] == "chapter" and style == CHAPTER_TITLE:
                found.append((1, f"{pending[1]}. {text}", number, top))
                in_section, pending, previous = False, None, CHAPTER_TITLE
            elif pending and pending[0] == "mission":
                level = 3 if in_section else 2
                found.append((level, f"미션 {pending[1]} — {text}", number, min(top, pending[2])))
                pending, previous = None, None
            elif style == SECTION_NUM and re.match(r"\d+\.\d+ ", text):
                found.append((2, text, number, top))
                in_section, pending, previous = True, None, SECTION_TITLE
            elif style == MINOR_TITLE and previous != MINOR_TITLE:
                found.append((3 if in_section else 2, text, number, top))
                previous = MINOR_TITLE
            elif style == FUNCTION_NAME:
                found.append((3 if in_section else 2, text, number, top))
                previous = None
            elif previous and style == previous:
                level, title, on_page, at = found[-1]
                found[-1] = (level, f"{title} {text}", on_page, at)
            else:
                previous = None
    return found


def add_outline(pdf_path) -> int:
    """Write the bookmarks into pdf_path and return how many there are.

    The pages are not touched: the outline is appended to the file. Returns -1
    without PyMuPDF.
    """
    try:
        import pymupdf
    except ImportError:
        return -1

    with pymupdf.open(pdf_path) as doc:
        headings = find_headings(doc)
        if not any(level == 1 for level, *_ in headings):
            raise SystemExit(f"{Path(pdf_path).name}: no chapter heading found. "
                             "Check the styles in outline.py against base.css.")
        toc = [[1, "표지", 1, {"kind": pymupdf.LINK_GOTO, "to": pymupdf.Point(0, 0), "zoom": 0}]]
        for level, title, number, top in headings:
            target = pymupdf.Point(0, max(0, top - MARGIN_ABOVE))
            toc.append([level, title, number, {"kind": pymupdf.LINK_GOTO, "to": target, "zoom": 0}])
        doc.set_toc(toc, collapse=1)
        doc.set_pagemode("UseOutlines")
        doc.saveIncr()
        return len(toc)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    for name in sys.argv[1:]:
        print(f"{name}: {add_outline(name)} bookmarks")
