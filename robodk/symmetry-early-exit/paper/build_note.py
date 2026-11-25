"""Builds the HTML of the note from its Markdown source, and on request the PDF and the Word file.

    python3 paper/build_note.py          NOTE.md -> NOTE.html
    python3 paper/build_note.py --check  also lists every letter set as a variable, with its context
    python3 paper/build_note.py --pdf    also prints each HTML file to PDF (needs Chrome or Chromium)
    python3 paper/build_note.py --docx   also converts each HTML file to Word (needs pandoc)

The HTML needs only the standard library of Python 3.9 or later. The PDF is the HTML printed by the
browser on A4 paper. The Word file is only a starting point for editors that cannot open the HTML: it
keeps the text, the tables and the figures, not the page layout.

The note uses a small subset of Markdown, and only that subset is supported:

- `# Title`, then one line with the kind of document, then optional lines such as the authors and a
  copyright notice, each its own paragraph; `## Section`.
- Paragraphs with `**bold**`, `_italic_`, `` `code` `` and `[text](address)`.
- A figure: a paragraph with only `![description](file)`, followed by a paragraph that starts with
  `**Figure N.**` and is its caption.
- A table: an optional paragraph that starts with `**Table N.**`, its caption, followed
  by a pipe table. A separator row of `:---` cells marks a table of text, set left-aligned.
- Under the last heading, each paragraph that starts with `[n]` is a reference.

Mathematics is written as plain text in the Markdown. Here the letters B, c, t and y standing alone, and
any letter followed by a subscript, are set as variables; the subscripts ᵢ and ₀ and the superscript
digits become real subscripts and superscripts. An index that stands alone is written `_i_`. The spaces inside a formula become non-breaking, except
after the slash of a fraction. Panel labels such as "(b, c)" are left alone, and so are the references,
where a lone letter is an initial.
"""
from __future__ import annotations

import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent

CSS = """
  @page { size: A4; margin: 18mm 20mm; }

  :root {
    --body: 10.5pt;
    --ink: #111;
    --link: #1a4f8b;
  }

  * { box-sizing: border-box; }

  html {
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }

  body {
    margin: 0;
    color: var(--ink);
    background: #fff;
    font-family: "Times New Roman", Times, "Liberation Serif", serif;
    font-size: var(--body);
    line-height: 1.32;
    -webkit-hyphens: auto;
    hyphens: auto;
  }

  @media screen {
    body { background: #e9e9e9; }
    .sheet {
      width: 210mm;
      max-width: 100%;
      margin: 8mm auto;
      padding: 18mm 20mm;
      background: #fff;
      box-shadow: 0 0 4px rgba(0, 0, 0, 0.25);
    }
  }

  h1 {
    margin: 0 0 1.5mm;
    font-size: 17pt;
    line-height: 1.15;
    -webkit-hyphens: none;
    hyphens: none;
  }

  .kind {
    margin: 0 0 5mm;
    font-style: italic;
    text-align: left;
  }

  header {
    margin: 0 0 5mm;
  }

  header .kind {
    margin: 0 0 2mm;
  }

  .byline {
    margin: 0 0 0.6mm;
    text-align: left;
  }

  h2 {
    margin: 4.5mm 0 1.5mm;
    font-size: 12pt;
    line-height: 1.2;
    break-after: avoid;
    -webkit-hyphens: none;
    hyphens: none;
  }

  p {
    margin: 0 0 2mm;
    text-align: justify;
    orphans: 2;
    widows: 2;
  }

  var { font-style: italic; }

  code {
    font-family: Menlo, Consolas, "Liberation Mono", monospace;
    font-size: 0.86em;
    overflow-wrap: anywhere;
    -webkit-hyphens: none;
    hyphens: none;
  }

  a {
    color: var(--link);
    text-decoration: none;
  }

  figure {
    margin: 3mm 0 4mm;
    break-inside: avoid;
  }

  figure img {
    display: block;
    width: 100%;
    max-width: 150mm;
    height: auto;
    margin: 0 auto 1.5mm;
  }

  figcaption, caption {
    font-size: 9.5pt;
    text-align: left;
  }

  caption {
    caption-side: top;
    padding-bottom: 1mm;
    -webkit-hyphens: auto;
    hyphens: auto;
  }

  table {
    width: 100%;
    margin: 2mm 0 3mm;
    border-collapse: collapse;
    font-size: 9.5pt;
    font-variant-numeric: tabular-nums;
    break-inside: avoid;
    -webkit-hyphens: none;
    hyphens: none;
  }

  th, td {
    padding: 1mm 2mm;
    text-align: right;
    vertical-align: bottom;
  }

  th:first-child, td:first-child {
    padding-left: 0;
    text-align: left;
  }

  th:last-child, td:last-child { padding-right: 0; }

  thead th {
    border-top: 0.8pt solid var(--ink);
    border-bottom: 0.5pt solid var(--ink);
  }

  tbody tr:last-child td { border-bottom: 0.8pt solid var(--ink); }

  table.text {
    font-size: 9pt;
    line-height: 1.22;
    break-inside: auto;
  }

  table.text tr { break-inside: avoid; }

  table.text th, table.text td {
    width: 26%;
    padding-top: 0.7mm;
    padding-bottom: 0.7mm;
    text-align: left;
    vertical-align: top;
  }

  table.text th:first-child, table.text td:first-child { width: 12%; }

  table.text th:last-child, table.text td:last-child { width: 36%; }

  .refs p {
    margin: 0 0 1mm;
    padding-left: 6mm;
    text-indent: -6mm;
    font-size: 9.5pt;
    text-align: left;
  }
"""

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>{title}</title>
<style>{css}</style>
</head>
<body>
<main class="sheet">

