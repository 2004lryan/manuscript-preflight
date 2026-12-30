import json
import os

import pytest
import reportlab
from pypdf import PdfReader, PdfWriter
from pypdf.generic import (
    ArrayObject,
    ByteStringObject,
    DictionaryObject,
    FloatObject,
    NameObject,
    NumberObject,
)
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from manuscript_preflight import Settings, inspect, run_checks
from manuscript_preflight.checks import FAIL, INFO, OK, WARN, paper_size
from manuscript_preflight.cli import main

VERA = os.path.join(os.path.dirname(reportlab.__file__), "fonts", "Vera.ttf")
pdfmetrics.registerFont(TTFont("Vera", VERA))


def make_canvas(path, size):
    return canvas.Canvas(str(path), pagesize=size, initialFontName="Vera")


def body(c, width, height, top=0.9, bottom=0.12, font="Vera"):
    """Fill the page with text lines from ``top`` down to ``bottom`` (fractions of the height from the bottom)."""
    c.setFont(font, 10)
    y = height * top
    while y > height * bottom:
        c.drawString(72, y, "Measured spectra were corrected for drift before calibration transfer.")
        y -= 14


def footer(c, width, number):
    c.setFont("Vera", 9)
    c.drawCentredString(width / 2, 30, str(number))


def png(path, size):
    from PIL import Image  # reportlab depends on Pillow

    Image.new("RGB", (size, size), (200, 40, 40)).save(path)
    return path


def statuses(path, **settings):
    return {c.id: c for c in run_checks(inspect(str(path)), Settings(**settings))}


@pytest.fixture
def clean_pdf(tmp_path):
    path = tmp_path / "clean.pdf"
    c = make_canvas(path, letter)
    w, h = letter
    for n in (1, 2):
        body(c, w, h)
        footer(c, w, n)
        c.showPage()
    c.setFont("Vera", 12)
    c.drawString(72, h * 0.85, "References")
    c.save()
    return path


def test_clean_pdf_passes(clean_pdf):
    checks = statuses(clean_pdf)
    assert checks["fonts"].status == OK
    assert "type3" not in checks
    assert checks["fill"].status == OK
    assert checks["metadata"].status == OK
    assert checks["page-size"].summary == "all pages Letter"
    assert checks["pages"].summary == "3 page(s), references start on p. 3, main text 2 page(s)"
    assert checks["images"].status == INFO
    assert main([str(clean_pdf), "--strict"]) == 0


def test_unembedded_standard_font_fails(tmp_path):
    path = tmp_path / "helvetica.pdf"
    c = canvas.Canvas(str(path), pagesize=letter)
    body(c, *letter, font="Helvetica")
    c.save()
    check = statuses(path)["fonts"]
    assert check.status == FAIL
    assert any(item.startswith("Helvetica") for item in check.items)
    assert main([str(path)]) == 1


def test_small_and_rotated_figure_text(tmp_path):
    path = tmp_path / "figure.pdf"
    c = make_canvas(path, letter)
    w, h = letter
    body(c, w, h, top=0.9, bottom=0.5)
    # A figure drawn at full size, then shown at 40 %: its 10 pt tick labels print at 4 pt.
    c.beginForm("plot", lowerx=0, lowery=0, upperx=300, uppery=200)
    c.setFont("Vera", 10)
    c.drawString(20, 20, "0.5 1.0 1.5")
    c.rect(10, 10, 280, 180)
    c.endForm()
    c.saveState()
    c.translate(72, 120)
    c.scale(0.4, 0.4)
    c.doForm("plot")
    c.restoreState()
    # A second figure with a rotated 8 pt axis label must not be mistaken for tiny text.
    c.beginForm("axis", lowerx=0, lowery=0, upperx=100, uppery=150)
    c.setFont("Vera", 8)
    c.saveState()
    c.translate(20, 20)
    c.rotate(90)
    c.drawString(0, 0, "illi titl")
    c.restoreState()
    c.rect(5, 5, 90, 140)
    c.endForm()
    c.saveState()
    c.translate(350, 120)
    c.doForm("axis")
    c.restoreState()
    c.save()

    report = inspect(str(path))
    sizes = sorted(round(t.min_size, 1) for t in report.figure_text)
    assert sizes == [4.0, 8.0]
    check = statuses(path)["figure-text"]
    assert check.status == WARN and len(check.items) == 1 and "4.0 pt" in check.items[0]
    assert statuses(path, min_figure_font=3)["figure-text"].status == OK


