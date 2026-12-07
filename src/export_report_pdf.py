"""Update Word fields and export the generated DOCX report to PDF."""

from __future__ import annotations

import sys
from pathlib import Path

from src.config import REPORT_DIR

DOCX = REPORT_DIR / "数据挖掘课程中期报告_香港新加坡短租分析_最终版.docx"
PDF = REPORT_DIR / "数据挖掘课程中期报告_香港新加坡短租分析_最终版.pdf"
COURSE_DESIGN_DOCX = REPORT_DIR / "数据挖掘课程设计报告_香港新加坡短租分析_最终版.docx"
COURSE_DESIGN_PDF = REPORT_DIR / "数据挖掘课程设计报告_香港新加坡短租分析_最终版.pdf"


def export_docx_to_pdf(docx_path: Path, pdf_path: Path, *, save_updated_fields: bool = False) -> Path:
    if sys.platform != "win32":
        raise RuntimeError("PDF 导出依赖 Microsoft Word，仅支持 Windows。")
    try:
        import win32com.client as win32
    except ImportError as exc:
        raise RuntimeError("缺少 pywin32，请先安装 requirements.txt。") from exc
    if not docx_path.exists():
        raise FileNotFoundError(f"报告 DOCX 不存在：{docx_path}")

    app = win32.DispatchEx("Word.Application")
    app.Visible = False
    app.DisplayAlerts = 0
    doc = None
    try:
        doc = app.Documents.Open(str(docx_path), ReadOnly=False, AddToRecentFiles=False)
        doc.Fields.Update()
        for idx in range(1, doc.TablesOfContents.Count + 1):
            doc.TablesOfContents(idx).Update()
        doc.Repaginate()
        if save_updated_fields:
            doc.Save()
        doc.ExportAsFixedFormat(str(pdf_path), 17)
    finally:
        if doc is not None:
            try:
                doc.Close(False)
            except Exception:  # noqa: BLE001, S110
                pass
        try:
            app.Quit()
        except Exception:  # noqa: BLE001, S110
            pass
    return pdf_path


def run() -> Path:
    out = export_docx_to_pdf(DOCX, PDF, save_updated_fields=False)
    if COURSE_DESIGN_DOCX.exists():
        out = export_docx_to_pdf(COURSE_DESIGN_DOCX, COURSE_DESIGN_PDF, save_updated_fields=True)
    return out


if __name__ == "__main__":
    print(run())
