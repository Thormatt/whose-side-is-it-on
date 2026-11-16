"""Build a report as a Word file laid out like Apart's sprint template, ready to open in Google Docs.

Apart's template is a Google Doc: Old Standard TT throughout, a ruled title block with a footnote, an
indented abstract, and "Code and Data" as its own section. Apart asks for the submitted PDF to use it,
so this converts a pandoc-markdown report (YAML title and author header) into that layout.
"""

import argparse
import re
import subprocess
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import yaml

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "writeup/report.md"
FONT = "Old Standard TT"
FONT_XML = f'<w:rFonts w:ascii="{FONT}" w:hAnsi="{FONT}" w:eastAsia="{FONT}" w:cs="{FONT}"/>'
SPRINT_URL = "https://apartresearch.com/sprints/ai-x-epistemics-research-sprint-2026-11-13-to-2026-11-15"
FOOTNOTE = f"Research conducted at the [AI x Epistemics Research Sprint]({SPRINT_URL}), November 2026."
PAGE_WIDTH = 9360  # twips of text width on US Letter with one-inch margins, as in the template
PAGE_XML = ('<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" '
            'w:left="1440" w:header="720" w:footer="720" w:gutter="0"/></w:sectPr>')
TABLE_BORDERS = ("<w:tblBorders>" + "".join(
    f'<w:{edge} w:val="single" w:sz="{size}" w:space="0" w:color="{color}"/>'
    for edge, size, color in (("top", 8, "000000"), ("bottom", 8, "000000"), ("insideH", 4, "999999"))) + "</w:tblBorders>")


def size(half_points: int) -> str:
    return f'<w:sz w:val="{half_points}"/><w:szCs w:val="{half_points}"/>'


def spacing(before: int, after: int, line: int = 276) -> str:
    return f'<w:spacing w:before="{before}" w:after="{after}" w:line="{line}" w:lineRule="auto"/>'


def heading(level: int, before: int, after: int, line: int) -> str:
    return f'<w:keepNext/><w:keepLines/>{spacing(before, after, line)}<w:outlineLvl w:val="{level}"/>'


# style id -> (paragraph properties, run properties); sizes and spacing are read off Apart's template
STYLES = {
    "BodyText": (spacing(0, 120), ""),
    "FirstParagraph": (spacing(0, 120), ""),
    "Compact": (spacing(0, 40), ""),
    "Title": ("<w:keepNext/><w:keepLines/>" + spacing(0, 200, 240) + '<w:jc w:val="center"/>', "<w:b/>" + size(40)),
    "Heading1": (heading(0, 200, 0, 360), "<w:b/>" + size(28)),
    "Heading2": (heading(1, 200, 0, 360), "<w:b/>" + size(28)),
    "Heading3": (heading(2, 160, 40, 276), "<w:b/>" + size(26)),
    "Heading4": (heading(3, 120, 40, 276), "<w:b/><w:i/>" + size(22)),
    "Abstract": (spacing(0, 200, 240) + '<w:ind w:left="1420" w:right="1530"/><w:jc w:val="both"/>', ""),
    "Caption": (spacing(60, 160, 240), size(19)),
    "ImageCaption": (spacing(60, 160, 240) + '<w:jc w:val="center"/>', size(19)),
    "TableCaption": ("<w:keepNext/>" + spacing(160, 60, 240), size(19)),
    "CaptionedFigure": ("<w:keepNext/>" + spacing(120, 0, 240) + '<w:jc w:val="center"/>', ""),
    "FootnoteText": (spacing(0, 0, 240), size(20)),
    "Hyperlink": ("", '<w:color w:val="1155CC"/><w:u w:val="single"/>'),
}
TABLE_TEXT_STYLE = ('<w:style w:type="paragraph" w:customStyle="1" w:styleId="TableText"><w:name w:val="Table Text"/>'
                    f'<w:basedOn w:val="Normal"/><w:pPr>{spacing(20, 20, 240)}</w:pPr><w:rPr>{size(19)}</w:rPr></w:style>')
