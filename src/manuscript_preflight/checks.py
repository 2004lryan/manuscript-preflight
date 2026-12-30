"""Turn the facts read from a PDF into pass / warn / fail findings."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional, Tuple

from .inspect_pdf import Report

OK, INFO, WARN, FAIL = "ok", "info", "warn", "fail"
_RANK = {OK: 0, INFO: 1, WARN: 2, FAIL: 3}

PAPER_SIZES = {
    "Letter": (612.0, 792.0),
    "A4": (595.28, 841.89),
    "Legal": (612.0, 1008.0),
    "A5": (419.53, 595.28),
}

_WORD = re.compile(r"[^\W\d_]+|\d+")
# Words that mark an author field as withheld.
_WITHHELD = {
    "anonymous", "anon", "anonymized", "anonymised", "blind", "blinded",
    "redacted", "withheld", "removed", "hidden", "submission", "review",
}
_FILLER = {
    "unknown", "none", "n", "a", "author", "authors", "s", "name", "names", "paper", "id", "for", "作者",
    # Defaults that office software writes when no name is set.
    "user", "admin", "administrator", "owner", "microsoft", "office", "windows",
}
# Capitalised words that venues and templates put next to a withheld word.
_TEMPLATE = {
    "address", "affiliation", "affiliations", "and", "april", "as", "at", "august", "benchmarks", "by", "city",
    "conference", "copy", "country", "datasets", "december", "department", "details", "double", "draft", "due",
    "email", "february", "for", "full", "in", "information", "institution", "international", "january", "journal",
    "july", "june", "long", "main", "manuscript", "march", "material", "may", "no", "november", "number", "october",
    "of", "omitted", "on", "peer", "proceedings", "process", "region", "research", "short", "single", "state",
    "submitted", "supplementary", "september", "the", "to", "track", "triple", "under", "university", "version",
    "workshop",
    # Venues written like an ordinary name.
    "eurographics", "eurosys", "interspeech", "mobicom", "recsys", "ubicomp",
}
# Organisations written before another acronym ("IEEE TPAMI"); other pairs of capitals read as a name ("JANE DOE").
_ORGANISATIONS = {"aaai", "acl", "acm", "iapr", "ieee", "ifac", "ifip", "siam", "usenix"}
# "submission to Pattern Recognition": a venue follows, up to "by", a dash or other punctuation.
_VENUE = re.compile(
    r"\b(submission|submitted|review)\s+(?:to|at)\s+(?:(?!by\b)[^\W_]+(?:\s+|(?=[^\w\s])|$))+", re.IGNORECASE
)
_CAPITALS = re.compile(r"\b[A-Z]+(?:[ .]+[A-Z]+)+\b")
_CHINESE_TEMPLATE = re.compile(
    "匿名|作者|姓名|单位|信息|投稿|稿件|论文|编号|评审|审稿|送审|盲审|双盲|隐去|隐藏|删除|已|稿|版|供|用|的"
)


def _names_someone(value: str) -> bool:
    """Whether a withheld-looking author field still has words that read as a name."""
    value = _VENUE.sub(r"\1 ", value)
    known = _WITHHELD | _FILLER | _TEMPLATE
    for run in _CAPITALS.findall(value):
        if len([w for w in _WORD.findall(run.lower()) if w not in known | _ORGANISATIONS]) > 1:
            return True
    for word in _WORD.findall(value):
        if word.isdigit() or word.lower() in known:
            continue
        if not word.isascii():
            if _CHINESE_TEMPLATE.sub("", word):
                return True
        # Three or more capitals make an acronym such as CVPR or NeurIPS.
        elif word[0].isupper() and not word.isupper() and sum(c.isupper() for c in word) < 3:
            return True
    return False


def is_placeholder(value: str) -> bool:
    """True for empty or withheld author fields ("Anonymous CVPR submission", "Redacted", "Paper ID 12").

    A name next to a withheld word ("Jane Doe, submission 123") is still a name.
    """
    value = unicodedata.normalize("NFC", value)
    words = [w.lower() for w in _WORD.findall(value)]
    if any(w in _WITHHELD or not _CHINESE_TEMPLATE.sub("", w) or "匿名" in w for w in words):
        return not _names_someone(value)
    return all(w in _FILLER or w.isdigit() for w in words)


_REFERENCES = re.compile(r"^(?:[0-9IVX]+\.?\s+)?(references|bibliography|works cited|参考文献)$", re.IGNORECASE)


@dataclass
class Settings:
    min_dpi: float = 300.0
    min_figure_font: float = 5.0
    min_fill: float = 0.8
    max_pages: Optional[int] = None
    max_main_pages: Optional[int] = None
    double_blind: bool = False
    allow_type3: bool = True


@dataclass
class Check:
    id: str
    status: str
    summary: str
    items: List[str] = field(default_factory=list)


def _pages(numbers: List[int]) -> str:
    shown = ", ".join(str(n) for n in numbers[:8])
    return f"p. {shown}" + (f" and {len(numbers) - 8} more" if len(numbers) > 8 else "")


def paper_size(width: float, height: float) -> str:
    for name, (w, h) in PAPER_SIZES.items():
        if abs(width - w) < 2 and abs(height - h) < 2:
            return name
        if abs(width - h) < 2 and abs(height - w) < 2:
            return f"{name} landscape"
    return f"{width / 72:.2f} x {height / 72:.2f} in"


_MARGIN_NUMBER = re.compile(r"^[\d\W]{0,6}$")  # line numbers and page numbers


def references_page(report: Report) -> Optional[Tuple[int, bool]]:
    """(page where the References heading is, whether it opens that page) or None.

    The heading opens its page when no main text comes before it in reading order: nothing above it in its
    own column and, when it heads a right-hand column, nothing in the column to its left. Running headers
    and footers (the top and bottom 8 %), line numbers and page numbers are not main text.
    """
    for page in report.pages:
        for i, line in enumerate(page.lines):
            if not _REFERENCES.match(line.strip()):
                continue
            if not page.line_boxes:
                return page.number, False
            left, top, right, _ = page.line_boxes[i]
            right_column = left > 0.48  # a centred heading straddles the middle of the page
            before = False
            for j, (l, t, r, _) in enumerate(page.line_boxes):
                if j == i or not 0.08 < t < 0.92 or _MARGIN_NUMBER.match(page.lines[j].strip()):
                    continue
                if (t < top - 0.005 and l < right) or (right_column and r <= left):
                    before = True
                    break
            return page.number, not before
    return None


def check_fonts(report: Report, settings: Settings) -> List[Check]:
    missing = [f for f in report.fonts if not f.embedded]
    type3 = [f for f in report.fonts if f.is_type3]
    out = []
    if missing:
        out.append(
            Check(
                "fonts",
                FAIL,
                f"{len(missing)} font(s) not embedded",
                [f"{f.name} ({f.subtype}) on {_pages(f.pages)}" for f in missing],
            )
        )
    else:
        out.append(Check("fonts", OK, f"all {len(report.fonts)} fonts embedded"))
    if type3:
        out.append(
            Check(
                "type3",
                WARN if settings.allow_type3 else FAIL,
                f"{len(type3)} Type 3 font(s); many submission systems reject them",
                [f"{f.name or '(unnamed)'} on {_pages(f.pages)}" for f in type3]
                + ["usual cause: a figure saved with bitmap fonts (e.g. matplotlib with pdf.fonttype 3)"],
            )
        )
    return out


def check_figure_text(report: Report, settings: Settings) -> Check:
    small = [t for t in report.figure_text if t.min_size < settings.min_figure_font]
    if not report.figure_text:
        return Check("figure-text", INFO, "no vector figures with text found")
    if not small:
        smallest = min(t.min_size for t in report.figure_text)
        return Check(
            "figure-text",
            OK,
            f"smallest text in {len(report.figure_text)} vector figure(s) is {smallest:.1f} pt",
        )
    return Check(
        "figure-text",
        WARN,
        f"{len(small)} figure(s) with text below {settings.min_figure_font:g} pt as printed",
        [
            f"p. {t.page}: {t.min_size:.1f} pt, e.g. \"{t.sample}\" (figure at x={t.bbox[0]:.0f}, y={t.bbox[1]:.0f})"
            for t in sorted(small, key=lambda t: t.min_size)
        ],
    )


def check_images(report: Report, settings: Settings) -> Check:
    if not report.images:
        return Check("images", INFO, "no raster images")
    low = [i for i in report.images if i.dpi < settings.min_dpi]
    if not low:
        return Check(
            "images",
            OK,
            f"{len(report.images)} raster image(s), lowest {min(i.dpi for i in report.images):.0f} dpi as printed",
        )
    return Check(
        "images",
        WARN,
        f"{len(low)} raster image(s) below {settings.min_dpi:g} dpi as printed",
        [
            f"p. {i.page}: {i.pixels[0]}x{i.pixels[1]} px shown at {i.inches[0]:.2f}x{i.inches[1]:.2f} in "
            f"= {i.dpi:.0f} dpi"
            for i in sorted(low, key=lambda i: i.dpi)
        ],
    )


def check_fill(report: Report, settings: Settings) -> Check:
    measured = [p for p in report.pages[:-1] if p.lowest is not None]
    low = [p for p in measured if p.lowest < settings.min_fill]
    if not low:
        return Check("fill", OK, f"every page but the last is at least {settings.min_fill:.0%} full")
    return Check(
        "fill",
        WARN,
        f"{len(low)} page(s) end above {settings.min_fill:.0%} of the page (floats pushed to the next page?)",
        [f"p. {p.number}: content ends at {p.lowest:.0%} of the page height" for p in low],
    )


def check_metadata(report: Report, settings: Settings) -> Check:
    meta = report.metadata
    personal = {
        k: v
        for k, v in meta.fields.items()
        if k in ("Author", "XMP dc:creator") and not is_placeholder(v)
    }
    items = [f"{k}: {v}" for k, v in personal.items()]
    items += [
        f"{k} is stored as several glued UTF-16 strings; viewers and indexers may show it garbled" for k in meta.malformed
    ]
    if personal and settings.double_blind:
        return Check("metadata", FAIL, "author names in the document properties of a double-blind submission", items)
    if meta.malformed:
        return Check("metadata", WARN, "document properties are malformed", items)
    if personal:
        return Check("metadata", INFO, "document properties name the author", items)
    return Check("metadata", OK, "no author names in the document properties")


def check_pages(report: Report, settings: Settings) -> List[Check]:
    out = []
    sizes: Dict[str, List[int]] = {}
    landscape: List[int] = []
    for p in report.pages:
        # A landscape page of the same paper (a rotated table, say) is not a different size.
        portrait = paper_size(min(p.width, p.height), max(p.width, p.height))
        sizes.setdefault(portrait, []).append(p.number)
        if p.width > p.height:
            landscape.append(p.number)
    if len(sizes) == 1:
        paper = next(iter(sizes))
        if len(landscape) == len(report.pages):
            summary = f"all pages {paper} landscape"
        else:
            summary = f"all pages {paper}" + (f" ({_pages(landscape)} landscape)" if landscape else "")
        out.append(Check("page-size", OK, summary))
    else:
        out.append(Check("page-size", WARN, "pages have different sizes", [f"{s}: {_pages(n)}" for s, n in sizes.items()]))

    total = len(report.pages)
    found = references_page(report)
    refs = found[0] if found else None
    main = (refs - 1 if found[1] else refs) if found else None
    summary = f"{total} page(s)" + (f", references start on p. {refs}, main text {main} page(s)" if found else "")
    status = OK
    items = []
    if settings.max_pages is not None and total > settings.max_pages:
        status = FAIL
        items.append(f"{total} pages; the limit is {settings.max_pages}")
    if settings.max_main_pages is not None:
        if main is None:
            status = max(status, WARN, key=_RANK.get)
            items.append("could not find a References heading to count the main text")
        else:
            # The page where references start counts as main text unless the heading opens it.
            if main > settings.max_main_pages:
                status = FAIL
                items.append(f"main text runs to p. {main}; the limit is {settings.max_main_pages}")
    out.append(Check("pages", status, summary, items))
    return out


def run_checks(report: Report, settings: Optional[Settings] = None) -> List[Check]:
    settings = settings or Settings()
    checks: List[Check] = []
    checks += check_fonts(report, settings)
    checks.append(check_figure_text(report, settings))
    checks.append(check_images(report, settings))
    checks.append(check_fill(report, settings))
    checks.append(check_metadata(report, settings))
    checks += check_pages(report, settings)
    return checks


def worst(checks: List[Check]) -> str:
    return max((c.status for c in checks), key=_RANK.get, default=OK)


def as_dict(report: Report, checks: List[Check]) -> dict:
    return {
        "file": report.path,
        "pages": len(report.pages),
        "status": worst(checks),
        "checks": [asdict(c) for c in checks],
        "fonts": [asdict(f) for f in report.fonts],
        "page_fill": {p.number: p.lowest for p in report.pages},
    }
