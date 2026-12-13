$ErrorActionPreference = "Stop"
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python)) {
    throw "未找到 .venv，请先执行：python -m venv .venv; .\.venv\Scripts\python.exe -m pip install -r requirements.txt"
}

& $python -m src.data_audit
& $python -m src.data_integrator
& $python -m src.statistics
& $python -m src.spatial_analysis
& $python -m src.clustering
& $python -m src.price_model
& $python -m src.competition_analysis
& $python -m src.demand_analysis
& $python -m src.trend_visualization
& $python -m src.supply_demand
& $python -m src.text_analysis
& $python -m src.network_analysis
& $python -m src.excel_export
& $python -m src.powerbi_export
& $python -m src.echarts_export
& $python -m src.course_design_mining
& $python -m src.course_design_plots
& $python -m src.isolation_forest_mining
$reportPath = Join-Path $PSScriptRoot "report\数据挖掘课程中期报告_香港新加坡短租分析_最终版.docx"
$courseDesignPdf = Join-Path $PSScriptRoot "report\数据挖掘课程设计报告_香港新加坡短租分析_最终版.pdf"
$midtermPdf = Join-Path $PSScriptRoot "report\数据挖掘课程中期报告_香港新加坡短租分析_最终版.pdf"
if (-not (Test-Path -LiteralPath $reportPath)) {
    node scripts/generate_report_docx.js
} else {
    Write-Host "检测到已有交付报告，跳过 Word 自动重建并保留封面。"
}
if (-not (Test-Path -LiteralPath $midtermPdf) -or -not (Test-Path -LiteralPath $courseDesignPdf)) {
    & $python -m src.export_report_pdf
} else {
    Write-Host "检测到已有最终 PDF 报告，跳过 Microsoft Word PDF 导出。"
}
& $python -m pytest -q

Write-Host "全部数据处理、模型、导出物和测试已完成。"
Write-Host "启动系统：.\.venv\Scripts\streamlit.exe run app.py"
