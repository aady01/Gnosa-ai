from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.providers.llm.fake_data import SAMPLE_JD_TEXT, SAMPLE_RESUME_TEXT


def write_pdf(path: Path) -> None:
    from fpdf import FPDF

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    for line in SAMPLE_RESUME_TEXT.splitlines():
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(pdf.epw, 6, line or " ")
    pdf.output(str(path))


def write_docx(path: Path) -> None:
    import docx

    document = docx.Document()
    for line in SAMPLE_RESUME_TEXT.splitlines():
        document.add_paragraph(line)
    document.save(str(path))


def write_fixtures(out: Path) -> dict[str, Path]:
    out.mkdir(parents=True, exist_ok=True)
    pdf_path = out / "resume.pdf"
    docx_path = out / "resume.docx"
    jd_path = out / "jd.txt"
    write_pdf(pdf_path)
    write_docx(docx_path)
    jd_path.write_text(SAMPLE_JD_TEXT, encoding="utf-8")
    return {"pdf": pdf_path, "docx": docx_path, "jd": jd_path}


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate resume/JD test fixtures.")
    parser.add_argument("--out", required=True, help="Output directory")
    args = parser.parse_args()
    write_fixtures(Path(args.out))


if __name__ == "__main__":
    main()
