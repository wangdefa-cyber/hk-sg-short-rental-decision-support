"""Data management page."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from src import data_audit, data_integrator, demand_analysis
from src.config import GOOGLE_TRENDS_SPECS, PROJECT_ROOT, RAW_FILES, snapshot_dir
from src.data_uploads import save_uploads, validate_uploads
from src.ui import city_selector, load_json, page_header


def render() -> None:
    page_header(
        "数据管理中心",
        "检查原始数据版本、上传新快照并按需重建本地 Parquet/SQLite 分析仓库",
        badge="后台运维 · 数据仓库",
        badge_tone="slate",
    )

    with st.container(border=True):
        left, right = st.columns(2)
        with left:
            st.markdown("#### Inside Airbnb 文件状态")
            manifest = load_json("data_manifest.json")
            st.metric("已登记文件", f"{len(manifest['inside_airbnb'])} / 10", border=True)
            rows = pd.DataFrame(manifest["inside_airbnb"])[["city", "snapshot_date", "original_filename", "size_bytes", "status"]].copy()
            rows.columns = ["城市", "快照日期", "原始文件名", "字节数", "状态"]
            st.dataframe(rows, width="stretch", hide_index=True, height=280)
        with right:
            st.markdown("#### Google Trends 文件状态")
            trends = load_json("outputs/tables/google_trends_status.json")
            available = sum(item.get("status") in {"present", "parsed"} for item in trends)
            st.metric("已导入并解析", f"{available} / {len(trends)}", border=True)
            trends_df = pd.DataFrame(trends).rename(
                columns={
                    "filename": "文件名",
                    "city_name": "城市/范围",
                    "keyword_group": "主题",
                    "status": "状态",
                    "rows": "记录数",
                    "date_start": "起始日期",
                    "date_end": "结束日期",
                    "message": "说明",
                }
            )
            keep_cols = [c for c in ["文件名", "城市/范围", "主题", "状态", "记录数", "起始日期", "结束日期"] if c in trends_df.columns]
            st.dataframe(trends_df[keep_cols] if keep_cols else trends_df, width="stretch", hide_index=True, height=280)

    upload_left, upload_right = st.columns(2)
    with upload_left, st.container(border=True):
        st.markdown("#### 上传 Inside Airbnb 原始数据")
        selected_city = city_selector("upload_city", "原始数据城市")
        if selected_city is None:
            st.warning("请选择一个城市。")
        else:
            allow_overwrite = st.checkbox("允许覆盖同名原始文件", value=False)
            st.caption("支持文件名：" + "、".join(f"`{name}`" for name in RAW_FILES))
            uploaded = st.file_uploader(
                "选择 CSV、CSV.GZ 或 GEOJSON 文件",
                type=["csv", "gz", "geojson"],
                accept_multiple_files=True,
                key="raw_uploader",
            )
            valid_uploads, invalid_uploads = validate_uploads(uploaded or [], RAW_FILES)
            if invalid_uploads:
                st.error("无法识别的文件名：" + "、".join(invalid_uploads) + "。请使用上方列出的固定文件名。")
            if valid_uploads and st.button(
                "保存原始数据",
                icon=":material/upload_file:",
                width="stretch",
                key="save_raw",
            ):
                saved, skipped = save_uploads(
                    valid_uploads,
                    snapshot_dir(selected_city),
                    allowed_names=RAW_FILES,
                    allow_overwrite=allow_overwrite,
                )
                if saved:
                    st.success(f"已保存 {len(saved)} 个文件。")
                    st.code("\n".join(saved))
                if skipped:
                    st.warning("以下同名文件已存在，未覆盖：" + "、".join(Path(path).name for path in skipped))
                st.cache_data.clear()

    with upload_right, st.container(border=True):
        st.markdown("#### 上传 Google Trends")
        st.caption("支持文件名：" + "、".join(f"`{name}`" for name in GOOGLE_TRENDS_SPECS))
        trend_overwrite = st.checkbox("允许覆盖同名趋势文件", value=False, key="trend_overwrite")
        trend_uploaded = st.file_uploader(
            "选择真实导出的 Google Trends CSV",
            type=["csv"],
            accept_multiple_files=True,
            key="trends_uploader",
        )
        valid_trends, invalid_trends = validate_uploads(trend_uploaded or [], GOOGLE_TRENDS_SPECS)
        if invalid_trends:
            st.error("无法识别的文件名：" + "、".join(invalid_trends) + "。请使用上方列出的固定文件名。")
        if valid_trends and st.button(
            "保存趋势文件",
            icon=":material/upload_file:",
            width="stretch",
            key="save_trends",
        ):
            saved, skipped = save_uploads(
                valid_trends,
                PROJECT_ROOT / "data" / "external" / "google_trends",
                allowed_names=GOOGLE_TRENDS_SPECS,
                allow_overwrite=trend_overwrite,
            )
            if saved:
                st.success(f"已保存 {len(saved)} 个趋势文件。")
                st.code("\n".join(saved))
            if skipped:
                st.warning("以下同名文件已存在，未覆盖：" + "、".join(Path(path).name for path in skipped))
            st.cache_data.clear()

    with st.container(border=True):
        st.markdown("#### 数据处理与仓库重建")
        st.caption("重建会更新 Parquet/SQLite 数仓并解析 Google Trends；完整模型结果请通过根目录 `run_pipeline.ps1` 更新。")
        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("重新运行数据审查", icon=":material/fact_check:", width="stretch", key="run_audit"):
                with st.spinner("正在检查文件、缺失值和重复记录..."):
                    data_audit.main()
                st.success("数据审查完成。")
                st.cache_data.clear()
        with c2:
            if st.button("重建分析数据仓库", icon=":material/database:", width="stretch", key="run_warehouse"):
                with st.spinner("正在清洗、集成并写入 Parquet/SQLite..."):
                    data_integrator.build_warehouse()
                    if any(
                        (PROJECT_ROOT / "data" / "external" / "google_trends" / name).exists()
                        for name in ["hk_travel.csv", "sg_travel.csv"]
                    ):
                        demand_analysis.analyze()
                st.success("数据仓库和 Google Trends 分析结果已重建；下游分析结果未自动重算。")
                st.cache_data.clear()
        with c3:
            if st.button("解析 Google Trends", icon=":material/query_stats:", width="stretch", key="run_trends"):
                with st.spinner("正在识别 CSV 表头并转为长表..."):
                    result = demand_analysis.analyze()
                if result["status"] == "parsed":
                    st.success("Google Trends 解析完成。")
                else:
                    st.warning(result["message"])
                st.cache_data.clear()

    with st.expander("查看数据仓库质量摘要 JSON", expanded=False):
        quality = load_json("outputs/tables/warehouse_quality.json")
        st.json(quality)


render()
