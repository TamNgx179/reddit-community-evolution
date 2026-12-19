"""Export verified Markdown storytelling documents to self-contained DOCX and PDF files.

Reads `reports/storytelling/storytelling_vi.md` and `reports/storytelling/storytelling_en.md`,
embeds all referenced PNG figures directly, and produces:
- `reports/storytelling/storytelling_vi.docx`
- `reports/storytelling/storytelling_vi.pdf`
- `reports/storytelling/storytelling_en.docx`
- `reports/storytelling/storytelling_en.pdf`
"""

from __future__ import annotations

import base64
import html
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape as xml_escape
import zipfile

from PIL import Image

STORY_DIR = Path("reports/storytelling")
CHROME_CANDIDATES = (
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
)

INLINE_TOKEN_RE = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)")
IMG_RE = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)$")


def parse_markdown_blocks(md_text: str) -> list[dict]:
    """Parse structured markdown elements used in storytelling_vi.md and storytelling_en.md."""
    lines = md_text.splitlines()
    blocks: list[dict] = []
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()
        if not stripped:
            i += 1
            continue
        if stripped == "---":
            blocks.append({"type": "hr"})
            i += 1
            continue
        if stripped.startswith("# "):
            blocks.append({"type": "h1", "text": stripped[2:].strip()})
            i += 1
            continue
        if stripped.startswith("## "):
            blocks.append({"type": "h2", "text": stripped[3:].strip()})
            i += 1
            continue
        if stripped.startswith("### "):
            blocks.append({"type": "h3", "text": stripped[4:].strip()})
            i += 1
            continue
        img_match = IMG_RE.match(stripped)
        if img_match:
            blocks.append({"type": "image", "alt": img_match.group(1), "src": img_match.group(2)})
            i += 1
            continue
        if stripped.startswith("|") and i + 1 < len(lines) and lines[i + 1].strip().startswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i].strip())
                i += 1
            rows = [[cell.strip() for cell in row.strip("|").split("|")] for row in table_lines]
            header = rows[0]
            body = [r for r in rows[2:] if len(r) == len(header)]
            blocks.append({"type": "table", "header": header, "rows": body})
            continue
        if stripped.startswith("- "):
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append(lines[i].strip()[2:].strip())
                i += 1
            blocks.append({"type": "list", "items": items})
            continue
        if stripped.startswith("*") and stripped.endswith("*") and not stripped.startswith("**"):
            blocks.append({"type": "caption", "text": stripped.strip("*").strip()})
            i += 1
            continue
        para_lines = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if not nxt or nxt.startswith(("#", "|", "- ", "---", "![")) or (
                nxt.startswith("*") and nxt.endswith("*") and not nxt.startswith("**")
            ):
                break
            para_lines.append(nxt)
            i += 1
        blocks.append({"type": "paragraph", "text": " ".join(para_lines)})
    return blocks


def inline_to_html(text: str) -> str:
    parts: list[str] = []
    pos = 0
    for m in INLINE_TOKEN_RE.finditer(text):
        if m.start() > pos:
            parts.append(html.escape(text[pos : m.start()]))
        tok = m.group(0)
        if tok.startswith("**"):
            parts.append(f"<strong>{html.escape(tok[2:-2])}</strong>")
        elif tok.startswith("*"):
            parts.append(f"<em>{html.escape(tok[1:-1])}</em>")
        else:
            parts.append(f"<code>{html.escape(tok[1:-1])}</code>")
        pos = m.end()
    if pos < len(text):
        parts.append(html.escape(text[pos:]))
    return "".join(parts)


