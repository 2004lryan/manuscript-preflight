# Changelog

## 0.1.1 (2026-12-31)

- `--double-blind` reports a name that sits next to words such as "submission", "review" or "blind" in the author field ("Jane Doe, submission 123", "Jane Doe (for review)", "张三（匿名投稿）"). Such fields used to pass.
- `--double-blind` accepts Chinese wording that withholds the authors without the word "匿名" ("作者信息已隐去", "双盲评审", "稿件编号 123"). Such fields used to fail.
- A venue or a capitalised word the tool does not know, next to a withheld word, now reads as a name and fails ("Biometrika submission 12", "ICSE SEIP submission 12"); "Anonymous Biometrika submission" and "Submission to Biometrika" pass. Some names still pass, for example in lower case ("jane doe submission"). The README lists the cases the check cannot tell apart.

## 0.1.0 (2026-12-16)

- First release: font embedding and Type 3 fonts, printed size of figure text, image resolution, page fill, document properties (author names, malformed UTF-16 values), page size, page count and main-text length.
- Command line with text and JSON output, a composite GitHub Action and a pre-commit hook.
