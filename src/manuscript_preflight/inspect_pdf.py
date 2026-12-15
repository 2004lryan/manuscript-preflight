"""Read the facts the checks need from a PDF: fonts, figure text, images, content extent."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Dict, Iterable, Iterator, List, Optional, Tuple

from pdfminer.converter import PDFPageAggregator
from pdfminer.layout import (
    LAParams,
    LTChar,
    LTCurve,
    LTFigure,
    LTImage,
    LTLayoutContainer,
    LTPage,
    LTTextContainer,
    LTTextLine,
)
from pdfminer.pdfinterp import PDFPageInterpreter, PDFResourceManager
from pdfminer.pdfpage import PDFPage
from pypdf import PdfReader
from pypdf.generic import DictionaryObject, IndirectObject


class _Aggregator(PDFPageAggregator):
    """Records each glyph's printed size: font size times the length of the transformed vertical unit.

    pdfminer's own ``LTChar.size`` is the height of the glyph's bounding box, which for rotated text
    (a y-axis label) is the glyph's advance width instead of its size.
    """

    def render_char(self, matrix, font, fontsize, scaling, rise, cid, ncs, graphicstate):
        adv = super().render_char(matrix, font, fontsize, scaling, rise, cid, ncs, graphicstate)
        _, _, c, d, _, _ = matrix
        self.cur_item._objs[-1].printed_size = abs(fontsize) * math.hypot(c, d)
        return adv


def _layout_pages(path: str) -> Iterator[LTPage]:
    manager = PDFResourceManager()
    device = _Aggregator(manager, laparams=LAParams())
    interpreter = PDFPageInterpreter(manager, device)
    with open(path, "rb") as f:
        for page in PDFPage.get_pages(f):
            interpreter.process_page(page)
            yield device.get_result()

BBox = Tuple[float, float, float, float]


@dataclass
class FontInfo:
    name: str
    subtype: str
    embedded: bool
    pages: List[int] = field(default_factory=list)

    @property
    def is_type3(self) -> bool:
        return self.subtype == "Type3"


@dataclass
class FigureText:
    page: int
    bbox: BBox
    min_size: float
    sample: str


@dataclass
class ImageInfo:
    page: int
    bbox: BBox
    pixels: Tuple[int, int]
    printed: Tuple[float, float]  # printed width and height of the image's own axes, in points

    @property
    def inches(self) -> Tuple[float, float]:
        return (self.printed[0] / 72.0, self.printed[1] / 72.0)

    @property
    def dpi(self) -> float:
        w_in, h_in = self.inches
        return min(self.pixels[0] / w_in, self.pixels[1] / h_in)


@dataclass
class PageInfo:
    number: int
    width: float
    height: float
    lowest: Optional[float]  # lowest content point, measured from the top, as a fraction of the height
    lines: List[str]
    # (left, top, right, bottom) of each line as fractions of the page, measured from the top-left corner
    line_boxes: List[Tuple[float, float, float, float]] = field(default_factory=list)


@dataclass
class Metadata:
    fields: Dict[str, str]
    malformed: List[str] = field(default_factory=list)  # fields stored as several glued UTF-16 strings


@dataclass
class Report:
    path: str
    pages: List[PageInfo]
    fonts: List[FontInfo]
    figure_text: List[FigureText]
    images: List[ImageInfo]
    metadata: Metadata


# ------------------------------------------------------------------ fonts


def _resolve(obj):
    return obj.get_object() if isinstance(obj, IndirectObject) else obj


def _font_embedded(font: DictionaryObject) -> bool:
    subtype = str(font.get("/Subtype", ""))
    if subtype == "/Type3":
        return True
    if subtype == "/Type0":
        descendants = _resolve(font.get("/DescendantFonts")) or []
        return bool(descendants) and all(_font_embedded(_resolve(d)) for d in descendants)
    descriptor = _resolve(font.get("/FontDescriptor"))
    if not isinstance(descriptor, DictionaryObject):
        return False
    return any(key in descriptor for key in ("/FontFile", "/FontFile2", "/FontFile3"))


def _iter_fonts(resources, seen_forms: set) -> Iterator[Tuple[object, DictionaryObject]]:
    resources = _resolve(resources)
    if not isinstance(resources, DictionaryObject):
        return
    fonts = _resolve(resources.get("/Font"))
    if isinstance(fonts, DictionaryObject):
        for ref in fonts.values():
            font = _resolve(ref)
            if isinstance(font, DictionaryObject):
                key = (ref.idnum, ref.generation) if isinstance(ref, IndirectObject) else id(font)
                yield key, font
                if str(font.get("/Subtype", "")) == "/Type3" and "/Resources" in font:
                    yield from _iter_fonts(font["/Resources"], seen_forms)
    xobjects = _resolve(resources.get("/XObject"))
    if isinstance(xobjects, DictionaryObject):
        for ref in xobjects.values():
            xobj = _resolve(ref)
            if not isinstance(xobj, DictionaryObject) or str(xobj.get("/Subtype", "")) != "/Form":
                continue
            key = (ref.idnum, ref.generation) if isinstance(ref, IndirectObject) else id(xobj)
            if key in seen_forms:
                continue
            seen_forms.add(key)
            yield from _iter_fonts(xobj.get("/Resources"), seen_forms)


def read_fonts(reader: PdfReader) -> List[FontInfo]:
    found: Dict[object, FontInfo] = {}
    for number, page in enumerate(reader.pages, start=1):
        for key, font in _iter_fonts(page.get("/Resources"), set()):
            info = found.get(key)
            if info is None:
                name = str(font.get("/BaseFont", font.get("/Name", "(unnamed)"))).lstrip("/")
                info = FontInfo(
                    name=re.sub(r"^[A-Z]{6}\+", "", name),  # drop the subset prefix ABCDEF+
                    subtype=str(font.get("/Subtype", "")).lstrip("/"),
                    embedded=_font_embedded(font),
                )
                found[key] = info
            if number not in info.pages:
                info.pages.append(number)
    return list(found.values())


def _repair_glued_utf16(raw: bytes) -> str:
    """Decode a string that is several UTF-16BE strings (each with a BOM) glued with plain bytes.

    hyperref and some class files produce this when an author list mixes Unicode names and ", ".
    Within a UTF-16 run a pair whose first byte is not zero but both bytes are printable ASCII is read
    as two ASCII characters; this is only applied when the string holds more than one BOM.
    """
    out = []
    for segment in raw.split(b"\xfe\xff"):
        i = 0
        while i < len(segment):
            pair = segment[i : i + 2]
            if len(pair) == 2 and pair[0] == 0:
                out.append(chr(pair[1]))
                i += 2
            elif len(pair) == 2 and 32 <= pair[0] < 127 and 32 <= pair[1] < 127:
                out.append(pair.decode("ascii"))
                i += 2
            elif len(pair) == 2 and pair[0] >= 0x01:
                out.append(pair.decode("utf-16-be", "replace"))
                i += 2
            else:
                out.append(chr(pair[0]))
                i += 1
    return "".join(out)


def read_metadata(reader: PdfReader) -> Metadata:
    fields: Dict[str, str] = {}
    malformed: List[str] = []
    info = reader.metadata or {}
    for key in ("/Author", "/Creator", "/Producer", "/Title", "/Subject", "/Keywords"):
        value = info.get(key)
        if value:
            raw = getattr(value, "original_bytes", b"")
            if isinstance(raw, bytes) and raw.count(b"\xfe\xff") > 1:
                fields[key.lstrip("/")] = _repair_glued_utf16(raw).strip()
                malformed.append(key.lstrip("/"))
            else:
                fields[key.lstrip("/")] = str(value).strip()
    try:
        xmp = reader.xmp_metadata
    except Exception:  # malformed XMP is common and never fatal here
        xmp = None
    if xmp is not None:
        creators = [c for c in (xmp.dc_creator or []) if c and c.strip()]
        if creators:
            fields["XMP dc:creator"] = "; ".join(creators)
    return Metadata(fields, malformed)


# ------------------------------------------------------------------ layout


_FOOTER_DIGITS = re.compile(r"\d+")


def _walk(obj, in_figure: bool, page_area: float) -> Iterator[Tuple[object, bool]]:
    """Yield (layout object, inside a figure) for every object, descending into containers."""
    if isinstance(obj, LTFigure):
        x0, y0, x1, y1 = obj.bbox
        # A form that covers most of the page is page content (re-saved or imported pages), not a figure.
        figure = in_figure or (x1 - x0) * (y1 - y0) < 0.6 * page_area
        yield obj, in_figure
        for child in obj:
            yield from _walk(child, figure, page_area)
        return
    yield obj, in_figure
    if isinstance(obj, LTLayoutContainer) and not isinstance(obj, LTTextLine):
        for child in obj:
            yield from _walk(child, in_figure, page_area)


def _lines(page: LTPage) -> List[Tuple[str, BBox]]:
    out = []
    for obj in page:
        if isinstance(obj, LTTextContainer):
            for line in obj:
                if isinstance(line, LTTextLine):
                    text = line.get_text().strip()
                    if text:
                        out.append((text, line.bbox))
    return out


def _loose_lines(chars: List[LTChar]) -> List[Tuple[str, BBox]]:
    """Group glyphs that pdfminer left ungrouped (text inside a whole-page form) into lines by baseline."""
    rows: Dict[int, List[LTChar]] = {}
    for c in chars:
        rows.setdefault(round(c.y0), []).append(c)
    out = []
    for row in rows.values():
        row.sort(key=lambda c: c.x0)
        text = " ".join("".join(c.get_text() for c in row).split())
        if text:
            out.append((text, (min(c.x0 for c in row), min(c.y0 for c in row), max(c.x1 for c in row), max(c.y1 for c in row))))
    return out


def analyse_layout(path: str) -> Tuple[List[PageInfo], List[FigureText], List[ImageInfo]]:
    pages: List[PageInfo] = []
    figure_text: List[FigureText] = []
    images: List[ImageInfo] = []
    footers: List[List[Tuple[str, BBox]]] = []
    extents: List[List[Tuple[BBox, bool]]] = []  # (bbox, is a short text line near the bottom)

    for number, page in enumerate(_layout_pages(path), start=1):
        px0, py0, px1, py1 = page.bbox
        width, height = px1 - px0, py1 - py0
        area = width * height
        lines = _lines(page)
        boxes: List[Tuple[BBox, bool]] = []
        figure_chars: Dict[int, List[LTChar]] = {}
        figure_boxes: Dict[int, BBox] = {}
        loose: List[LTChar] = []
        for obj, in_figure in _walk(page, False, area):
            if isinstance(obj, LTChar) and not in_figure:
                loose.append(obj)
            if isinstance(obj, LTFigure):
                # An image XObject is drawn in its own unit square; the figure's matrix maps that square onto
                # the page, so the lengths of its two axes are the printed size even when rotated.
                a, b, c, d, _, _ = obj.matrix
                printed = (math.hypot(a, b), math.hypot(c, d))
                for child in obj:
                    src = getattr(child, "srcsize", None) if isinstance(child, LTImage) else None
                    if src and src[0] and src[1] and printed[0] > 18 and printed[1] > 18:  # skip masks, decorations
                        images.append(ImageInfo(number, child.bbox, (int(src[0]), int(src[1])), printed))
            if isinstance(obj, LTFigure) and not in_figure:
                x0, y0, x1, y1 = obj.bbox
                if (x1 - x0) * (y1 - y0) < 0.6 * area:
                    figure_boxes[id(obj)] = obj.bbox
                    figure_chars[id(obj)] = [c for c in _chars(obj)]
            if not in_figure and isinstance(obj, (LTTextContainer, LTFigure, LTImage, LTCurve, LTChar)):
                x0, y0, x1, y1 = obj.bbox
                share = (x1 - x0) * (y1 - y0) / area
                if isinstance(obj, LTCurve) and share > 0.9:
                    continue  # full-page backgrounds
                if isinstance(obj, LTFigure) and share >= 0.6:
                    continue  # a form holding the whole page: its contents are measured instead
                boxes.append((obj.bbox, False))
        for key, chars in figure_chars.items():
            visible = [c for c in chars if c.get_text().strip() and _size(c) >= 0.5]
            if visible:
                smallest = min(_size(c) for c in visible)
                sample = "".join(c.get_text() for c in chars if abs(_size(c) - smallest) < 0.05)
                sample = " ".join(sample.split())[:24]
                figure_text.append(FigureText(number, figure_boxes[key], round(smallest, 2), sample))
        lines += _loose_lines(loose)
        lines.sort(key=lambda item: -item[1][3])
        footers.append([(t, b) for t, b in lines if b[3] < py0 + 0.1 * height])
        extents.append(boxes)
        pages.append(
            PageInfo(
                number,
                width,
                height,
                None,
                [t for t, _ in lines],
                [
                    (
                        round((b[0] - px0) / width, 4),
                        round((py1 - b[3]) / height, 4),
                        round((b[2] - px0) / width, 4),
                        round((py1 - b[1]) / height, 4),
                    )
                    for _, b in lines
                ],
            )
        )

    # Running footers: short lines near the bottom that repeat across pages once digits are ignored.
    signatures: Dict[str, int] = {}
    for page_footers in footers:
        for text, _ in page_footers:
            signatures[_FOOTER_DIGITS.sub("#", text)] = signatures.get(_FOOTER_DIGITS.sub("#", text), 0) + 1
    repeated = {s for s, n in signatures.items() if n >= max(2, len(pages) // 2)}
    for page, page_footers, boxes in zip(pages, footers, extents):
        skip = [
            b
            for t, b in page_footers
            if _FOOTER_DIGITS.sub("#", t) in repeated or (len(t) <= 12 and any(ch.isdigit() for ch in t))
        ]
        kept = [b for b, _ in boxes if not any(_inside(b, s) for s in skip)]
        if kept:
            lowest_y = min(b[1] for b in kept)
            page.lowest = round((page.height - lowest_y) / page.height, 3)
    return pages, figure_text, images


def _size(char: LTChar) -> float:
    return getattr(char, "printed_size", char.size)


def _inside(inner: BBox, outer: BBox, tol: float = 1.0) -> bool:
    return (
        inner[0] >= outer[0] - tol
        and inner[1] >= outer[1] - tol
        and inner[2] <= outer[2] + tol
        and inner[3] <= outer[3] + tol
    )


def _chars(obj) -> Iterable[LTChar]:
    for child in obj:
        if isinstance(child, LTChar):
            yield child
        elif isinstance(child, LTLayoutContainer):
            yield from _chars(child)


def inspect(path: str) -> Report:
    reader = PdfReader(path)
    pages, figure_text, images = analyse_layout(path)
    return Report(
        path=path,
        pages=pages,
        fonts=read_fonts(reader),
        figure_text=figure_text,
        images=images,
        metadata=read_metadata(reader),
    )