{body}

</main>
</body>
</html>
"""

# Printed width of each figure, by file name without its extension; the others use the full 150 mm.
WIDTHS = {"shared-axis": "124mm", "grid-condition": "130mm"}
SUPERSCRIPTS = str.maketrans("⁻⁰¹²³⁴⁵⁶⁷⁸⁹", "−0123456789")
SUBSCRIPTS = {"ᵢ": "<var>i</var>", "₀": "0"}        # an index is a variable too; a zero is not
PANELS = re.compile(r"\((?:[a-d](?:, )?)+\)")
ALONE = re.compile(r"(?<!\w)([Bcty])(?!\w)")
WITH_SUBSCRIPT = re.compile(r"([A-Za-z])([ᵢ₀])")
SPANS = re.compile(r"(`[^`]+`|\[[^\]]+\]\([^)\s]+\))")
variables = []          # (letter, context), filled for --check


def mathematics(text, letters=True):
    """Variables, subscripts and superscripts in a piece of escaped text."""
    kept = []

    def keep(m):
        kept.append(m.group(0))
        return f"\x00{len(kept) - 1}\x00"

    def alone(m):
        variables.append((m.group(1), text[max(0, m.start() - 28):m.end() + 28]))
        return f"<var>{m.group(1)}</var>"

    if letters:
        # A formula is not broken at its operators: only after the slash between numerator and denominator.
        text = re.sub(r" ([−+×=]|&gt;|&lt;) ", "\u00a0\\1\u00a0", text)
        text = re.sub(r"([Σ∫]) ", "\\1\u00a0", text).replace(" / ", "\u00a0/ ")
        text = re.sub(r"([ᵢ₀]) (?=[A-Za-z][ᵢ₀(])", "\\1\u00a0", text)
        text = re.sub(r"(?<=\by) (?=B\()|(?<=\)) (?=dy\b)", "\u00a0", text)
        text = PANELS.sub(keep, text)
        text = ALONE.sub(alone, text)
        text = re.sub(r"\bdy\b", "d<var>y</var>", text)
    text = WITH_SUBSCRIPT.sub(lambda m: f"<var>{m.group(1)}</var><sub>{SUBSCRIPTS[m.group(2)]}</sub>", text)
    text = re.sub(r"[⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+", lambda m: "<sup>" + m.group(0).translate(SUPERSCRIPTS) + "</sup>", text)
    return re.sub(r"\x00(\d+)\x00", lambda m: kept[int(m.group(1))], text)


def inline(text, letters=True):
    out = []
    for part in SPANS.split(text):
        if part.startswith("`") and part.endswith("`") and len(part) > 2:
            # A long path may break after a slash, so that justified lines keep even spacing.
            out.append("<code>" + html.escape(part[1:-1], quote=False).replace("/", "/<wbr>") + "</code>")
            continue
        link = re.fullmatch(r"\[([^\]]+)\]\(([^)\s]+)\)", part)
        if link:
            out.append(f'<a href="{html.escape(link.group(2))}">{html.escape(link.group(1), quote=False)}</a>')
            continue
        part = mathematics(html.escape(part, quote=False), letters)
        part = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", part)
        part = re.sub(r"(?<!\w)_(.+?)_(?!\w)", r"<i>\1</i>", part)
        out.append(part)
    return "".join(out)


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def table(lines, caption):
    head, rule, rows = cells(lines[0]), cells(lines[1]), [cells(x) for x in lines[2:]]
    text = all(c.startswith(":") for c in rule)
    out = ['<table class="text">' if text else "<table>"]
    if caption:
        out.append(f"  <caption>{inline(caption)}</caption>")
    out += ["  <thead>", "    <tr>"] + [f"      <th>{inline(c)}</th>" for c in head] + ["    </tr>", "  </thead>", "  <tbody>"]
    out += ["    <tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>" for row in rows]
    return "\n".join(out + ["  </tbody>", "</table>"])


def build(source):
    blocks = [b.strip() for b in re.split(r"\n\s*\n", source.read_text(encoding="utf-8")) if b.strip()]
    out, title, references, i = [], "", False, 0
    last_heading = max(k for k, b in enumerate(blocks) if b.startswith("## "))
    while i < len(blocks):
        block = blocks[i]
        following = blocks[i + 1] if i + 1 < len(blocks) else ""
        image = re.fullmatch(r"!\[(.*?)\]\((\S+?)\)", block)
        if block.startswith("# "):
            title = block[2:].strip()
            head = [f"<h1>{inline(title)}</h1>", f'<p class="kind">{inline(following)}</p>']
            i += 2
            while not blocks[i].startswith("## "):                # names and notices: no letter is a variable
                head.append(f'<p class="byline">{inline(blocks[i], letters=False)}</p>')
                i += 1
            out.append("<header>\n" + "\n".join(head) + "\n</header>")
            continue
        elif block.startswith("## "):
            if i == last_heading:
                references = True
            out.append(f"<h2>{inline(block[3:].strip())}</h2>")
            if references:
                out.append('<div class="refs">')
        elif image:
            if not re.match(r"\*\*Fig", following):
                raise SystemExit(f"{source.name}: the figure {image.group(2)} has no caption paragraph")
            width = WIDTHS.get(Path(image.group(2)).name.split(".")[0])
            style = f' style="max-width: {width}"' if width else ""
            out.append(f'<figure>\n  <img src="{html.escape(image.group(2))}" alt="{html.escape(image.group(1))}"{style}>\n'
                       f"  <figcaption>{inline(following)}</figcaption>\n</figure>")
            i += 1
        elif block.startswith("|"):
            out.append(table(block.splitlines(), ""))
        elif re.match(r"\*\*Ta", block) and following.startswith("|"):
            out.append(table(following.splitlines(), block))
            i += 1
        elif references:
            out[-1] += f"\n  <p>{inline(block, letters=False)}</p>"     # initials such as "B." are not variables
        else:
            out.append(f"<p>{inline(' '.join(block.splitlines()))}</p>")
        i += 1
    if references:
        out[-1] += "\n</div>"
    return PAGE.format(title=html.escape(title, quote=False), css=CSS, body="\n\n".join(out))


BROWSERS = ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "google-chrome", "chromium", "chromium-browser", "chrome")


def print_pdf(page):
    """The HTML file printed to PDF by a Chromium browser without a window, with a throwaway profile."""
    browser = next((b if os.path.isabs(b) else shutil.which(b) for b in BROWSERS
                    if (os.path.exists(b) if os.path.isabs(b) else shutil.which(b))), None)
    if not browser:
        raise SystemExit("--pdf needs Chrome or Chromium")
    target = page.with_suffix(".pdf")
    profile = tempfile.mkdtemp(prefix="note-pdf-")
    try:
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={profile}",
                        "--no-pdf-header-footer", f"--print-to-pdf={target}", page.as_uri()],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
    finally:
        shutil.rmtree(profile, ignore_errors=True)
    return target


def convert_docx(page):
    """The HTML file converted to Word by pandoc. pandoc reads <var> as code, so variables go in as italics."""
    if not shutil.which("pandoc"):
        raise SystemExit("--docx needs pandoc")
    target = page.with_suffix(".docx")
    text = page.read_text(encoding="utf-8").replace("<var>", "<i>").replace("</var>", "</i>")
    command = ["pandoc", "--from", "html", "--to", "docx", f"--resource-path={HERE}", "--output", str(target)]
    # pandoc already takes the title from <title>; the heading would repeat it, and the line under it is the subtitle.
    text = re.sub(r"<h1>.*?</h1>\s*", "", text, count=1, flags=re.S)
    kind = re.search(r'<p class="kind">(.*?)</p>\s*', text, flags=re.S)
    if kind:
        text = text.replace(kind.group(0), "", 1)
        command += ["--metadata", "subtitle=" + html.unescape(re.sub(r"<[^>]+>", "", kind.group(1)))]
    subprocess.run(command, input=text.encode("utf-8"), check=True, timeout=300)
    return target


def main():
    options = set(sys.argv[1:])
    unknown = options - {"--check", "--pdf", "--docx"}
    if unknown:
        raise SystemExit(f"unknown option: {' '.join(sorted(unknown))}\n{__doc__}")
    source = HERE / "NOTE.md"
    target = source.with_suffix(".html")
    target.write_text(build(source), encoding="utf-8")
    print(f"{source.name} -> {target.name}")
    if "--check" in options:
        for letter, context in variables:
            print(f"   {letter}  …{' '.join(context.split())}…")
    if "--pdf" in options:
        print(f"{target.name} -> {print_pdf(target).name}")
    if "--docx" in options:
        print(f"{target.name} -> {convert_docx(target).name}")


if __name__ == "__main__":
    main()
