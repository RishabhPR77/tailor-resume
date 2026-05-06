"""
parser.py — Extract raw text from PDF, DOCX, .txt, or a URL.
"""

import re
import requests
from pathlib import Path
from bs4 import BeautifulSoup


def parse_resume(path: str) -> str:
    """Extract text from a PDF or DOCX resume file."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Resume file not found: {path}")

    suffix = p.suffix.lower()

    if suffix == ".pdf":
        return _parse_pdf(p)
    elif suffix in (".docx", ".doc"):
        return _parse_docx(p)
    elif suffix == ".txt":
        return p.read_text(encoding="utf-8")
    else:
        raise ValueError(f"Unsupported resume format: {suffix}. Use PDF, DOCX, or TXT.")


def parse_jd(source: str) -> str:
    """
    Parse a job description from:
      - A file path (.txt / .pdf / .docx)
      - A URL
      - A raw string (passed directly)
    """
    # URL
    if source.startswith("http://") or source.startswith("https://"):
        return _fetch_url(source)

    # File path
    p = Path(source)
    if p.exists():
        suffix = p.suffix.lower()
        if suffix == ".pdf":
            return _parse_pdf(p)
        elif suffix in (".docx", ".doc"):
            return _parse_docx(p)
        else:
            return p.read_text(encoding="utf-8")

    # Raw text passed directly
    if len(source) > 50:
        return source

    raise ValueError(
        "JD source not recognised. Pass a file path, URL, or paste the text directly."
    )


# ── Private helpers ──────────────────────────────────────────────────────────

def _parse_pdf(path: Path) -> str:
    import pdfplumber

    text_parts = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            t = page.extract_text()
            if t:
                text_parts.append(t)
    raw = "\n".join(text_parts)
    return _clean(raw)


def _parse_docx(path: Path) -> str:
    from docx import Document

    doc = Document(str(path))
    lines = []
    for para in doc.paragraphs:
        if para.text.strip():
            lines.append(para.text.strip())
    # Also grab text from tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    lines.append(cell.text.strip())
    return _clean("\n".join(lines))


def _fetch_url(url: str) -> str:
    headers = {"User-Agent": "Mozilla/5.0 (compatible; ResumeBot/1.0)"}
    try:
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as e:
        raise RuntimeError(f"Failed to fetch URL: {e}")

    soup = BeautifulSoup(resp.text, "html.parser")
    # Remove boilerplate tags
    for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
        tag.decompose()

    text = soup.get_text(separator="\n")
    return _clean(text)


def _clean(text: str) -> str:
    # Collapse 3+ blank lines into 2
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Strip trailing spaces on each line
    lines = [ln.rstrip() for ln in text.splitlines()]
    return "\n".join(lines).strip()