"""
Helpers statiques pour le frontend Streamlit.
Évite l'import circulaire avec le backend.

Contenu :
- CLINICAL_QUESTIONS_STATIC : questions de secours si l'API ne renvoie rien
- esc / block_text           : échappement HTML sûr pour le texte saisi / généré par le LLM
- format_report_html         : met en forme le rapport texte (titres, listes, Q/R, tableaux)
                               dans un HTML qui se replie proprement sur mobile
"""

import html
import re

CLINICAL_QUESTIONS_STATIC = [
    "Depuis combien de temps avez-vous ces symptômes ?",
    "Avez-vous de la fièvre ? Si oui, à quelle température ?",
    "Ressentez-vous une douleur thoracique ou des palpitations ?",
    "Avez-vous des difficultés à respirer ou un essoufflement ?",
    "Prenez-vous actuellement des médicaments ? Si oui, lesquels ?",
]


# ─── Échappement HTML ────────────────────────────────────────────────────────

def esc(value) -> str:
    """Échappe &, <, > et les guillemets (None -> chaîne vide)."""
    return html.escape("" if value is None else str(value), quote=True)


def block_text(value) -> str:
    """
    Échappe le texte et protège les lignes vides.

    Streamlit interprète le markdown : une ligne vide met fin à un bloc HTML, ce qui
    "sortait" la fin du texte de sa carte. On remplace donc chaque ligne vide par une
    ligne contenant un espace insécable (rendu identique avec white-space: pre-wrap).
    """
    s = esc(value).replace("\r\n", "\n").replace("\r", "\n")
    return re.sub(r"\n[ \t]*(?=\n)", "\n&nbsp;", s)


# ─── Mise en forme du rapport ────────────────────────────────────────────────

_SEP = re.compile(r"^\s*[=\-_*~#\u2500\u2501\u2550]{3,}\s*$")
_MD_H = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
_NUM_H = re.compile(r"^\s*(\d{1,2})[.)]\s+(\S.*)$")
_BULLET = re.compile(r"^\s*[-*\u2022\u25aa\u25e6\u00b7]\s+(\S.*)$")
_NUM_ITEM = re.compile(r"^\s*(\d{1,2})[.)]\s+(\S.*)$")
_QR = re.compile(r"^\s*([QR])\s?(\d{1,2})\s*[:.)\-]\s*(.*)$")
_KV = re.compile(r"^\s*([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ0-9 '’/()\-]{1,38}?)\s*:\s+(\S.*)$")
_TABLE_ROW = re.compile(r"^\s*\|.*\|\s*$")
_TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")
_BOLD_LINE = re.compile(r"^\s*\*\*(.+?)\*\*\s*:?\s*$")
_DISCLAIMER = re.compile(r"ne\s+remplace\s+pas|ne\s+constitue\s+pas", re.I)


def _no_lower(text: str, min_letters: int = 5) -> bool:
    letters = [c for c in text if c.isalpha()]
    return len(letters) >= min_letters and not any(c.islower() for c in letters)


def _inline(text: str) -> str:
    """Échappe puis applique **gras**, *italique* et `code`."""
    t = esc(text)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\*\w])\*(?!\s)(.+?)(?<!\s)\*(?![\*\w])", r"<em>\1</em>", t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    return t


def _split_row(line: str):
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    return cells


