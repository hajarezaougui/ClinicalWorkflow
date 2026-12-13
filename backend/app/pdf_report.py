"""
Génération du rapport PDF (ReportLab) — mise en page professionnelle.

Remplace l'ancien rendu « un Paragraph par ligne » qui :
  - cassait sur les caractères < > & (balisage ReportLab invalide),
  - perdait la structure (titres, listes, Q/R, tableaux),
  - n'avait ni en-tête, ni pied de page, ni numérotation,
  - pouvait couper ou faire déborder le contenu.

Principes :
  - toutes les zones de texte sont des Paragraph (retour à la ligne automatique, coupure des mots trop longs),
  - les blocs longs peuvent se répartir sur plusieurs pages (aucun bloc « insécable » plus grand qu'une page),
  - polices standard (Helvetica) -> aucune dépendance système ; les caractères non supportés sont remplacés,
  - repli automatique (mode simplifié) si la mise en page riche échoue : le PDF est toujours produit.

Aucune dépendance au reste du backend : (texte du rapport + métadonnées) -> bytes PDF.
"""
from __future__ import annotations

import io
import logging
import re
import unicodedata
from datetime import datetime, timezone
from typing import Optional
from xml.sax.saxutils import escape as _xml_escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas as _canvas
from reportlab.platypus import (
    BaseDocTemplate, Frame, HRFlowable, KeepTogether, ListFlowable, ListItem,
    PageTemplate, Paragraph, Spacer, Table, TableStyle,
)

logger = logging.getLogger(__name__)

# ─── Palette (identique à l'interface web) ───────────────────────────────────
PRIMARY = colors.HexColor("#1d4ed8")
INK = colors.HexColor("#0f172a")
TEXT = colors.HexColor("#1e293b")
SLATE = colors.HexColor("#475569")
MUTED = colors.HexColor("#94a3b8")
BORDER = colors.HexColor("#e2e8f0")
SOFT = colors.HexColor("#f8fafc")
BLUE_SOFT = colors.HexColor("#eff6ff")
BLUE_DARK = colors.HexColor("#1e3a8a")
AMBER_BG = colors.HexColor("#fffbeb")
AMBER_BORDER = colors.HexColor("#fde68a")
AMBER_TEXT = colors.HexColor("#92400e")
GREEN = colors.HexColor("#16a34a")

PAGE_W, PAGE_H = A4
MARGIN_X = 18 * mm
MARGIN_TOP = 26 * mm
MARGIN_BOTTOM = 22 * mm
CONTENT_W = PAGE_W - 2 * MARGIN_X

FONT = "Helvetica"
FONT_B = "Helvetica-Bold"
FONT_I = "Helvetica-Oblique"

# ─── Nettoyage du texte (polices standard = WinAnsi / cp1252) ────────────────
_REPLACE = {
    "→": "->", "←": "<-", "↔": "<->", "⇒": "=>", "≥": ">=", "≤": "<=", "≈": "~", "≠": "!=",
    "✓": "[OK]", "✔": "[OK]", "✅": "[OK]", "☑": "[OK]", "❌": "[X]", "✗": "[X]", "✘": "[X]",
    "⚠": "[!]", "⚠️": "[!]", "⚕": "", "‑": "-", "‐": "-", "−": "-", "\u2009": " ", "\u202f": " ",
    "\u200b": "", "\ufeff": "", "\u2028": "\n", "\u2029": "\n", "\t": "    ",
}


def clean_text(text: str) -> str:
    """Remplace / supprime les caractères que Helvetica (WinAnsi) ne sait pas afficher."""
    if text is None:
        return ""
    text = unicodedata.normalize("NFC", str(text)).replace("\r\n", "\n").replace("\r", "\n")
    out = []
    for ch in text:
        if ch in _REPLACE:
            out.append(_REPLACE[ch]); continue
        if ch == "\n":
            out.append(ch); continue
        try:
            ch.encode("cp1252")
            if unicodedata.category(ch) == "Cc":
                continue
            out.append(ch)
        except UnicodeEncodeError:
            cat = unicodedata.category(ch)
            if cat.startswith(("S", "C")) or ord(ch) > 0xFFFF:   # symboles, emoji, contrôles
                continue
            base = unicodedata.normalize("NFKD", ch).encode("ascii", "ignore").decode()
            out.append(base or "?")
    return "".join(out)