TABLE_SPACER = '<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="140" w:lineRule="exact"/></w:pPr></w:p>'


def doc_defaults(body_half_points: int) -> str:
    return (f'<w:docDefaults><w:rPrDefault><w:rPr>{FONT_XML}{size(body_half_points)}<w:lang w:val="en-US"/></w:rPr></w:rPrDefault>'
            f"<w:pPrDefault><w:pPr>{spacing(0, 0)}</w:pPr></w:pPrDefault></w:docDefaults>")


def split_front_matter(text: str) -> tuple[dict, str]:
    match = re.match(r"---\n(.*?)\n---\n", text, flags=re.S)
    if not match:
        raise ValueError("report has no YAML header")
    return yaml.safe_load(match.group(1)), text[match.end():]


def parse_authors(entries: str | list[str]) -> list[tuple[str, str]]:
    """Split "Name (affiliation)" or "Name, affiliation" entries; the "With Apart Research" line is not an author.

    The affiliation is whatever follows the last comma, so a title such as "Esq." stays with the name.
    """
    authors = []
    for entry in [entries] if isinstance(entries, str) else entries:
        entry = entry.strip()
        if entry.lower().startswith("with apart"):
            continue
        bracketed = re.match(r"(.+?)\s*\((.+)\)$", entry)
        if bracketed:
            authors.append((bracketed.group(1), bracketed.group(2)))
        elif "," in entry:
            name, affiliation = entry.rsplit(",", 1)
            authors.append((name.strip(), affiliation.strip()))
        else:
            authors.append((entry, ""))
    return authors


def take_section(body: str, title: str) -> tuple[str, str]:
    """Remove a top-level section; return its text and the body without it."""
    match = re.search(rf"^# {re.escape(title)}\n(.*?)(?=^# |\Z)", body, flags=re.S | re.M)
    if not match:
        return "", body
    return match.group(1).strip(), body[:match.start()] + body[match.end():]


def lift_code_and_data(body: str) -> str:
    """The template gives "Code and Data" its own section before the references."""
    match = re.search(r"^\*\*Code and data\.\*\* (.+?)\n(?=\n|\Z)", body, flags=re.S | re.M)
    if not match or re.search(r"^#+ Code and Data", body, flags=re.M | re.I):
        return body
    body = body[:match.start()] + body[match.end():]
    references = re.search(r"^# References", body, flags=re.M)
    position = references.start() if references else len(body)
    return body[:position] + f"# Code and Data\n\n{match.group(1).strip()}\n\n" + body[position:]


def number_captions(body: str) -> str:
    """Word output has no automatic numbering, so write "Figure 1." and "Table 1." into the captions."""
    counts = {"Figure": 0, "Table": 0}

    def numbered(kind: str, caption: str) -> str:
        counts[kind] += 1
        return caption if re.match(rf"{kind} \d", caption) else f"{kind} {counts[kind]}. {caption}"

    body = re.sub(r"^!\[(.+?)\]\(", lambda m: f"![{numbered('Figure', m.group(1))}](", body, flags=re.M)
    return re.sub(r"^Table: (.+)$", lambda m: f"Table: {numbered('Table', m.group(1))}", body, flags=re.M)


def run(text: str, bold: bool = False, half_points: int | None = None) -> str:
    properties = ("<w:b/>" if bold else "") + (size(half_points) if half_points else "")
    return f'<w:r><w:rPr>{properties}</w:rPr><w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def centered(runs: str, before: int = 0, after: int = 0, border: str = "") -> str:
    return f'<w:p><w:pPr>{border}{spacing(before, after, 240)}<w:jc w:val="center"/></w:pPr>{runs}</w:p>'


def rule(eighths_of_a_point: int) -> str:
    return centered("", border=f'<w:pBdr><w:top w:val="single" w:sz="{eighths_of_a_point}" w:space="1" w:color="000000"/></w:pBdr>')


