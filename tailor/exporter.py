"""
exporter.py — Write the tailored resume to .txt and .docx formats.
"""

from pathlib import Path
from datetime import datetime


def export_text(tailored: dict, output_path: str) -> str:
    """Write a clean plain-text version of the tailored resume."""
    lines = []

    if tailored.get("name"):
        lines += [tailored["name"], ""]
    if tailored.get("contact"):
        lines += [tailored["contact"], ""]

    if tailored.get("summary"):
        lines += ["PROFESSIONAL SUMMARY", "─" * 40, tailored["summary"], ""]

    if tailored.get("experience"):
        lines += ["EXPERIENCE", "─" * 40, tailored["experience"], ""]

    if tailored.get("skills"):
        lines += ["SKILLS", "─" * 40, tailored["skills"], ""]

    if tailored.get("education"):
        lines += ["EDUCATION", "─" * 40, tailored["education"], ""]

    if tailored.get("other"):
        lines += ["ADDITIONAL", "─" * 40, tailored["other"], ""]

    p = Path(output_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(lines), encoding="utf-8")
    return str(p)


def export_docx(tailored: dict, output_path: str) -> str:
    """Write a formatted .docx version of the tailored resume."""
    from docx import Document
    from docx.shared import Pt, RGBColor, Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    doc = Document()

    # Page margins — tighter for a resume
    for section in doc.sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    # ── Name ──────────────────────────────────────────────────────────────────
    if tailored.get("name"):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(tailored["name"])
        run.bold = True
        run.font.size = Pt(18)
        run.font.color.rgb = RGBColor(0x1A, 0x1A, 0x2E)

    # ── Contact ───────────────────────────────────────────────────────────────
    if tailored.get("contact"):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(tailored["contact"])
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

    # ── Helper to add a section heading ───────────────────────────────────────
    def add_heading(title: str):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run(title.upper())
        run.bold = True
        run.font.size = Pt(11)
        run.font.color.rgb = RGBColor(0x1A, 0x1A, 0x2E)
        # Underline via border (bottom border on paragraph)
        from docx.oxml.ns import qn
        from docx.oxml import OxmlElement
        pPr = p._p.get_or_add_pPr()
        pBdr = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "4")
        bottom.set(qn("w:space"), "1")
        bottom.set(qn("w:color"), "1A1A2E")
        pBdr.append(bottom)
        pPr.append(pBdr)

    def add_body(text: str):
        """Add body text, preserving newlines as separate paragraphs."""
        for line in text.splitlines():
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            # Detect bullet lines
            stripped = line.strip()
            if stripped.startswith(("•", "-", "*", "·")):
                p.style = doc.styles["List Bullet"] if "List Bullet" in [s.name for s in doc.styles] else p.style
                run = p.add_run(stripped.lstrip("•-*· "))
            else:
                run = p.add_run(line)
            run.font.size = Pt(10.5)

    # ── Sections ──────────────────────────────────────────────────────────────
    if tailored.get("summary"):
        add_heading("Professional Summary")
        add_body(tailored["summary"])

    if tailored.get("experience"):
        add_heading("Experience")
        add_body(tailored["experience"])

    if tailored.get("skills"):
        add_heading("Skills")
        add_body(tailored["skills"])

    if tailored.get("education"):
        add_heading("Education")
        add_body(tailored["education"])

    if tailored.get("other"):
        add_heading("Additional")
        add_body(tailored["other"])

    p = Path(output_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(p))
    return str(p)


def generate_output_name(jd_role: str = "") -> str:
    """Generate a timestamped output filename stem."""
    date = datetime.now().strftime("%Y%m%d_%H%M")
    role_slug = jd_role.lower().replace(" ", "_").replace("/", "_")[:30] if jd_role else "resume"
    return f"tailored_{role_slug}_{date}"