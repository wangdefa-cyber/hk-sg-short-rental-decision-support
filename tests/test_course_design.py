"""期末课程设计新增模块（关联规则、分类、多工具产物、孤立森林与规范子目录）回归测试。"""

from __future__ import annotations

import json

from PIL import Image

from src.config import CHARTS_DIR, OUTPUT_DIR, PROJECT_ROOT, TABLES_DIR


def test_course_design_summaries_exist_and_valid():
    mining = json.loads((TABLES_DIR / "course_design_mining_summary.json").read_text(encoding="utf-8"))
    weka = json.loads((TABLES_DIR / "weka_chapter6_summary.json").read_text(encoding="utf-8"))
    orange = json.loads((TABLES_DIR / "orange_chapter7_summary.json").read_text(encoding="utf-8"))
    iforest = json.loads((TABLES_DIR / "isolation_forest_summary.json").read_text(encoding="utf-8"))

    # 验证关联规则阈值与提升度大于 1
    assert mining["chapter4_hk"]["association"]["top_rules"][0]["lift"] > 1.1
    assert mining["chapter5_sg"]["association"]["top_rules"][0]["lift"] > 1.1
    assert mining["chapter8_llm"]["llm_association"]["llm_context_rules_matched"] >= 5

    # 验证分类模型 AUC 合理性（无退化、无常数预测）
    assert 0.75 < mining["chapter4_hk"]["classification"]["roc_auc"] < 1.0
    assert 0.80 < mining["chapter5_sg"]["classification"]["gbdt"]["roc_auc"] < 1.0
    assert 70.0 < weka["j48"]["accuracy_pct"] < 99.0
    assert 0.70 < orange["classification"]["models"][1]["auc"] < 1.0

    # 验证第 9 章孤立森林两城均按 3% 污染率检出多维异常
    for city_key in ("hong-kong", "singapore"):
        m = iforest["metrics"][city_key]
        assert m["anomaly_count"] > 0
        assert 0.025 <= m["anomaly_rate"] <= 0.035
        assert m["anomaly_score_median"] > m["normal_score_median"]


def test_course_design_figures_are_300dpi_opaque_rgb():
    cd_dir = CHARTS_DIR / "course_design"
    expected_stems = [
        "iforest_01_flowchart",
        "iforest_02_score_distribution",
        "iforest_03_multivariate_scatter",
        "iforest_04_anomaly_profiles",
    ]
    for ch in (4, 5, 6, 7, 8):
        for sec in (1, 2, 3, 4):
            expected_stems.extend([f"ch{ch}_{sec}_p1", f"ch{ch}_{sec}_p2", f"ch{ch}_{sec}_res"])

    for stem in expected_stems:
        img_path = cd_dir / f"{stem}.png"
        assert img_path.exists(), f"Missing figure: {img_path}"
        with Image.open(img_path) as im:
            assert im.mode == "RGB", f"{stem}.png should be opaque RGB, got {im.mode}"
            dpi = im.info.get("dpi", (0, 0))
            assert dpi[0] >= 299.0 and dpi[1] >= 299.0, f"{stem}.png DPI too low: {dpi}"


def test_multi_tool_and_submission_folders_exist():
    assert (OUTPUT_DIR / "weka" / "hk_sg_listings_mining.arff").exists()
    assert (OUTPUT_DIR / "orange3" / "community_host_mining.ows").exists()
    assert (PROJECT_ROOT / "短租市场数据" / "数据说明.md").exists()
    assert (PROJECT_ROOT / "算法程序" / "程序说明.md").exists()


def test_final_course_design_docx_and_pdf_valid():
    from pypdf import PdfReader

    docx_path = PROJECT_ROOT / "report" / "数据挖掘课程设计报告_香港新加坡短租分析_最终版.docx"
    pdf_path = PROJECT_ROOT / "report" / "数据挖掘课程设计报告_香港新加坡短租分析_最终版.pdf"
    assert docx_path.exists() and docx_path.stat().st_size > 5_000_000
    assert pdf_path.exists() and pdf_path.stat().st_size > 2_000_000

    reader = PdfReader(str(pdf_path))
    assert len(reader.pages) >= 45
    cover_txt = reader.pages[0].extract_text()
    assert "课程设计报告" in cover_txt
    assert "程国庆" in cover_txt and "李迪雯" in cover_txt

