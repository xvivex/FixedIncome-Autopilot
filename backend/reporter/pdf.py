"""
PDF Report Builder - uses ReportLab (more reliable than WeasyPrint)
"""
from pathlib import Path


def build_pdf_report(md_path: Path, pdf_path: Path):
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable

        md_text = md_path.read_text(encoding="utf-8")
        doc = SimpleDocTemplate(str(pdf_path), pagesize=A4,
            leftMargin=20*mm, rightMargin=20*mm,
            topMargin=20*mm, bottomMargin=20*mm)

        styles = getSampleStyleSheet()
        h1 = ParagraphStyle("h1", parent=styles["Heading1"], fontSize=16,
                            textColor=colors.HexColor("#0a1628"), spaceAfter=8)
        h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=12,
                            textColor=colors.HexColor("#1a56db"), spaceBefore=12, spaceAfter=4)
        body = ParagraphStyle("body", parent=styles["Normal"], fontSize=10, leading=15, spaceAfter=6)
        meta = ParagraphStyle("meta", parent=styles["Normal"], fontSize=8,
                              textColor=colors.grey, spaceAfter=4)

        story = []
        for line in md_text.split("\n"):
            line = line.strip()
            if not line or line == "---":
                story.append(Spacer(1, 4))
            elif line.startswith("# "):
                story.append(Paragraph(line[2:], h1))
                story.append(HRFlowable(width="100%", thickness=2,
                                        color=colors.HexColor("#1a56db")))
            elif line.startswith("## "):
                story.append(Paragraph(line[3:], h2))
            elif line.startswith("> "):
                story.append(Paragraph(line[2:], meta))
            else:
                clean = line.replace("**", "").replace("*", "")
                story.append(Paragraph(clean, body))

        doc.build(story)
        print(f"     📄 PDF generated: {pdf_path.name}")

    except Exception as e:
        print(f"     ❌ PDF generation error: {e}")
        txt_path = pdf_path.with_suffix(".txt")
        txt_path.write_text(md_path.read_text(encoding="utf-8"), encoding="utf-8")