def _inline(text: str) -> str:
    """Texte brut -> balisage Paragraph sûr (échappement + **gras** / *italique* / `code`)."""
    t = _xml_escape(clean_text(text))
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\*\w])\*(?!\s)(.+?)(?<!\s)\*(?![\*\w])", r"<i>\1</i>", t)
    t = re.sub(r"`([^`]+)`", r'<font face="Courier">\1</font>', t)
    return t


# ─── Analyse du texte du rapport (même logique que l'interface web) ──────────
_SEP = re.compile(r"^\s*[=\-_*~#\u2500\u2501\u2550]{3,}\s*$")
_MD_H = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
_NUM_H = re.compile(r"^\s*(\d{1,2})[.)]\s+(\S.*)$")
_BULLET = re.compile(r"^\s*[-*\u2022\u25aa\u25e6\u00b7]\s+(\S.*)$")
_QR = re.compile(r"^\s*([QR])\s?(\d{1,2})\s*[:.)\-]\s*(.*)$")
_KV = re.compile(r"^\s*([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ0-9 '’/()\-]{1,38}?)\s*:\s+(\S.*)$")
_TABLE_ROW = re.compile(r"^\s*\|.*\|\s*$")
_TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")
_BOLD_LINE = re.compile(r"^\s*\*\*(.+?)\*\*\s*:?\s*$")
_DISCLAIMER = re.compile(r"ne\s+remplace\s+pas|ne\s+constitue\s+pas", re.I)
_META_LINE = re.compile(r"^\s*(DATE|R[ÉE]F[ÉE]RENCE|REFERENCE)\s*:", re.I)
_TITLE_LINE = re.compile(r"^[#*\s]*RAPPORT\b", re.I)

LEGAL_DEFAULT = "Ce système ne remplace pas une consultation médicale."


def _no_lower(text: str, min_letters: int = 5) -> bool:
    letters = [c for c in text if c.isalpha()]
    return len(letters) >= min_letters and not any(c.islower() for c in letters)


