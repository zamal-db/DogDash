import os
import re
import uuid
from typing import Dict

from docx import Document
from docx.text.paragraph import Paragraph
from docx.text.run import Run
from docx.shared import RGBColor

try:
    import fitz
    HAS_PYMUPDF = True
except ImportError:
    HAS_PYMUPDF = False

RED = RGBColor(0xFF, 0x00, 0x00)


def load_text(filepath: str) -> str:
    ext = os.path.splitext(filepath)[1].lower()
    if ext == ".docx":
        return _docx_text(filepath)
    if ext == ".pdf":
        if not HAS_PYMUPDF:
            raise ImportError("PyMuPDF required for PDF support: pip install PyMuPDF")
        return _pdf_text(filepath)
    raise ValueError(f"Unsupported format: {ext}")


def save_anonymized(filepath: str, replacement_map: Dict[str, str]) -> str:
    ext = os.path.splitext(filepath)[1].lower()
    tag = uuid.uuid4().hex[:8]
    base = os.path.splitext(filepath)[0]
    if ext == ".docx":
        return _save_docx(filepath, replacement_map, base, tag)
    if ext == ".pdf" and HAS_PYMUPDF:
        return _save_pdf(filepath, replacement_map, base, tag)
    raise ValueError(f"Unsupported format: {ext}")


def _docx_text(filepath: str) -> str:
    doc = Document(filepath)
    parts = [p.text for p in doc.paragraphs]
    parts += [cell.text for tbl in doc.tables for row in tbl.rows for cell in row.cells]
    return "\n".join(parts)


def _pdf_text(filepath: str) -> str:
    doc = fitz.open(filepath)
    text = "\n".join(page.get_text() for page in doc)
    doc.close()
    return text


def _build_pattern(replacement_map: Dict[str, str]) -> re.Pattern:
    keys = sorted((k for k in replacement_map if k), key=len, reverse=True)
    if not keys:
        return re.compile(r"$^")
    alt = "|".join(re.escape(k) for k in keys)
    return re.compile(rf"(?iu)\b({alt})\b(['\u2019]s|s['\u2019])?")


def _preserve_case(src: str, repl: str) -> str:
    if src.isupper():
        return repl.upper()
    if src.istitle():
        return repl.title()
    if src.islower():
        return repl.lower()
    return repl


def _copy_run_fmt(dst: Run, src: Run):
    try:
        dst.style = src.style
    except Exception:
        pass
    dst.bold = src.bold
    dst.italic = src.italic
    dst.underline = src.underline
    dst.font.name = src.font.name
    dst.font.size = src.font.size
    try:
        dst.font.highlight_color = src.font.highlight_color
    except Exception:
        pass


def _rewrite_para(para: Paragraph, pattern: re.Pattern, lookup: Dict[str, str]):
    runs = list(para.runs)
    if not runs:
        return
    full = "".join(r.text or "" for r in runs)
    if not full:
        return
    matches = list(pattern.finditer(full))
    if not matches:
        return

    run_bounds = []
    pos = 0
    for idx, r in enumerate(runs):
        txt = r.text or ""
        run_bounds.append((idx, pos, pos + len(txt)))
        pos += len(txt)

    def pos_to_run(i):
        for ridx, start, end in run_bounds:
            if start <= i < end:
                return ridx
        return run_bounds[-1][0]

    segs = []
    cursor = 0
    for m in matches:
        s, e = m.span(1)
        possessive = m.group(2) or ""
        src_text = full[s:e]
        repl_text = _preserve_case(src_text, lookup.get(src_text.lower(), src_text)) + possessive
        if s > cursor:
            segs.append((full[cursor:s], False, runs[pos_to_run(cursor)]))
        segs.append((repl_text, True, runs[pos_to_run(s)]))
        cursor = m.end(0)
    if cursor < len(full):
        segs.append((full[cursor:], False, runs[pos_to_run(cursor)]))

    p = para._element
    for child in list(p):
        p.remove(child)
    for text, is_rep, ref in segs:
        if not text:
            continue
        run = para.add_run(text)
        _copy_run_fmt(run, ref)
        if is_rep:
            run.font.color.rgb = RED


def _apply_to_cell(cell, pattern, lookup):
    for para in cell.paragraphs:
        _rewrite_para(para, pattern, lookup)


def _apply_to_table(table, pattern, lookup):
    for row in table.rows:
        for cell in row.cells:
            _apply_to_cell(cell, pattern, lookup)


def _apply_to_hf(hf, pattern, lookup):
    for para in hf.paragraphs:
        _rewrite_para(para, pattern, lookup)
    for tbl in hf.tables:
        _apply_to_table(tbl, pattern, lookup)


def _save_docx(filepath, replacement_map, base, tag):
    doc = Document(filepath)
    pattern = _build_pattern(replacement_map)
    lookup = {k.lower(): v for k, v in replacement_map.items()}

    for para in doc.paragraphs:
        _rewrite_para(para, pattern, lookup)
    for tbl in doc.tables:
        _apply_to_table(tbl, pattern, lookup)
    for section in doc.sections:
        _apply_to_hf(section.header, pattern, lookup)
        _apply_to_hf(section.footer, pattern, lookup)

    out = f"{base}_anonymized_{tag}.docx"
    doc.save(out)
    return out


def _save_pdf(filepath, replacement_map, base, tag):
    doc = fitz.open(filepath)
    sorted_keys = sorted(replacement_map.keys(), key=len, reverse=True)

    for page in doc:
        for old_text in sorted_keys:
            new_text = replacement_map[old_text]
            areas = page.search_for(old_text)
            for area in areas:
                page.add_redact_annot(area, text=new_text, fontsize=0)
        page.apply_redactions()

    out = f"{base}_anonymized_{tag}.pdf"
    doc.save(out)
    doc.close()
    return out