def test_image_resolution(tmp_path):
    path = tmp_path / "images.pdf"
    low, high = png(tmp_path / "low.png", 100), png(tmp_path / "high.png", 900)
    c = make_canvas(path, letter)
    body(c, *letter, top=0.9, bottom=0.6)
    c.drawImage(ImageReader(str(low)), 72, 100, width=144, height=144)  # 100 px over 2 in = 50 dpi
    c.drawImage(ImageReader(str(high)), 300, 100, width=144, height=144)  # 450 dpi
    c.save()
    report = inspect(str(path))
    assert sorted(round(i.dpi) for i in report.images) == [50, 450]
    check = statuses(path)["images"]
    assert check.status == WARN and len(check.items) == 1 and "= 50 dpi" in check.items[0]


def test_rotated_image_resolution(tmp_path):
    path = tmp_path / "rotated.pdf"
    from PIL import Image

    Image.new("RGB", (3000, 2000), (20, 90, 160)).save(tmp_path / "wide.png")
    c = make_canvas(path, letter)
    c.saveState()
    c.translate(500, 30)
    c.rotate(90)
    c.drawImage(ImageReader(str(tmp_path / "wide.png")), 0, 0, width=720, height=480)  # 10 x 6.67 in = 300 dpi
    c.restoreState()
    c.save()
    (image,) = inspect(str(path)).images
    assert round(image.inches[0], 2) == 10.0 and round(image.dpi) == 300
    assert statuses(path)["images"].status == OK


def test_page_wrapped_in_a_form(tmp_path):
    path = tmp_path / "wrapped.pdf"
    c = make_canvas(path, letter)
    w, h = letter
    c.beginForm("page", lowerx=0, lowery=0, upperx=w, uppery=h)
    body(c, w, h, top=0.9, bottom=0.56)
    footer(c, w, 1)
    c.endForm()
    c.doForm("page")
    c.showPage()
    body(c, w, h)
    c.save()
    report = inspect(str(path))
    assert report.pages[0].lowest < 0.5
    assert statuses(path)["fill"].status == WARN


@pytest.mark.parametrize(
    "value,placeholder",
    [
        ("Anonymous Author(s)", True),
        ("Anonymous CVPR submission", True),
        ("Anonymous ACL submission", True),
        ("ICLR 2026 Conference Submission", True),
        ("CVPR 2026 Submission #123", True),
        ("Redacted", True),
        ("Removed for review", True),
        ("Author details removed for peer review", True),
        ("Withheld for review", True),
        ("匿名", True),
        ("匿名作者", True),
        ("Microsoft Office User", True),
        ("Windows User", True),
        ("Admin", True),
        ("Author Name", True),
        ("Paper ID 1234", True),
        ("N/A", True),
        ("", True),
        ("Jane A. Doe", False),
        ("Panlin Li, et al.", False),
        ("张三, 李四", False),
        ("1" * 40 + "x", False),
    ],
)
def test_placeholder_authors(value, placeholder):
    from manuscript_preflight.checks import is_placeholder

    assert is_placeholder(value) is placeholder