def parse_report(text: str):
    """Transforme le texte brut du rapport en liste de blocs typés."""
    lines = (text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    blocks = []
    i, n = 0, len(lines)
    para = []

    def flush_para():
        if para:
            blocks.append(("p", list(para)))
            para.clear()

    while i < n:
        raw = lines[i]
        line = raw.rstrip()

        if not line.strip():
            flush_para(); i += 1; continue
        if _SEP.match(line):
            flush_para(); i += 1; continue

        # Tableau markdown
        if _TABLE_ROW.match(line):
            flush_para()
            rows = []
            while i < n and _TABLE_ROW.match(lines[i].rstrip()):
                if not _TABLE_SEP.match(lines[i].rstrip()):
                    rows.append(_split_row(lines[i]))
                i += 1
            if rows:
                blocks.append(("table", rows))
            continue

        # Titres markdown
        m = _MD_H.match(line)
        if m:
            flush_para()
            level = len(m.group(1))
            blocks.append(("h1" if level == 1 and not blocks else ("h2" if level <= 2 else "h3"), m.group(2)))
            i += 1; continue

        # Titre en gras seul sur sa ligne
        m = _BOLD_LINE.match(line)
        if m:
            flush_para(); blocks.append(("h3", m.group(1))); i += 1; continue

        # Titre numéroté : "1. CAS INITIAL" ou "1. Cas initial" suivi d'un soulignement
        m = _NUM_H.match(line)
        if m:
            nxt = lines[i + 1].rstrip() if i + 1 < n else ""
            if _no_lower(m.group(2), 3) or _SEP.match(nxt):
                flush_para()
                blocks.append(("h2", f"{m.group(1)}. {m.group(2).strip()}"))
                i += 1; continue

        # Titre en MAJUSCULES
        stripped = line.strip().rstrip(":")
        if _no_lower(stripped) and len(stripped) <= 80 and not _KV.match(line) and not _QR.match(line):
            flush_para()
            kind = "h1" if not blocks else "h3"
            blocks.append((kind, stripped)); i += 1; continue

        # Avertissement légal -> bloc "note"
        if _DISCLAIMER.search(line) and len(line) < 400:
            flush_para()
            blocks.append(("note", re.sub(r"^\s*(AVERTISSEMENT(\s+L[ÉE]GAL)?)\s*:\s*", "", line.strip(), flags=re.I)))
            i += 1; continue

        # Q/R
        m = _QR.match(line)
        if m:
            flush_para()
            blocks.append(("qr", (m.group(1), m.group(2), m.group(3).strip())))
            i += 1; continue

        # Listes
        m = _BULLET.match(line)
        if m:
            flush_para()
            items = []
            while i < n and _BULLET.match(lines[i].rstrip()):
                items.append(_BULLET.match(lines[i].rstrip()).group(1))
                i += 1
            blocks.append(("ul", items)); continue
        m = _NUM_ITEM.match(line)
        if m:
            flush_para()
            items = []
            while i < n and _NUM_ITEM.match(lines[i].rstrip()):
                items.append(_NUM_ITEM.match(lines[i].rstrip()).group(2))
                i += 1
            blocks.append(("ol", items)); continue

        # Clé : valeur
        m = _KV.match(line)
        if m and not para:
            flush_para()
            blocks.append(("kv", (m.group(1).strip(), m.group(2).strip())))
            i += 1; continue

        para.append(line.strip())
        i += 1

    flush_para()
    return blocks


def format_report_html(text: str) -> str:
    """Rapport -> HTML compact (aucune ligne vide, donc sûr dans st.markdown)."""
    out = []
    blocks = parse_report(text)
    k = 0
    while k < len(blocks):
        kind, data = blocks[k]
        if kind == "h1":
            out.append(f'<div class="rp-title">{_inline(data)}</div>')
        elif kind == "h2":
            out.append(f'<div class="rp-h2">{_inline(data)}</div>')
        elif kind == "h3":
            out.append(f'<div class="rp-h3">{_inline(data)}</div>')
        elif kind == "p":
            body = "<br>".join(_inline(x) for x in data)
            out.append(f'<p class="rp-p">{body}</p>')
        elif kind == "note":
            out.append(f'<p class="rp-p rp-note">{_inline(data)}</p>')
        elif kind == "kv":
            rows = [data]
            while k + 1 < len(blocks) and blocks[k + 1][0] == "kv":
                k += 1; rows.append(blocks[k][1])
            out.append('<div class="rp-kv">' + "".join(
                f'<div class="rp-kv-row"><span class="rp-k">{_inline(a)}</span><span class="rp-v">{_inline(b)}</span></div>'
                for a, b in rows) + "</div>")
        elif kind == "qr":
            qr_html = []
            while k < len(blocks) and blocks[k][0] == "qr":
                letter, num, txt = blocks[k][1]
                if letter == "Q":
                    qr_html.append(f'<div class="rp-q"><span class="rp-chip">Q{esc(num)}</span>{_inline(txt)}</div>')
                else:
                    qr_html.append(f'<div class="rp-a"><span class="rp-chip rp-chip-a">R{esc(num)}</span>{_inline(txt)}</div>')
                k += 1
            k -= 1
            out.append('<div class="rp-qr">' + "".join(qr_html) + "</div>")
        elif kind in ("ul", "ol"):
            tag = kind
            out.append(f'<{tag} class="rp-list">' + "".join(f"<li>{_inline(x)}</li>" for x in data) + f"</{tag}>")
        elif kind == "table":
            head, body = data[0], data[1:]
            thead = "<tr>" + "".join(f"<th>{_inline(c)}</th>" for c in head) + "</tr>"
            tbody = "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>" for r in body)
            out.append(f'<div class="rp-table-wrap"><table class="rp-table"><thead>{thead}</thead><tbody>{tbody}</tbody></table></div>')
        k += 1
    return "".join(out)