def parse_report(text: str):
    lines = (text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    blocks: list = []
    para: list = []
    i, n = 0, len(lines)

    def flush():
        if para:
            blocks.append(("p", list(para)))
            para.clear()

    while i < n:
        line = lines[i].rstrip()
        if not line.strip() or _SEP.match(line):
            flush(); i += 1; continue

        if _TABLE_ROW.match(line):
            flush()
            rows = []
            while i < n and _TABLE_ROW.match(lines[i].rstrip()):
                if not _TABLE_SEP.match(lines[i].rstrip()):
                    rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            if rows:
                blocks.append(("table", rows))
            continue

        m = _MD_H.match(line)
        if m:
            flush()
            lvl = len(m.group(1))
            blocks.append(("h1" if lvl == 1 and not blocks else ("h2" if lvl <= 2 else "h3"), m.group(2)))
            i += 1; continue

        m = _BOLD_LINE.match(line)
        if m:
            flush(); blocks.append(("h3", m.group(1))); i += 1; continue

        m = _NUM_H.match(line)
        if m:
            nxt = lines[i + 1].rstrip() if i + 1 < n else ""
            if _no_lower(m.group(2), 3) or _SEP.match(nxt):
                flush(); blocks.append(("h2", f"{m.group(1)}. {m.group(2).strip()}")); i += 1; continue

        stripped = line.strip().rstrip(":")
        if _no_lower(stripped) and len(stripped) <= 80 and not _KV.match(line) and not _QR.match(line):
            flush(); blocks.append(("h1" if not blocks else "h3", stripped)); i += 1; continue

        if _DISCLAIMER.search(line) and len(line) < 400:
            flush()
            blocks.append(("note", re.sub(r"^\s*(AVERTISSEMENT(\s+L[ÉE]GAL)?)\s*:\s*", "", line.strip(), flags=re.I)))
            i += 1; continue

        m = _QR.match(line)
        if m:
            flush(); blocks.append(("qr", (m.group(1), m.group(2), m.group(3).strip()))); i += 1; continue

        m = _BULLET.match(line)
        if m:
            flush(); items = []
            while i < n and _BULLET.match(lines[i].rstrip()):
                items.append(_BULLET.match(lines[i].rstrip()).group(1)); i += 1
            blocks.append(("ul", items)); continue

        m = _NUM_H.match(line)  # liste numérotée (texte en minuscules)
        if m:
            flush(); items = []
            while i < n and _NUM_H.match(lines[i].rstrip()):
                items.append(_NUM_H.match(lines[i].rstrip()).group(2)); i += 1
            blocks.append(("ol", items)); continue

        m = _KV.match(line)
        if m and not para:
            flush(); blocks.append(("kv", (m.group(1).strip(), m.group(2).strip()))); i += 1; continue

        para.append(line.strip()); i += 1

    flush()
    return blocks


# ─── Styles ──────────────────────────────────────────────────────────────────
def _styles():
    base = dict(fontName=FONT, textColor=TEXT, alignment=TA_LEFT, splitLongWords=1)
    return {
        "body": ParagraphStyle("body", fontSize=9.6, leading=14.2, spaceAfter=5, **base),
        "h2": ParagraphStyle("h2", fontName=FONT_B, fontSize=11.5, leading=15, textColor=PRIMARY,
                             spaceBefore=14, spaceAfter=3, keepWithNext=1, splitLongWords=1),
        "h3": ParagraphStyle("h3", fontName=FONT_B, fontSize=8.4, leading=11, textColor=SLATE,
                             spaceBefore=8, spaceAfter=3, keepWithNext=1, splitLongWords=1),
        "q": ParagraphStyle("q", fontName=FONT_B, fontSize=9.6, leading=13.5, textColor=INK,
                            spaceBefore=6, spaceAfter=3, keepWithNext=1, splitLongWords=1),
        "a": ParagraphStyle("a", fontName=FONT, fontSize=9.4, leading=13.5, textColor=BLUE_DARK,
                            backColor=BLUE_SOFT, borderColor=colors.HexColor("#bfdbfe"), borderWidth=0.5,
                            borderPadding=(5, 7, 5, 7), borderRadius=3, leftIndent=8, rightIndent=8,
                            spaceBefore=2, spaceAfter=9, splitLongWords=1),
        "note": ParagraphStyle("note", fontName=FONT, fontSize=8.8, leading=12.5, textColor=AMBER_TEXT,
                               backColor=AMBER_BG, borderColor=AMBER_BORDER, borderWidth=0.6,
                               borderPadding=(6, 8, 6, 8), borderRadius=3, leftIndent=8, rightIndent=8,
                               spaceBefore=8, spaceAfter=10, splitLongWords=1),
        "li": ParagraphStyle("li", fontSize=9.6, leading=14, spaceAfter=2, **base),
        "cell": ParagraphStyle("cell", fontSize=8.8, leading=12, spaceAfter=0, **base),
        "cell_h": ParagraphStyle("cell_h", fontName=FONT_B, fontSize=8.4, leading=11, textColor=SLATE, splitLongWords=1),
        "kv_k": ParagraphStyle("kv_k", fontName=FONT_B, fontSize=7.8, leading=11, textColor=SLATE, splitLongWords=1),
        "kv_v": ParagraphStyle("kv_v", fontSize=9.4, leading=13.2, spaceAfter=0, **base),
        "meta_k": ParagraphStyle("meta_k", fontName=FONT_B, fontSize=7, leading=9, textColor=MUTED, splitLongWords=1),
        "meta_v": ParagraphStyle("meta_v", fontName=FONT_B, fontSize=9.4, leading=12.5, textColor=INK, splitLongWords=1),
        "title": ParagraphStyle("title", fontName=FONT_B, fontSize=17, leading=21, textColor=colors.white, splitLongWords=1),
        "subtitle": ParagraphStyle("subtitle", fontName=FONT, fontSize=9, leading=12, textColor=colors.HexColor("#dbeafe"), splitLongWords=1),
    }


# ─── Construction des blocs ──────────────────────────────────────────────────
def _kv_table(rows, st):
    data = [[Paragraph(_inline(k).upper(), st["kv_k"]), Paragraph(_inline(v), st["kv_v"])] for k, v in rows]
    t = Table(data, colWidths=[40 * mm, CONTENT_W - 40 * mm])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -2), 0.4, BORDER),
        ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
        ("BACKGROUND", (0, 0), (0, -1), SOFT),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    return t