@pytest.mark.parametrize(
    "value",
    [
        "Jane Doe, submission 123",
        "Jane Doe (for review)",
        "Jane Doe - ICML submission",
        "Submission 123 by Jane Doe",
        "Submission to Pattern Recognition by Jane Doe",
        "J. Doe, anonymized",
        "JANE DOE, submission 123",
        "J. DOE (under review)",
        "JANE DOE IEEE submission",
        "José Núñez, submission 123",
        "Anna Blind",
        "Jane Doe, John Roe and Anna Blind",
        "张三（匿名投稿）",
        "张三匿名投稿",
    ],
)
def test_name_next_to_a_withheld_word_is_a_name(value):
    from manuscript_preflight.checks import is_placeholder

    assert is_placeholder(value) is False


@pytest.mark.parametrize(
    "value",
    [
        "Anonymous NeurIPS submission",
        "ACL ARR 2026 February Submission",
        "IEEE TPAMI Submission",
        "Interspeech 2027 Submission",
        "Anonymous Submission to Pattern Recognition",
        "Under Review at Nature Medicine",
        "Paper under double-blind review",
        "Under review as a conference paper at ICLR 2027",
        "Anonymous Author(s), Affiliation, Address, Email",
        "Anonymous Institution, Anonymous City, Anonymous Country",
        "Author Details Omitted for Double-Blind Peer Review",
        "ANONYMOUS AUTHORS",
        "匿名投稿",
        "作者信息已隐去（双盲评审）",
    ],
)
def test_withheld_author_with_venue_or_template_words(value):
    from manuscript_preflight.checks import is_placeholder

    assert is_placeholder(value) is True


def test_double_blind_fails_when_a_name_sits_next_to_submission(clean_pdf, tmp_path):
    writer = PdfWriter()
    writer.append(PdfReader(str(clean_pdf)))
    writer.add_metadata({"/Author": "Jane Doe, submission 123"})
    out = tmp_path / "named.pdf"
    with open(out, "wb") as f:
        writer.write(f)
    check = statuses(out, double_blind=True)["metadata"]
    assert check.status == FAIL
    assert any("Jane Doe" in item for item in check.items)


def test_half_empty_page_and_footer(tmp_path):
    path = tmp_path / "fill.pdf"
    c = make_canvas(path, A4)
    w, h = A4
    body(c, w, h, top=0.9, bottom=0.55)  # stops at ~45 % of the page height
    footer(c, w, 1)
    c.showPage()
    body(c, w, h)
    footer(c, w, 2)
    c.showPage()
    body(c, w, h, top=0.9, bottom=0.7)  # last page may be short
    footer(c, w, 3)
    c.save()
    report = inspect(str(path))
    assert report.pages[0].lowest < 0.5 < report.pages[1].lowest
    check = statuses(path)["fill"]
    assert check.status == WARN
    assert [item.split(":")[0] for item in check.items] == ["p. 1"]


def test_type3_font_warns_or_fails(clean_pdf, tmp_path):
    reader = PdfReader(str(clean_pdf))
    writer = PdfWriter()
    writer.append(reader)
    type3 = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type3"),
            NameObject("/FontBBox"): ArrayObject([NumberObject(0)] * 4),
            NameObject("/FontMatrix"): ArrayObject([FloatObject(0.001), NumberObject(0), NumberObject(0),
                                                    FloatObject(0.001), NumberObject(0), NumberObject(0)]),
            NameObject("/CharProcs"): DictionaryObject(),
            NameObject("/Encoding"): DictionaryObject({NameObject("/Differences"): ArrayObject()}),
            NameObject("/FirstChar"): NumberObject(0),
            NameObject("/LastChar"): NumberObject(0),
            NameObject("/Widths"): ArrayObject([NumberObject(0)]),
        }
    )
    page = writer.pages[0]
    page["/Resources"]["/Font"][NameObject("/T3")] = writer._add_object(type3)
    out = tmp_path / "type3.pdf"
    with open(out, "wb") as f:
        writer.write(f)
    assert statuses(out)["type3"].status == WARN
    assert statuses(out, allow_type3=False)["type3"].status == FAIL