def author_table(authors: list[tuple[str, str]]) -> str:
    width = PAGE_WIDTH // len(authors)
    cells = "".join(
        f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/></w:tcPr>'
        + centered(run(name, bold=True)) + centered(run(affiliation[:1].upper() + affiliation[1:])) + "</w:tc>"
        for name, affiliation in authors)
    grid = "".join(f'<w:gridCol w:w="{width}"/>' for _ in authors)
    return (f'<w:tbl><w:tblPr><w:tblW w:w="{PAGE_WIDTH}" w:type="dxa"/><w:jc w:val="center"/><w:tblLayout w:type="fixed"/>'
            f"</w:tblPr><w:tblGrid>{grid}</w:tblGrid><w:tr>{cells}</w:tr></w:tbl>")


def raw(xml: str) -> str:
    return f"```{{=openxml}}\n{xml}\n```"


def scale_figures(body: str, scale: float) -> str:
    return re.sub(r"\{width=(\d+)%\}", lambda m: f"{{width={round(int(m.group(1)) * scale)}%}}", body)


def to_template_markdown(report_md: str, figure_scale: float = 1.0) -> str:
    """Rewrite a report's markdown so pandoc lays it out like Apart's template."""
    meta, body = split_front_matter(report_md)
    title = re.sub(r"\\thanks\{.*?\}", "", meta["title"]).strip()
    abstract, body = take_section(body, "Abstract")
    abstract = abstract or str(meta.get("abstract", "")).strip()
    with_apart = centered(run("With", bold=True) + "<w:r><w:br/></w:r>" + run("Apart Research"), before=200, after=200)
    header = [
        raw(rule(24)),
        f'::: {{custom-style="Title"}}\n{title}^[{FOOTNOTE}]\n:::',
        raw(rule(8) + author_table(parse_authors(meta["author"])) + with_apart
            + centered(run("Abstract", bold=True, half_points=28), before=240, after=200)),
        f'::: {{custom-style="Abstract"}}\n{abstract}\n:::',
    ]
    return "\n\n".join(header) + "\n\n" + scale_figures(number_captions(lift_code_and_data(body)), figure_scale).strip() + "\n"


def set_style(styles_xml: str, style_id: str, paragraph: str, text: str) -> str:
    match = re.search(rf'(<w:style [^>]*w:styleId="{style_id}"[^>]*>)(.*?)(</w:style>)', styles_xml, flags=re.S)
    if not match:
        raise KeyError(f"pandoc's reference file has no style {style_id}")
    kept = re.sub(r"<w:pPr>.*?</w:pPr>|<w:rPr>.*?</w:rPr>", "", match.group(2), flags=re.S)
    block = (match.group(1) + kept + (f"<w:pPr>{paragraph}</w:pPr>" if paragraph else "")
             + (f"<w:rPr>{text}</w:rPr>" if text else "") + match.group(3))
    return styles_xml[:match.start()] + block + styles_xml[match.end():]


def template_styles(styles_xml: str, body_half_points: int = 22) -> str:
    styles_xml = re.sub(r"<w:rFonts [^>]*/>", lambda m: m.group(0) if "Consolas" in m.group(0) else FONT_XML, styles_xml)
    styles_xml = re.sub(r"<w:color [^>]*/>", "", styles_xml)
    styles_xml = re.sub(r"<w:docDefaults>.*?</w:docDefaults>", doc_defaults(body_half_points), styles_xml, flags=re.S)
    for style_id, (paragraph, text) in STYLES.items():
        styles_xml = set_style(styles_xml, style_id, paragraph, text)
    return styles_xml.replace("</w:styles>", TABLE_TEXT_STYLE + "</w:styles>")


