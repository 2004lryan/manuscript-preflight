# manuscript-preflight

Check a paper's PDF before you submit it. One command finds what submission systems, publishers
and printers reject, on your own machine and in CI:

- fonts that are not embedded, and Type 3 (bitmap) fonts
- text in vector figures that prints smaller than a minimum size (5 pt by default)
- raster images whose resolution at their printed size is below 300 dpi
- pages left half empty because a figure or table was pushed to the next page
- author names in the document properties of a double-blind submission, and malformed properties
- mixed page sizes, total page count, and pages of main text before the References heading

```
$ manuscript-preflight paper.pdf --double-blind --max-main-pages 1
paper.pdf  (3 pages)
  FAIL  fonts        1 font(s) not embedded
              - Helvetica (Type1) on p. 1, 2, 3
  WARN  figure-text  1 figure(s) with text below 5 pt as printed
              - p. 1: 4.0 pt, e.g. "0.5 1.0 1.5" (figure at x=72, y=120)
  WARN  images       1 raster image(s) below 300 dpi as printed
              - p. 2: 640x640 px shown at 5.00x3.75 in = 128 dpi
    ok  fill         every page but the last is at least 80% full
  FAIL  metadata     author names in the document properties of a double-blind submission
              - Author: Jane Doe
    ok  page-size    all pages Letter
  FAIL  pages        3 page(s), references start on p. 3, main text 2 page(s)
              - main text runs to p. 2; the limit is 1
```

## Install

```sh
pipx install manuscript-preflight     # or: pip install manuscript-preflight
```

Python 3.10 or newer. It depends on pdfminer.six and pypdf, reads the PDF locally and never
uploads it anywhere.

## Use

```sh
manuscript-preflight paper.pdf                 # report; exit 1 if anything FAILs, 2 if a PDF cannot be read
manuscript-preflight paper.pdf --strict        # exit 1 on warnings too
manuscript-preflight paper.pdf --json          # machine-readable result
mspf *.pdf                                     # short alias, several files at once
```

| Option | Default | Meaning |
|---|---|---|
| `--min-figure-font PT` | 5 | Smallest acceptable text in vector figures, measured as printed (after the figure is scaled into the page). |
| `--min-dpi DPI` | 300 | Lowest acceptable resolution of raster images at their printed size. |
| `--min-fill FRACTION` | 0.8 | Every page except the last should have content down to this fraction of the page height. |
| `--max-pages N` | | Fail when the PDF is longer. |
| `--max-main-pages N` | | Fail when the main text (everything before the References heading) is longer than N pages. A page that the heading opens does not count. |
| `--double-blind` | | Fail when the document properties name an author. |
| `--no-type3` | | Fail, not just warn, on Type 3 fonts. |
| `--strict` | | Exit non-zero on warnings. |

### GitHub Actions

```yaml
- uses: 2004lryan/manuscript-preflight@v0
  with:
    files: build/paper.pdf
    args: --double-blind --max-main-pages 8 --strict
```

### pre-commit

```yaml
- repo: https://github.com/2004lryan/manuscript-preflight
  rev: v0.1.0
  hooks:
    - id: manuscript-preflight
```

### Python

```python
from manuscript_preflight import Settings, inspect, run_checks

report = inspect("paper.pdf")
for check in run_checks(report, Settings(min_figure_font=6)):
    print(check.status, check.id, check.summary, check.items)
```

## How the checks work

- **Fonts** are read from every page's resources, including fonts used inside figures (form
  XObjects). A font counts as embedded when its descriptor carries a font file; the standard 14
  fonts (Helvetica, Times, Symbol, …) usually are not.
- **Figure text** is every glyph inside a form XObject (how LaTeX and Word place PDF and EPS
  figures) that covers less than 60 % of the page; a form that fills most of the page is treated
  as the page itself. Its printed size is the font size times the scale of the figure's transformation, so a
  10 pt label in a figure shrunk to 40 % reports 4 pt, and rotated axis labels are measured
  correctly. Text baked into raster images cannot be measured.
- **Image resolution** is pixels divided by the printed size in inches along the image's own
  axes (so rotated images are measured correctly), taking the smaller of the two directions.
  Masks and decorations smaller than a quarter inch are ignored.
- **Page fill** is the lowest content on the page measured from the top, as a fraction of the page
  height, after leaving out running footers and page numbers (also when a whole page is wrapped in
  a form). The last page is never flagged.
- **Page size** groups pages by paper size; a landscape page of the same paper (for example a
  rotated table) is listed but does not count as a different size.
- **References** are found by a line that reads "References", "Bibliography", "Works Cited" or
  "参考文献", optionally numbered. With `--json`, one input prints one object and several print a
  list.

## Limits

- Checks are heuristics on the finished PDF. A half-empty page before a new chapter is fine; a
  journal may set different size or resolution rules. Adjust the thresholds per venue.
- Line art usually needs 600 dpi or more; set `--min-dpi` accordingly.
- PDFs that need a password to open cannot be read (exit code 2); PDFs with only an owner
  password are checked normally.
- Text in a figure that fills 60 % of the page or more is not measured as figure text.
- `--double-blind` ignores withheld author fields such as "Anonymous CVPR submission", "Redacted"
  or "Paper ID 1234", and software defaults such as "Microsoft Office User". A name next to such words
  ("Jane Doe, submission 123", "作者：张三（匿名投稿）") fails the check. Known cases that
  the words alone do not settle:
  - Names that pass next to a withheld word: in lower case without punctuation in between ("jane doe
    submission"); a single name in lower case ("jane, submission 123", "wangwei，匿名投稿"); a single name in
    capitals, which looks like an acronym ("DOE, submission 12"); a surname that is itself such a word, in
    capitals or after an initial ("KARSTEN BLIND", "K. Blind"); a name where a venue is expected ("Submission
    to Jane Doe", "Anonymous Jane Doe submission") or alone after "Anonymous" ("Anonymous Jane"); a name
    made only of words the tool knows from venues ("Mobile Nature"); and a Chinese given name without its
    surname or a name run together with a journal ("小明匿名投稿", "李雷软件学报匿名投稿").
  - Withheld fields that fail: a venue or a capitalised word the tool does not know, outside "Anonymous …
    submission" and "submission to …" ("Biometrika submission 12"), two acronyms in a row ("ICSE SEIP
    submission 12"), Chinese wording that contains a surname character ("王牌匿名投稿"), and wording with none of
    the withheld words ("Submitted to ICASSP 2027"). "Anonymous Authors" always passes.
- `--max-main-pages` decides whether the References heading opens its page by reading order on one-
  and two-column pages; other layouts can be off by one page.

## Development

```sh
python -m pip install -e ".[test]"
python -m pytest
```

Test PDFs are generated on the fly with reportlab, one per problem. Bug reports with a PDF (or a
description of how it was made) that the tool misjudges are especially welcome.

## License

MIT