def test_author_metadata_and_double_blind(tmp_path):
    path = tmp_path / "author.pdf"
    c = make_canvas(path, letter)
    c.setAuthor("Jane Doe")
    body(c, *letter)
    c.save()
    assert statuses(path)["metadata"].status == INFO
    check = statuses(path, double_blind=True)["metadata"]
    assert check.status == FAIL and check.items == ["Author: Jane Doe"]
    assert main([str(path), "--double-blind"]) == 1

    placeholder = tmp_path / "anonymous.pdf"
    c = make_canvas(placeholder, letter)
    c.setAuthor("Anonymous Authors")
    body(c, *letter)
    c.save()
    assert statuses(placeholder, double_blind=True)["metadata"].status == OK


def test_glued_utf16_author_is_repaired_and_flagged(clean_pdf, tmp_path):
    writer = PdfWriter()
    writer.append(PdfReader(str(clean_pdf)))
    glued = b"\xfe\xff\x00A\x00d\x00a, \xfe\xff\x00B\x00o, et al."
    writer.add_metadata({"/Author": ByteStringObject(glued)})
    out = tmp_path / "glued.pdf"
    with open(out, "wb") as f:
        writer.write(f)
    check = statuses(out)["metadata"]
    assert check.status == WARN
    assert check.items[0] == "Author: Ada, Bo, et al."


def test_page_limits_and_mixed_sizes(clean_pdf, tmp_path):
    checks = statuses(clean_pdf, max_pages=2)
    assert checks["pages"].status == FAIL
    # References open page 3, so the main text is exactly two pages.
    assert statuses(clean_pdf, max_main_pages=2)["pages"].status == OK
    assert statuses(clean_pdf, max_main_pages=1)["pages"].status == FAIL

    # When the heading follows text on its page, that page is main text too.
    inline = tmp_path / "inline.pdf"
    c = make_canvas(inline, letter)
    w, h = letter
    body(c, w, h)
    c.showPage()
    body(c, w, h, top=0.9, bottom=0.5)
    c.setFont("Vera", 12)
    c.drawString(72, h * 0.45, "References")
    c.save()
    check = statuses(inline, max_main_pages=1)["pages"]
    assert check.status == FAIL and check.items == ["main text runs to p. 2; the limit is 1"]
    assert statuses(inline, max_main_pages=2)["pages"].status == OK

    path = tmp_path / "mixed.pdf"
    c = make_canvas(path, letter)
    body(c, *letter)
    c.showPage()
    c.setPageSize(A4)
    body(c, *A4)
    c.save()
    assert statuses(path)["page-size"].status == WARN


def column(c, x, height, top=0.9, bottom=0.12, text="Spectra were corrected for drift."):
    c.setFont("Vera", 9)
    y = height * top
    while y > height * bottom:
        c.drawString(x, y, text)
        y -= 12


@pytest.mark.parametrize(
    "layout,main",
    [
        ("right-column", 2),  # left column of page 2 is main text, References head the right column
        ("left-column", 1),  # References head the left column of page 2
        ("centred", 1),  # a centred heading opens page 2, short reference lines below it
        ("line-numbers", 1),  # review-mode line numbers in the margin are not main text
    ],
)
def test_references_heading_position(tmp_path, layout, main):
    path = tmp_path / f"{layout}.pdf"
    c = make_canvas(path, letter)
    w, h = letter
    body(c, w, h)
    footer(c, w, 1)
    c.showPage()
    c.setFont("Vera", 12)
    if layout == "right-column":
        column(c, 72, h, top=0.84)
        c.drawString(320, h * 0.85, "References")
        column(c, 320, h, top=0.8, text="[1] A. Author, Journal 1 (2020).")
    elif layout == "left-column":
        c.drawString(72, h * 0.85, "References")
        column(c, 72, h, top=0.8, text="[1] A. Author, Journal 1 (2020).")
        column(c, 320, h, text="[9] B. Author, Journal 2 (2021).")
    elif layout == "centred":
        c.drawCentredString(w / 2, h * 0.85, "References")
        c.setFont("Vera", 10)
        for k in range(20):
            c.drawString(72, h * (0.8 - 0.03 * k), "pp. 1-10." if k % 2 else "[1] A. Author, Title, Journal 1 (2020)")
    else:
        c.drawString(72, h * 0.85, "References")
        c.setFont("Vera", 7)
        for k in range(40):
            c.drawRightString(50, h * (0.9 - 0.02 * k), str(k + 40))
        column(c, 72, h, top=0.8, text="[1] A. Author, Journal 1 (2020).")
    footer(c, w, 2)
    c.save()
    found = statuses(path, max_main_pages=1)["pages"]
    assert f"main text {main} page(s)" in found.summary
    assert found.status == (OK if main == 1 else FAIL)