def _data_table(rows, st):
    ncols = max(len(r) for r in rows)
    rows = [r + [""] * (ncols - len(r)) for r in rows]
    weights = []
    for c in range(ncols):
        longest = max(len(clean_text(r[c])) for r in rows)
        weights.append(min(max(longest, 8), 40))
    total = float(sum(weights))
    widths = [max(CONTENT_W * w / total, 16 * mm) for w in weights]
    scale = CONTENT_W / sum(widths)
    widths = [w * scale for w in widths]
    data = []
    for ri, r in enumerate(rows):
        data.append([Paragraph(_inline(c), st["cell_h"] if ri == 0 else st["cell"]) for c in r])
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 0), (-1, 0), SOFT),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, BORDER),
        ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#fbfdff")]),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def _build_story(blocks, st, rich_tables=True):
    story = []
    has_note = False
    k = 0
    while k < len(blocks):
        kind, data = blocks[k]
        if kind == "h1":
            story.append(Paragraph(_inline(data), st["h2"]))
        elif kind == "h2":
            story.append(Paragraph(_inline(data), st["h2"]))
            story.append(HRFlowable(width="100%", thickness=0.6, color=BORDER, spaceBefore=0, spaceAfter=5))
        elif kind == "h3":
            story.append(Paragraph(_inline(data).upper() if "<" not in _inline(data) else _inline(data), st["h3"]))
        elif kind == "p":
            story.append(Paragraph("<br/>".join(_inline(x) for x in data), st["body"]))
        elif kind == "note":
            has_note = True
            story.append(Paragraph(_inline(data), st["note"]))
        elif kind == "kv":
            rows = [data]
            while k + 1 < len(blocks) and blocks[k + 1][0] == "kv":
                k += 1; rows.append(blocks[k][1])
            long_rows = any(len(v) > 600 for _, v in rows)
            if rich_tables and not long_rows:
                story.append(_kv_table(rows, st)); story.append(Spacer(1, 7))
            else:
                for a, b in rows:
                    story.append(Paragraph(f"<b>{_inline(a)} :</b> {_inline(b)}", st["body"]))
        elif kind == "qr":
            while k < len(blocks) and blocks[k][0] == "qr":
                letter, num, txt = blocks[k][1]
                if letter == "Q":
                    story.append(Paragraph(f"Q{_xml_escape(num)} &nbsp;|&nbsp; {_inline(txt)}", st["q"]))
                else:
                    story.append(Paragraph(f"<b>R{_xml_escape(num)}</b> &nbsp; {_inline(txt)}", st["a"]))
                k += 1
            k -= 1
        elif kind in ("ul", "ol"):
            items = [ListItem(Paragraph(_inline(x), st["li"]), leftIndent=14) for x in data]
            story.append(ListFlowable(items, bulletType="bullet" if kind == "ul" else "1",
                                      start="•" if kind == "ul" else 1, bulletFontName=FONT_B,
                                      bulletColor=PRIMARY, bulletFontSize=9, leftIndent=14, spaceAfter=6))
        elif kind == "table":
            if rich_tables:
                story.append(_data_table(data, st)); story.append(Spacer(1, 8))
            else:
                for r in data:
                    story.append(Paragraph(" | ".join(_inline(c) for c in r), st["body"]))
        k += 1
    return story, has_note