def restyle_tables(document_xml: str) -> str:
    """Google Docs ignores Word table styles, so write the rules, the smaller text and the bold header in directly."""

    def restyle(match: re.Match) -> str:
        table = match.group(0)
        if '<w:tblStyle w:val="Table"' not in table:
            return table
        table = table.replace('<w:pStyle w:val="Compact"', '<w:pStyle w:val="TableText"')
        anchor = next(tag for tag in ("<w:tblLayout", "<w:tblCellMar", "<w:tblLook", "</w:tblPr>") if tag in table)
        table = table.replace(anchor, TABLE_BORDERS + anchor, 1)
        # pandoc sizes columns for a 5.5-inch text block; stretch them to the template's 6.5 inches
        widths = [int(w) for w in re.findall(r'<w:gridCol w:w="(\d+)"', table)]
        stretch = PAGE_WIDTH / sum(widths)
        table = re.sub(r'<w:gridCol w:w="(\d+)"', lambda m: f'<w:gridCol w:w="{round(int(m.group(1)) * stretch)}"', table)
        first_row = re.search(r"<w:tr>.*?</w:tr>|<w:tr .*?</w:tr>", table, flags=re.S)
        if first_row and "<w:tblHeader" in first_row.group(0):
            bold = re.sub(r"<w:r>(?!<w:rPr>)", "<w:r><w:rPr></w:rPr>", first_row.group(0)).replace("<w:r><w:rPr>", "<w:r><w:rPr><w:b/>")
            table = table[:first_row.start()] + bold + table[first_row.end():]
        return table + TABLE_SPACER

    return re.sub(r"<w:tbl>.*?</w:tbl>", restyle, document_xml, flags=re.S)


def rewrite_docx(source: Path, target: Path, edits: dict) -> None:
    """Copy a .docx, passing the named parts through their edit function."""
    with zipfile.ZipFile(source) as archive:
        parts = [(info, archive.read(info.filename)) for info in archive.infolist()]
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for info, data in parts:
            edit = edits.get(info.filename)
            archive.writestr(info, edit(data.decode()).encode() if edit else data)


def build(source: Path, out: Path, workdir: Path, body_points: float = 11, figure_scale: float = 1.0, heading_shift: int = 1) -> Path:
    workdir.mkdir(parents=True, exist_ok=True)
    default, reference, draft = workdir / "pandoc-default.docx", workdir / "apart-reference.docx", workdir / "draft.docx"
    default.write_bytes(subprocess.run(["pandoc", "--print-default-data-file", "reference.docx"], check=True, capture_output=True).stdout)
    rewrite_docx(default, reference, {
        "word/styles.xml": lambda xml: template_styles(xml, round(body_points * 2)),
        "word/document.xml": lambda xml: re.sub(r"<w:sectPr>.*?</w:sectPr>", PAGE_XML, xml, flags=re.S),
    })
    subprocess.run(
        ["pandoc", "-f", "markdown", "-t", "docx", f"--shift-heading-level-by={heading_shift}", f"--reference-doc={reference}",
         "--resource-path=.:..", "-o", str(draft)],
        input=to_template_markdown(source.read_text(), figure_scale), text=True, check=True, capture_output=True, cwd=source.parent,
    )
    rewrite_docx(draft, out, {"word/document.xml": restyle_tables})
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a report as a Word file in the layout of Apart's template.")
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--workdir", type=Path, default=ROOT / ".build/apart-docx")
    parser.add_argument("--body-points", type=float, default=11, help="body text size; the template uses 11")
    parser.add_argument("--figure-scale", type=float, default=1.0, help="multiply the report's figure widths by this")
    parser.add_argument("--heading-shift", type=int, default=1, help="1 when sections are '#' headings, 0 when they are '##'")
    args = parser.parse_args()
    source = args.source.resolve()
    out = (args.out or source.with_name(source.stem + "-apart-template.docx")).resolve()
    print(f"wrote {build(source, out, args.workdir.resolve(), args.body_points, args.figure_scale, args.heading_shift)}")


if __name__ == "__main__":
    main()