def blocks_to_html(blocks: list[dict], base_dir: Path, title: str) -> str:
    body: list[str] = []
    i = 0
    while i < len(blocks):
        blk = blocks[i]
        btype = blk["type"]
        if btype == "h1":
            body.append(f"<h1>{inline_to_html(blk['text'])}</h1>")
        elif btype == "h2":
            body.append(f"<h2>{inline_to_html(blk['text'])}</h2>")
        elif btype == "h3":
            body.append(f"<h3>{inline_to_html(blk['text'])}</h3>")
        elif btype == "hr":
            body.append("<hr />")
        elif btype == "paragraph":
            body.append(f"<p>{inline_to_html(blk['text'])}</p>")
        elif btype == "caption":
            body.append(f"<p class='caption'>{inline_to_html(blk['text'])}</p>")
        elif btype == "list":
            lis = "".join(f"<li>{inline_to_html(item)}</li>" for item in blk["items"])
            body.append(f"<ul>{lis}</ul>")
        elif btype == "table":
            ths = "".join(f"<th>{inline_to_html(h)}</th>" for h in blk["header"])
            trs = "".join(
                "<tr>" + "".join(f"<td>{inline_to_html(c)}</td>" for c in row) + "</tr>"
                for row in blk["rows"]
            )
            body.append(f"<table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table>")
        elif btype == "image":
            img_path = base_dir / blk["src"]
            encoded = base64.b64encode(img_path.read_bytes()).decode("ascii")
            alt = html.escape(blk["alt"])
            cap_html = ""
            if i + 1 < len(blocks) and blocks[i + 1]["type"] == "caption":
                cap_html = f"<figcaption>{inline_to_html(blocks[i + 1]['text'])}</figcaption>"
                i += 1
            body.append(
                f"<figure><img src='data:image/png;base64,{encoded}' alt='{alt}' />{cap_html}</figure>"
            )
        i += 1

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>{html.escape(title)}</title>
<style>
  @page {{
    size: A4;
    margin: 18mm 16mm 18mm 16mm;
  }}
  body {{
    font-family: "Segoe UI", "DejaVu Sans", Arial, sans-serif;
    font-size: 10.5pt;
    line-height: 1.52;
    color: #1a202c;
    max-width: 100%;
  }}
  h1 {{
    font-size: 17pt;
    line-height: 1.25;
    color: #1a365d;
    border-bottom: 2px solid #2b6cb0;
    padding-bottom: 6px;
    margin-top: 0;
    margin-bottom: 14px;
  }}
  h2 {{
    font-size: 13.5pt;
    color: #2b6cb0;
    margin-top: 20px;
    margin-bottom: 8px;
    page-break-after: avoid;
  }}
  h3 {{
    font-size: 11.5pt;
    color: #2d3748;
    margin-top: 15px;
    margin-bottom: 6px;
    page-break-after: avoid;
  }}
  p {{
    margin: 0 0 9px 0;
    text-align: justify;
  }}
  ul {{
    margin: 4px 0 10px 18px;
    padding-left: 8px;
  }}
  li {{
    margin-bottom: 3px;
    font-size: 9.2pt;
    overflow-wrap: normal;
    word-break: normal;
  }}
  li code {{
    font-size: 7.4pt;
    overflow-wrap: anywhere;
    word-break: normal;
  }}
  table code {{
    font-size: 7.4pt;
    overflow-wrap: normal;
    word-break: normal;
  }}
  table td:last-child code {{
    overflow-wrap: anywhere;
  }}
  code {{
    font-family: Consolas, "DejaVu Sans Mono", monospace;
    font-size: 9pt;
    background: #edf2f7;
    padding: 1px 4px;
    border-radius: 3px;
  }}
  figure {{
    margin: 12px 0 14px 0;
    text-align: center;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  figure img {{
    width: 100%;
    height: auto;
    border: 1px solid #e2e8f0;
    border-radius: 4px;
  }}
  figcaption, p.caption {{
    margin-top: 5px;
    font-size: 9pt;
    font-style: italic;
    color: #4a5568;
    text-align: center;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 10px 0 14px 0;
    font-size: 8.0pt;
    line-height: 1.32;
    table-layout: auto;
  }}
  th, td {{
    border: 1px solid #cbd5e0;
    padding: 4px 5px;
    vertical-align: top;
    text-align: left;
    overflow-wrap: normal;
    word-break: normal;
  }}
  th {{
    background: #ebf4ff;
    color: #1a365d;
    font-weight: 600;
  }}
  tr:nth-child(even) td {{
    background: #f8fafc;
  }}
  hr {{
    border: none;
    border-top: 1px solid #cbd5e0;
    margin: 18px 0;
  }}
</style>
</head>
<body>
{"".join(body)}
</body>
</html>
"""


def find_browser() -> Path:
    for candidate in CHROME_CANDIDATES:
        if candidate.exists():
            return candidate
    for exe in ("chrome", "msedge"):
        resolved = shutil.which(exe)
        if resolved:
            return Path(resolved)
    raise FileNotFoundError("Neither Chrome nor Edge found for PDF export.")


def export_pdf(html_text: str, out_pdf: Path) -> None:
    browser = find_browser()
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        html_path = tmp_dir / "doc.html"
        profile_dir = tmp_dir / "profile"
        html_path.write_text(html_text, encoding="utf-8")
        cmd = [
            str(browser),
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            f"--user-data-dir={profile_dir}",
            "--no-pdf-header-footer",
            f"--print-to-pdf={out_pdf.resolve()}",
            html_path.resolve().as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode != 0 or not out_pdf.exists():
            raise RuntimeError(f"PDF export failed ({res.returncode}): {res.stderr}")


def _runs_xml(text: str, force_italic: bool = False, size_half_pt: int = 22) -> str:
    out: list[str] = []
    pos = 0
    for m in INLINE_TOKEN_RE.finditer(text):
        if m.start() > pos:
            out.append(_single_run(text[pos : m.start()], italic=force_italic, size=size_half_pt))
        tok = m.group(0)
        if tok.startswith("**"):
            out.append(_single_run(tok[2:-2], bold=True, italic=force_italic, size=size_half_pt))
        elif tok.startswith("*"):
            out.append(_single_run(tok[1:-1], italic=True, size=size_half_pt))
        else:
            out.append(_single_run(tok[1:-1], code=True, italic=force_italic, size=size_half_pt - 2))
        pos = m.end()
    if pos < len(text):
        out.append(_single_run(text[pos:], italic=force_italic, size=size_half_pt))
    return "".join(out) or _single_run("", size=size_half_pt)


def _single_run(
    text: str,
    *,
    bold: bool = False,
    italic: bool = False,
    code: bool = False,
    color: str | None = None,
    size: int = 22,
) -> str:
    rpr = [f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>']
    if bold:
        rpr.append("<w:b/>")
    if italic:
        rpr.append("<w:i/>")
    if code:
        rpr.append('<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/>')
        rpr.append('<w:shd w:val="clear" w:color="auto" w:fill="EDF2F7"/>')
    if color:
        rpr.append(f'<w:color w:val="{color}"/>')
    return f'<w:r><w:rPr>{"".join(rpr)}</w:rPr><w:t xml:space="preserve">{xml_escape(text)}</w:t></w:r>'


def _drawing_xml(rel_id: str, doc_pr_id: int, img_path: Path, max_width_in: float = 6.35) -> str:
    with Image.open(img_path) as im:
        w_px, h_px = im.size
    emu_per_in = 914400
    cx = int(max_width_in * emu_per_in)
    cy = int(cx * (h_px / max(w_px, 1)))
    name = xml_escape(img_path.name)
    return (
        f'<w:p><w:pPr><w:jc w:val="center"/><w:spacing w:before="120" w:after="60"/></w:pPr>'
        f"<w:r><w:drawing>"
        f'<wp:inline distT="0" distB="0" distL="0" distR="0">'
        f'<wp:extent cx="{cx}" cy="{cy}"/>'
        f'<wp:docPr id="{doc_pr_id}" name="{name}"/>'
        f"<wp:cNvGraphicFramePr>"
        f'<a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/>'
        f"</wp:cNvGraphicFramePr>"
        f'<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        f'<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        f'<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        f'<pic:nvPicPr><pic:cNvPr id="{doc_pr_id}" name="{name}"/><pic:cNvPicPr/></pic:nvPicPr>'
        f"<pic:blipFill>"
        f'<a:blip r:embed="{rel_id}"/>'
        f"<a:stretch><a:fillRect/></a:stretch>"
        f"</pic:blipFill>"
        f"<pic:spPr>"
        f'<a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
        f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
        f"</pic:spPr>"
        f"</pic:pic></a:graphicData></a:graphic>"
        f"</wp:inline></w:drawing></w:r></w:p>"
    )


def export_docx(blocks: list[dict], base_dir: Path, out_docx: Path) -> None:
    body_xml: list[str] = []
    media_entries: list[tuple[str, str, bytes]] = []  # (rel_id, archive_name, bytes)
    img_idx = 0

    for blk in blocks:
        btype = blk["type"]
        if btype == "h1":
            body_xml.append(
                '<w:p><w:pPr><w:spacing w:before="80" w:after="160"/>'
                '<w:pBdr><w:bottom w:val="single" w:sz="12" w:space="4" w:color="2B6CB0"/></w:pBdr>'
                f'</w:pPr>{_single_run(blk["text"], bold=True, color="1A365D", size=34)}</w:p>'
            )
        elif btype == "h2":
            body_xml.append(
                '<w:p><w:pPr><w:keepNext/><w:spacing w:before="240" w:after="100"/></w:pPr>'
                f'{_single_run(blk["text"], bold=True, color="2B6CB0", size=27)}</w:p>'
            )
        elif btype == "h3":
            body_xml.append(
                '<w:p><w:pPr><w:keepNext/><w:spacing w:before="180" w:after="80"/></w:pPr>'
                f'{_single_run(blk["text"], bold=True, color="2D3748", size=23)}</w:p>'
            )
        elif btype == "hr":
            body_xml.append(
                '<w:p><w:pPr><w:spacing w:before="120" w:after="120"/>'
                '<w:pBdr><w:bottom w:val="single" w:sz="6" w:space="1" w:color="CBD5E0"/></w:pBdr>'
                "</w:pPr></w:p>"
            )
        elif btype == "paragraph":
            body_xml.append(
                '<w:p><w:pPr><w:spacing w:after="120" w:line="300" w:lineRule="auto"/></w:pPr>'
                f'{_runs_xml(blk["text"], size_half_pt=21)}</w:p>'
            )
        elif btype == "caption":
            body_xml.append(
                '<w:p><w:pPr><w:jc w:val="center"/><w:spacing w:after="160"/></w:pPr>'
                f'{_runs_xml(blk["text"], force_italic=True, size_half_pt=18)}</w:p>'
            )
        elif btype == "list":
            for item in blk["items"]:
                body_xml.append(
                    '<w:p><w:pPr><w:ind w:left="360" w:hanging="180"/>'
                    '<w:spacing w:after="60"/></w:pPr>'
                    f'{_single_run("•  ", size=19)}{_runs_xml(item, size_half_pt=19)}</w:p>'
                )
        elif btype == "image":
            img_idx += 1
            rel_id = f"rId{img_idx + 10}"
            arc_name = f"media/image{img_idx}.png"
            img_path = base_dir / blk["src"]
            media_entries.append((rel_id, arc_name, img_path.read_bytes()))
            body_xml.append(_drawing_xml(rel_id, img_idx, img_path))
        elif btype == "table":
            ncols = max(len(blk["header"]), 1)
            col_w = int(9144 // ncols)
            grid = "".join(f'<w:gridCol w:w="{col_w}"/>' for _ in range(ncols))
            tbl_rows: list[str] = []
            # Header row
            hdr_cells = "".join(
                f'<w:tc><w:tcPr><w:tcW w:w="{col_w}" w:type="dxa"/>'
                '<w:shd w:val="clear" w:color="auto" w:fill="EBF4FF"/></w:tcPr>'
                f'<w:p><w:pPr><w:spacing w:before="40" w:after="40"/></w:pPr>'
                f'{_single_run(h, bold=True, color="1A365D", size=17)}</w:p></w:tc>'
                for h in blk["header"]
            )
            tbl_rows.append(f"<w:tr><w:trPr><w:tblHeader/></w:trPr>{hdr_cells}</w:tr>")
            for idx, r in enumerate(blk["rows"]):
                fill = ' w:fill="F8FAFC"' if idx % 2 == 1 else ""
                shd = f'<w:shd w:val="clear" w:color="auto"{fill}/>' if fill else ""
                cells = "".join(
                    f'<w:tc><w:tcPr><w:tcW w:w="{col_w}" w:type="dxa"/>{shd}</w:tcPr>'
                    f'<w:p><w:pPr><w:spacing w:before="30" w:after="30"/></w:pPr>'
                    f'{_runs_xml(c, size_half_pt=17)}</w:p></w:tc>'
                    for c in r
                )
                tbl_rows.append(f"<w:tr>{cells}</w:tr>")
            body_xml.append(
                "<w:tbl><w:tblPr>"
                '<w:tblW w:w="9144" w:type="dxa"/>'
                "<w:tblBorders>"
                '<w:top w:val="single" w:sz="4" w:space="0" w:color="CBD5E0"/>'
                '<w:left w:val="single" w:sz="4" w:space="0" w:color="CBD5E0"/>'
                '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="CBD5E0"/>'
                '<w:right w:val="single" w:sz="4" w:space="0" w:color="CBD5E0"/>'
                '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="CBD5E0"/>'
                '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="CBD5E0"/>'
                "</w:tblBorders>"
                '<w:tblCellMar><w:top w:w="60" w:type="dxa"/><w:left w:w="90" w:type="dxa"/>'
                '<w:bottom w:w="60" w:type="dxa"/><w:right w:w="90" w:type="dxa"/></w:tblCellMar>'
                f"</w:tblPr><w:tblGrid>{grid}</w:tblGrid>{''.join(tbl_rows)}</w:tbl>"
                '<w:p><w:pPr><w:spacing w:after="80"/></w:pPr></w:p>'
            )

    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Default Extension="png" ContentType="image/png"/>'
        '<Override PartName="/word/document.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        "</Types>"
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="word/document.xml"/>'
        "</Relationships>"
    )
    doc_rels_items = [
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
    ]
    for rel_id, arc_name, _ in media_entries:
        doc_rels_items.append(
            f'<Relationship Id="{rel_id}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="{arc_name}"/>'
        )
    doc_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(doc_rels_items)
        + "</Relationships>"
    )
    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:docDefaults><w:rPrDefault><w:rPr>'
        '<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/>'
        '<w:sz w:val="21"/><w:szCs w:val="21"/>'
        "</w:rPr></w:rPrDefault></w:docDefaults>"
        "</w:styles>"
    )
    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">'
        "<w:body>"
        + "".join(body_xml)
        + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1080" w:right="1080" w:bottom="1080" w:left="1080" w:header="720" w:footer="720" w:gutter="0"/>'
        "</w:sectPr></w:body></w:document>"
    )

    with zipfile.ZipFile(out_docx, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("word/_rels/document.xml.rels", doc_rels)
        zf.writestr("word/styles.xml", styles_xml)
        zf.writestr("word/document.xml", document_xml)
        for _, arc_name, payload in media_entries:
            zf.writestr(f"word/{arc_name}", payload)

    # Validate XML inside the generated DOCX archive.
    with zipfile.ZipFile(out_docx, "r") as zf:
        for name in zf.namelist():
            if name.endswith((".xml", ".rels")):
                ET.fromstring(zf.read(name))


def main() -> None:
    for stem in ("storytelling_vi", "storytelling_en"):
        md_path = STORY_DIR / f"{stem}.md"
        blocks = parse_markdown_blocks(md_path.read_text(encoding="utf-8"))
        title = next((b["text"] for b in blocks if b["type"] == "h1"), stem)
        html_text = blocks_to_html(blocks, STORY_DIR, title)

        out_pdf = STORY_DIR / f"{stem}.pdf"
        out_docx = STORY_DIR / f"{stem}.docx"
        export_pdf(html_text, out_pdf)
        export_docx(blocks, STORY_DIR, out_docx)
        print(f"Exported {out_pdf} ({out_pdf.stat().st_size} bytes) and {out_docx} ({out_docx.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
