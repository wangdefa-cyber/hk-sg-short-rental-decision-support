"""Main entry point for the Streamlit decision-support system."""

from __future__ import annotations

import streamlit as st

from src.config import CITY_SPECS
from src.ui import city_data, inject_theme_css, trends_status

st.set_page_config(
    page_title="城市短租经营决策支持系统",
    page_icon=":material/apartment:",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_theme_css()

with st.sidebar:
    st.markdown(
        """
        <div class="brand-card">
            <div class="brand-eyebrow">SHORT-TERM RENTAL DSS</div>
            <div class="brand-title">城市短租决策系统</div>
            <div class="brand-sub">中国香港 · 新加坡 双城实战版</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    status = trends_status()
    pending = sum(item.get("status") == "missing" for item in status)
    try:
        _snapshots = city_data().set_index("city_key")["snapshot_date"].astype(str).str[:10].to_dict()
    except Exception:  # noqa: BLE001
        _snapshots = {}
    hk_snap = _snapshots.get("hong-kong", CITY_SPECS["hong-kong"]["snapshot"])
    sg_snap = _snapshots.get("singapore", CITY_SPECS["singapore"]["snapshot"])

    if pending:
        st.warning(f"趋势数据待更新：{pending} 个文件")
    else:
        st.markdown(
            f"""
            <div class="sidebar-status">
                <div class="status-row"><span class="status-dot"></span><span>需求趋势已同步 (2021-11 ~ 2026-11)</span></div>
                <div class="status-meta">Inside Airbnb：HK {hk_snap} / SG {sg_snap}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.caption("使用路径：房东看「决策」 · 运营看「洞察」 · 验收看「模型」")

pages = {
    "核心总览与决策": [
        st.Page("pages/dashboard.py", title="项目总览", icon=":material/dashboard:", url_path="overview", default=True),
        st.Page("pages/decision_center.py", title="经营决策中心", icon=":material/lightbulb:", url_path="decision-center"),
    ],
    "市场供需洞察": [
        st.Page("pages/supply_analysis.py", title="市场供给分析", icon=":material/home_work:", url_path="supply-analysis"),
        st.Page("pages/demand_analysis_page.py", title="需求关注分析", icon=":material/search:", url_path="demand-analysis"),
        st.Page("pages/matching_analysis.py", title="供需匹配分析", icon=":material/compare_arrows:", url_path="matching"),
    ],
    "模型与后台管理": [
        st.Page("pages/mining_lab.py", title="数据挖掘实验室", icon=":material/science:", url_path="mining-lab"),
        st.Page("pages/report_center.py", title="研究报告中心", icon=":material/description:", url_path="report-center"),
        st.Page("pages/data_management.py", title="数据管理中心", icon=":material/database:", url_path="data-management"),
    ],
}
navigation = st.navigation(pages, position="sidebar")
navigation.run()