# ─── Page : en-tête / pied de page / « Page X / Y » ──────────────────────────
class _NumberedCanvas(_canvas.Canvas):
    def __init__(self, *args, **kwargs):
        self._footer_ctx = kwargs.pop("footer_ctx", {})
        super().__init__(*args, **kwargs)
        self._saved_pages = []

    def showPage(self):
        self._saved_pages.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._saved_pages)
        for state in self._saved_pages:
            self.__dict__.update(state)
            self._draw_chrome(total)
            super().showPage()
        super().save()

    def _draw_chrome(self, total):
        ctx = self._footer_ctx
        self.saveState()
        # En-tête : logo + nom + référence
        y = PAGE_H - 14 * mm
        self.setFillColor(PRIMARY)
        self.roundRect(MARGIN_X, y - 2 * mm, 7 * mm, 7 * mm, 1.6 * mm, stroke=0, fill=1)
        self.setFillColor(colors.white)                       # croix médicale
        cx, cy = MARGIN_X + 3.5 * mm, y + 1.5 * mm
        self.rect(cx - 0.55 * mm, cy - 2 * mm, 1.1 * mm, 4 * mm, stroke=0, fill=1)
        self.rect(cx - 2 * mm, cy - 0.55 * mm, 4 * mm, 1.1 * mm, stroke=0, fill=1)
        self.setFillColor(INK); self.setFont(FONT_B, 10)
        self.drawString(MARGIN_X + 9.5 * mm, y + 1.6 * mm, "ClinicalFlow")
        self.setFillColor(MUTED); self.setFont(FONT, 7.5)
        self.drawString(MARGIN_X + 9.5 * mm, y - 1.4 * mm, clean_text("Orientation clinique simulée"))
        self.setFillColor(SLATE); self.setFont(FONT, 7.5)
        self.drawRightString(PAGE_W - MARGIN_X, y + 1.6 * mm, clean_text(ctx.get("ref_short", "")))
        self.setStrokeColor(BORDER); self.setLineWidth(0.6)
        self.line(MARGIN_X, PAGE_H - 19.5 * mm, PAGE_W - MARGIN_X, PAGE_H - 19.5 * mm)
        # Pied de page
        self.line(MARGIN_X, 15 * mm, PAGE_W - MARGIN_X, 15 * mm)
        self.setFillColor(MUTED); self.setFont(FONT, 7.2)
        self.drawString(MARGIN_X, 10.5 * mm, clean_text("Document académique - ne constitue pas un avis médical."))
        self.setFillColor(SLATE); self.setFont(FONT_B, 7.5)
        self.drawRightString(PAGE_W - MARGIN_X, 10.5 * mm, f"Page {self._pageNumber} / {total}")
        self.restoreState()


def _fmt_date(value: Optional[str]) -> str:
    if value:
        try:
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc).strftime("%d/%m/%Y à %H:%M UTC")
        except ValueError:
            pass
    return datetime.now(timezone.utc).strftime("%d/%m/%Y à %H:%M UTC")


def _header_story(st, thread_id, patient_name, date_txt, validated):
    title = Table(
        [[Paragraph(clean_text("RAPPORT D'ORIENTATION CLINIQUE SIMULÉE"), st["title"])],
         [Paragraph(clean_text("Système académique · Usage éducatif uniquement"), st["subtitle"])]],
        colWidths=[CONTENT_W])
    title.setStyle(TableStyle([
        ("ROUNDEDCORNERS", [5, 5, 5, 5]),
        ("BACKGROUND", (0, 0), (-1, -1), PRIMARY),
        ("LEFTPADDING", (0, 0), (-1, -1), 14), ("RIGHTPADDING", (0, 0), (-1, -1), 14),
        ("TOPPADDING", (0, 0), (0, 0), 14), ("BOTTOMPADDING", (0, 0), (0, 0), 2),
        ("TOPPADDING", (0, 1), (0, 1), 0), ("BOTTOMPADDING", (0, 1), (0, 1), 13),
    ]))

    def cell(label, value):
        return [Paragraph(clean_text(label).upper(), st["meta_k"]), Spacer(1, 2),
                Paragraph(_inline(value) if value else "-", st["meta_v"])]

    status = "Validé par le médecin" if validated else "En attente de validation"
    meta = Table(
        [[cell("Patient", patient_name or "Anonyme"), cell("Date de génération", date_txt)],
         [cell("Référence", thread_id), cell("Statut", status)]],
        colWidths=[CONTENT_W * 0.5, CONTENT_W * 0.5])
    meta.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.6, BORDER), ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("BACKGROUND", (0, 0), (-1, -1), SOFT), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]))
    return [title, Spacer(1, 8), meta, Spacer(1, 6)]