def test_paper_size_names():
    assert paper_size(*letter) == "Letter"
    assert paper_size(*A4) == "A4"
    assert paper_size(A4[1], A4[0]) == "A4 landscape"
    assert paper_size(500, 700) == "6.94 x 9.72 in"


def test_json_output_and_unreadable_file(clean_pdf, tmp_path, capsys):
    assert main([str(clean_pdf), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["status"] in (OK, INFO) and data["pages"] == 3
    assert {c["id"] for c in data["checks"]} >= {"fonts", "figure-text", "images", "fill", "metadata", "pages"}
    broken = tmp_path / "broken.pdf"
    broken.write_bytes(b"not a pdf")
    assert main([str(broken)]) == 2
    capsys.readouterr()
    assert main([str(clean_pdf), str(broken), "--json"]) == 2
    both = json.loads(capsys.readouterr().out)
    assert isinstance(both, list) and len(both) == 1


def test_action_and_hook_files_parse():
    import pathlib

    import yaml

    root = pathlib.Path(__file__).resolve().parent.parent
    action = yaml.safe_load((root / "action.yml").read_text(encoding="utf-8"))
    assert action["runs"]["using"] == "composite"
    assert set(action["inputs"]) == {"files", "args", "version"}
    assert all(isinstance(v["description"], str) for v in action["inputs"].values())
    hooks = yaml.safe_load((root / ".pre-commit-hooks.yaml").read_text(encoding="utf-8"))
    assert hooks[0]["entry"] == "manuscript-preflight"


def test_json_output_is_utf8_whatever_the_console_encoding(clean_pdf, tmp_path, monkeypatch):
    import io
    import json
    import shutil

    from manuscript_preflight.cli import main

    named = tmp_path / "稿件.pdf"
    shutil.copy(clean_pdf, named)
    raw = io.BytesIO()
    monkeypatch.setattr("sys.stdout", io.TextIOWrapper(raw, encoding="cp1252"))
    assert main([str(named), "--json"]) == 0
    import sys

    sys.stdout.flush()
    assert json.loads(raw.getvalue().decode("utf-8"))["file"].endswith("稿件.pdf")


def test_rotated_landscape_page_is_the_same_paper(tmp_path):
    from pypdf import PdfReader, PdfWriter

    plain = tmp_path / "plain.pdf"
    c = make_canvas(plain, letter)
    for _ in range(3):
        body(c, *letter)
        c.showPage()
    c.save()
    writer = PdfWriter()
    for n, page in enumerate(PdfReader(plain).pages, start=1):
        writer.add_page(page.rotate(90) if n == 2 else page)  # /Rotate 90 on a Letter page, as pdflscape writes it
    path = tmp_path / "landscape.pdf"
    with open(path, "wb") as f:
        writer.write(f)
    check = statuses(path)["page-size"]
    assert check.status == OK and check.summary == "all pages Letter (p. 2 landscape)"