def _strip_redundant_header(blocks):
    """Retire du corps le titre / DATE / RÉFÉRENCE déjà présentés dans le bandeau d'en-tête."""
    out, head_zone = [], True
    for idx, (kind, data) in enumerate(blocks):
        if head_zone and idx < 6:
            if kind in ("h1", "h2", "h3") and _TITLE_LINE.match(str(data)):
                continue
            if kind == "kv" and _META_LINE.match(f"{data[0]} :"):
                continue
            if kind == "p" and all(_TITLE_LINE.match(x) or "usage" in x.lower() for x in data) and idx < 3:
                continue
        else:
            head_zone = False
        out.append((kind, data))
    return out


# ─── API publique ────────────────────────────────────────────────────────────
def _make_pdf(report_text, thread_id, patient_name, created_at, validated, rich):
    st = _styles()
    blocks = _strip_redundant_header(parse_report(report_text))
    story, has_note = _build_story(blocks, st, rich_tables=rich)
    if not has_note:
        story.append(Paragraph(_inline(LEGAL_DEFAULT), st["note"]))
    body = _header_story(st, thread_id, patient_name, _fmt_date(created_at), validated) + story

    buf = io.BytesIO()
    ref_short = f"Réf. {str(thread_id)[:8]}" if thread_id else ""
    doc = BaseDocTemplate(
        buf, pagesize=A4, leftMargin=MARGIN_X, rightMargin=MARGIN_X, topMargin=MARGIN_TOP, bottomMargin=MARGIN_BOTTOM,
        title=clean_text("Rapport d'orientation clinique simulée"), author="ClinicalFlow",
        subject=clean_text(f"Consultation {thread_id}"), creator="ClinicalFlow",
    )
    frame = Frame(MARGIN_X, MARGIN_BOTTOM, CONTENT_W, PAGE_H - MARGIN_TOP - MARGIN_BOTTOM,
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0, id="body")
    doc.addPageTemplates([PageTemplate(id="main", frames=[frame])])
    doc.build(body, canvasmaker=lambda *a, **k: _NumberedCanvas(*a, footer_ctx={"ref_short": ref_short}, **k))
    return buf.getvalue()


def _plain_pdf(report_text, thread_id):
    """Dernier recours : PDF minimal mais toujours valide (texte échappé, retour à la ligne automatique)."""
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=MARGIN_X, rightMargin=MARGIN_X, topMargin=18 * mm, bottomMargin=18 * mm)
    body = getSampleStyleSheet()["Normal"]
    story = [Paragraph(_xml_escape(clean_text(line)) or "&nbsp;", body) for line in (report_text or "").split("\n")]
    doc.build(story or [Spacer(1, 1)])
    return buf.getvalue()


def build_report_pdf(report_text: str, *, thread_id: str = "", patient_name: Optional[str] = None,
                     created_at: Optional[str] = None, validated: bool = False) -> bytes:
    """Retourne le PDF (bytes). Ne lève pas d'exception de mise en page : 3 niveaux de repli."""
    for rich in (True, False):
        try:
            return _make_pdf(report_text, thread_id, patient_name, created_at, validated, rich)
        except Exception as exc:  # noqa: BLE001 — on doit toujours produire un PDF
            logger.warning("[PDF] mise en page %s échouée (%s)", "riche" if rich else "simplifiée", exc)
    return _plain_pdf(report_text, thread_id)
