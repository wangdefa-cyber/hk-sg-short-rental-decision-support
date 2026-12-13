"""Shared Streamlit UI helpers, theme styling, and cached data access."""

from __future__ import annotations

import json
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.config import PROJECT_ROOT, TABLES_DIR

CITY_NAMES = {"hong-kong": "香港", "singapore": "新加坡"}

CHART_COLORS = ["#0F766E", "#E03A58", "#2563EB", "#D97706", "#7C3AED", "#0891B2"]

CITY_COLORS = {
    "香港": "#E03A58",
    "新加坡": "#0F766E",
    "全球": "#2563EB",
}

ROOM_TYPE_CN = {
    "Entire home/apt": "整套房源",
    "Private room": "独立房间",
    "Shared room": "合住房间",
    "Hotel room": "酒店房间",
}

ROOM_COLORS = {
    "整套房源": "#0F766E",
    "独立房间": "#E03A58",
    "酒店房间": "#7C3AED",
    "合住房间": "#D97706",
}

STRATEGY_COLORS = {
    "潜在机会区": "#0F766E",
    "竞争成熟区": "#2563EB",
    "供给压力区": "#E03A58",
    "谨慎观察区": "#D97706",
}

FEATURE_LABELS = {
    "host_listings_count": "房东名下房源数",
    "minimum_nights": "最低入住晚数",
    "accommodates": "可容纳人数",
    "availability_365": "年可订天数",
    "bedrooms": "卧室数",
    "bathrooms_count": "卫生间数",
    "beds": "床位数",
    "number_of_reviews": "累计评论数",
    "review_scores_rating": "综合评分",
    "room_type_Entire home/apt": "房型：整套房源",
    "room_type_Private room": "房型：独立房间",
    "room_type_Shared room": "房型：合住房间",
    "room_type_Hotel room": "房型：酒店房间",
}

NEIGHBOURHOOD_CN = {
    # Hong Kong (18 districts)
    "Central & Western": "中西区",
    "Eastern": "东区",
    "Islands": "离岛区",
    "Kowloon City": "九龙城区",
    "Kwai Tsing": "葵青区",
    "Kwun Tong": "观塘区",
    "North": "北区",
    "Sai Kung": "西贡区",
    "Sha Tin": "沙田区",
    "Sham Shui Po": "深水埗区",
    "Southern": "南区",
    "Tai Po": "大埔区",
    "Tsuen Wan": "荃湾区",
    "Tuen Mun": "屯门区",
    "Wan Chai": "湾仔区",
    "Wong Tai Sin": "黄大仙区",
    "Yau Tsim Mong": "油尖旺区",
    "Yuen Long": "元朗区",
    # Singapore (42 planning areas)
    "Ang Mo Kio": "宏茂桥",
    "Bedok": "勿洛",
    "Bishan": "碧山",
    "Bukit Batok": "武吉巴督",
    "Bukit Merah": "红山",
    "Bukit Panjang": "武吉班让",
    "Bukit Timah": "武吉知马",
    "Central Water Catchment": "中央集水区",
    "Changi": "樟宜",
    "Choa Chu Kang": "蔡厝港",
    "Clementi": "金文泰",
    "Downtown Core": "市中心核心区",
    "Geylang": "芽笼",
    "Hougang": "后港",
    "Jurong East": "裕廊东",
    "Jurong West": "裕廊西",
    "Kallang": "加冷",
    "Marina South": "滨海南",
    "Marine Parade": "马林百列",
    "Museum": "博物馆区",
    "Newton": "纽顿",
    "Novena": "诺维娜",
    "Orchard": "乌节路",
    "Outram": "欧南",
    "Pasir Ris": "巴西立",
    "Punggol": "榜鹅",
    "Queenstown": "女皇镇",
    "River Valley": "里峇峇利",
    "Rochor": "梧槽",
    "Sembawang": "三巴旺",
    "Sengkang": "盛港",
    "Serangoon": "实龙岗",
    "Singapore River": "新加坡河",
    "Southern Islands": "南部岛屿",
    "Sungei Kadut": "双溪加株",
    "Tampines": "淡滨尼",
    "Tanglin": "东陵",
    "Toa Payoh": "大巴窑",
    "Tuas": "大士",
    "Western Water Catchment": "西部集水区",
    "Woodlands": "兀兰",
    "Yishun": "义顺",
}

PLOTLY_CONFIG = {
    "displaylogo": False,
    "displayModeBar": "hover",
    "responsive": True,
    "doubleClick": "reset",
    "modeBarButtonsToRemove": ["select2d", "lasso2d"],
}

_THEME_CSS = """
<style>
    .block-container {
        padding-top: 1.75rem;
        padding-bottom: 2.5rem;
        max-width: 1280px;
    }
    section[data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid #E2E8F0;
    }
    .brand-card {
        background: linear-gradient(135deg, #FFF1F2 0%, #F0FDFA 100%);
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 14px 16px;
        margin-bottom: 12px;
    }
    .brand-eyebrow {
        font-size: 0.68rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        color: #E03A58;
        margin-bottom: 4px;
    }
    .brand-title {
        font-size: 1.12rem;
        font-weight: 700;
        color: #0F172A;
        line-height: 1.3;
    }
    .brand-sub {
        font-size: 0.8rem;
        color: #475569;
        margin-top: 3px;
    }
    .sidebar-status {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 10px 12px;
        margin-bottom: 10px;
    }
    .status-row {
        display: flex;
        align-items: center;
        gap: 7px;
        font-size: 0.78rem;
        font-weight: 600;
        color: #0F172A;
    }
    .status-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: #10B981;
        display: inline-block;
        flex-shrink: 0;
    }
    .status-meta {
        font-size: 0.72rem;
        color: #64748B;
        margin-top: 4px;
    }
    .page-hero {
        margin-bottom: 1.1rem;
    }
    .role-badge {
        display: inline-block;
        font-size: 0.74rem;
        font-weight: 600;
        color: #0F766E;
        background: #CCFBF1;
        border-radius: 999px;
        padding: 3px 11px;
        margin-bottom: 8px;
    }
    .role-badge.accent {
        color: #BE123C;
        background: #FFE4E6;
    }
    .role-badge.slate {
        color: #334155;
        background: #E2E8F0;
    }
    .hero-title {
        font-size: 1.85rem;
        font-weight: 750;
        color: #0F172A;
        letter-spacing: -0.02em;
        margin: 0;
        line-height: 1.25;
    }
    .hero-subtitle {
        font-size: 0.94rem;
        color: #475569;
        margin-top: 6px;
        margin-bottom: 0;
    }
    .insight-box {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #0F766E;
        border-radius: 12px;
        padding: 14px 18px;
        margin: 0.5rem 0 1.25rem 0;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
    }
    .insight-box.coral {
        border-left-color: #E03A58;
    }
    .insight-title {
        font-size: 0.92rem;
        font-weight: 700;
        color: #0F172A;
        margin-bottom: 6px;
    }
    .insight-box ul {
        margin: 0;
        padding-left: 1.15rem;
        color: #334155;
        font-size: 0.88rem;
        line-height: 1.65;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFFFF;
        border-color: #E2E8F0 !important;
        border-radius: 14px !important;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border-radius: 12px;
    }
    div[data-testid="stMetricLabel"] {
        font-size: 0.82rem;
        color: #64748B;
        font-weight: 600;
    }
    div[data-testid="stMetricValue"] {
        font-size: 1.55rem;
        font-weight: 700;
        color: #0F172A;
    }
    .source-footer {
        font-size: 0.78rem;
        color: #64748B;
        border-top: 1px solid #E2E8F0;
        padding-top: 10px;
        margin-top: 1.5rem;
    }
</style>
"""


def inject_theme_css() -> None:
    st.markdown(_THEME_CSS, unsafe_allow_html=True)


def page_header(title: str, subtitle: str, badge: str = "", badge_tone: str = "teal") -> None:
    tone_cls = {"teal": "", "accent": " accent", "slate": " slate"}.get(badge_tone, "")
    badge_html = f'<div class="role-badge{tone_cls}">{badge}</div>' if badge else ""
    st.markdown(
        f"""
        <div class="page-hero">
            {badge_html}
            <h1 class="hero-title">{title}</h1>
            <p class="hero-subtitle">{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def insight_banner(title: str, bullets: list[str], tone: str = "teal") -> None:
    cls = " coral" if tone == "coral" else ""
    items = "".join(f"<li>{item}</li>" for item in bullets)
    st.markdown(
        f"""
        <div class="insight-box{cls}">
            <div class="insight-title">{title}</div>
            <ul>{items}</ul>
        </div>
        """,
        unsafe_allow_html=True,
    )


def format_room_type(name: Any) -> str:
    if name is None or pd.isna(name):
        return "—"
    text = str(name)
    return ROOM_TYPE_CN.get(text, text)


def format_neighbourhood(name: Any) -> str:
    if name is None or pd.isna(name):
        return "—"
    text = str(name)
    cn = NEIGHBOURHOOD_CN.get(text)
    return f"{text}（{cn}）" if cn else text


def translate_feature(name: str) -> str:
    if name in FEATURE_LABELS:
        return FEATURE_LABELS[name]
    if name.startswith("neighbourhood_"):
        return f"社区：{format_neighbourhood(name.removeprefix('neighbourhood_'))}"
    if name.startswith("room_type_"):
        return f"房型：{name.removeprefix('room_type_')}"
    return name


def metric_card(label: str, value: str, note: str = "") -> None:
    with st.container(border=True):
        st.metric(label, value)
        if note:
            st.caption(note)


def city_selector(key: str, label: str = "城市") -> str | None:
    return st.segmented_control(
        label,
        options=list(CITY_NAMES),
        format_func=lambda value: CITY_NAMES.get(value, value),
        default="hong-kong",
        selection_mode="single",
        width="stretch",
        key=key,
    )


def render_chart(
    figure: Any,
    *,
    key: str,
    alt: str,
    height: int | None = None,
    scroll_zoom: bool = False,
):
    layout: dict[str, Any] = {
        "template": "plotly_white",
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "colorway": CHART_COLORS,
        "font": {"color": "#1E293B", "family": "Inter, 'Microsoft YaHei', sans-serif", "size": 12},
        "title": {"font": {"color": "#0F172A", "size": 15}},
        "legend": {"bgcolor": "rgba(255,255,255,0.85)", "font": {"color": "#334155"}},
        "hoverlabel": {
            "bgcolor": "#FFFFFF",
            "bordercolor": "#CBD5E1",
            "font": {"color": "#0F172A"},
        },
        "modebar": {
            "bgcolor": "rgba(0,0,0,0)",
            "color": "#94A3B8",
            "activecolor": "#E03A58",
        },
        "margin": {"t": 48, "r": 18, "b": 40, "l": 48},
    }
    if height is not None:
        layout["height"] = height
    figure.update_layout(**layout)
    figure.update_xaxes(gridcolor="#F1F5F9", zerolinecolor="#CBD5E1", linecolor="#E2E8F0")
    figure.update_yaxes(gridcolor="#F1F5F9", zerolinecolor="#CBD5E1", linecolor="#E2E8F0")
    config = {
        **PLOTLY_CONFIG,
        "scrollZoom": scroll_zoom,
        "toImageButtonOptions": {
            "format": "png",
            "filename": key,
            "scale": 2,
        },
    }
    return st.plotly_chart(
        figure,
        width="stretch",
        theme=None,
        config=config,
        key=key,
        alt=alt,
    )


@st.cache_data(show_spinner=False)
def load_parquet(path: str, columns: list[str] | None = None) -> pd.DataFrame:
    return pd.read_parquet(PROJECT_ROOT / path, columns=columns)


@st.cache_data(show_spinner=False)
def load_csv(path: str) -> pd.DataFrame:
    return pd.read_csv(PROJECT_ROOT / path)


@st.cache_data(show_spinner=False)
def load_json(path: str) -> Any:
    return json.loads((PROJECT_ROOT / path).read_text(encoding="utf-8"))


def add_neighbourhood_boundaries(figure: Any, city_key: str) -> Any:
    """Add local neighbourhood outlines to a Plotly geo figure."""
    geojson = load_json("data/processed/neighbourhoods_clean.geojson")
    longitudes: list[float | None] = []
    latitudes: list[float | None] = []
    for feature in geojson.get("features", []):
        if feature.get("properties", {}).get("city_key") != city_key:
            continue
        geometry = feature.get("geometry", {})
        geometry_type = geometry.get("type")
        coordinates = geometry.get("coordinates", [])
        polygons = coordinates if geometry_type == "MultiPolygon" else [coordinates]
        for polygon in polygons:
            for ring in polygon:
                longitudes.extend(point[0] for point in ring)
                latitudes.extend(point[1] for point in ring)
                longitudes.append(None)
                latitudes.append(None)

    figure.add_trace(
        go.Scattergeo(
            lon=longitudes,
            lat=latitudes,
            mode="lines",
            line={"color": "#64748B", "width": 1},
            hoverinfo="skip",
            showlegend=False,
            name="社区边界",
        )
    )
    figure.update_geos(
        scope="asia",
        projection_type="mercator",
        fitbounds="locations",
        visible=True,
        showcountries=True,
        countrycolor="#CBD5E1",
        showland=True,
        landcolor="#F1F5F9",
        showocean=True,
        oceancolor="#E0F2FE",
        showlakes=True,
        lakecolor="#E0F2FE",
        coastlinecolor="#CBD5E1",
        bgcolor="rgba(0,0,0,0)",
        showframe=False,
    )
    return figure


@st.cache_data(show_spinner=False)
def city_data() -> pd.DataFrame:
    return load_parquet("data/processed/dim_city.parquet")


@st.cache_data(show_spinner=False)
def listing_data() -> pd.DataFrame:
    dim = load_parquet("data/processed/dim_listing.parquet")
    fact = load_parquet("data/processed/fact_listing_snapshot.parquet")
    clusters = load_parquet("data/processed/fact_listing_clusters.parquet")
    spatial = load_parquet("data/processed/fact_listing_spatial.parquet")
    out = dim.merge(fact, on=["listing_key", "city_key", "snapshot_date"], how="inner")
    out = out.merge(clusters[["listing_key", "operating_type"]], on="listing_key", how="left")
    return out.merge(
        spatial[["listing_key", "spatial_cluster", "spatial_cluster_label"]],
        on="listing_key",
        how="left",
    )


@st.cache_data(show_spinner=False)
def supply_demand_data() -> pd.DataFrame:
    return load_parquet("data/processed/supply_demand_district.parquet")


@st.cache_data(show_spinner=False)
def district_data() -> pd.DataFrame:
    return load_csv("outputs/tables/district_spatial_summary.csv")


@st.cache_data(show_spinner=False)
def monthly_review_data() -> pd.DataFrame:
    return load_parquet("outputs/tables/review_monthly_summary.parquet")


@st.cache_data(show_spinner=False)
def room_data() -> pd.DataFrame:
    return load_csv("outputs/tables/room_type_summary.csv")


@st.cache_data(show_spinner=False)
def host_data() -> pd.DataFrame:
    return load_csv("outputs/tables/host_type_summary.csv")


@st.cache_data(show_spinner=False)
def cluster_profiles() -> pd.DataFrame:
    return load_csv("outputs/tables/kmeans_profiles.csv")


@st.cache_data(show_spinner=False)
def feature_importance() -> pd.DataFrame:
    return load_csv("outputs/tables/price_model_feature_importance.csv")


@st.cache_data(show_spinner=False)
def price_model_summary() -> dict:
    return load_json("outputs/tables/price_model_summary.json")


@st.cache_data(show_spinner=False)
def isolation_forest_summary() -> dict:
    path = TABLES_DIR / "isolation_forest_summary.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


@st.cache_data(show_spinner=False)
def isolation_forest_anomalies() -> pd.DataFrame:
    path = TABLES_DIR / "isolation_forest_anomalies.csv"
    return pd.read_csv(path) if path.exists() else pd.DataFrame()


@st.cache_data(show_spinner=False)
def course_design_summary() -> dict:
    path = TABLES_DIR / "course_design_mining_summary.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


@st.cache_data(show_spinner=False)
def llm_association_summary() -> dict:
    path = TABLES_DIR / "llm_association_experiment.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


@st.cache_data(show_spinner=False)
def trends_status() -> list[dict]:
    return load_json("outputs/tables/google_trends_status.json")


@st.cache_data(show_spinner=False)
def trends_monthly() -> pd.DataFrame:
    path = TABLES_DIR / "google_trends_monthly.csv"
    return pd.read_csv(path) if path.exists() else pd.DataFrame()


@st.cache_data(show_spinner=False)
def trends_series_metrics() -> pd.DataFrame:
    return load_csv("outputs/tables/google_trends_series_metrics.csv")


@st.cache_data(show_spinner=False)
def trends_seasonality() -> pd.DataFrame:
    return load_csv("outputs/tables/google_trends_seasonality_full_years.csv")


@st.cache_data(show_spinner=False)
def trends_review_correlation() -> pd.DataFrame:
    return load_csv("outputs/tables/google_trends_review_correlation.csv")


@st.cache_data(show_spinner=False)
def trends_cross_city() -> pd.DataFrame:
    return load_csv("outputs/tables/google_trends_cross_city.csv")


@st.cache_data(show_spinner=False)
def trends_top_queries() -> pd.DataFrame:
    path = TABLES_DIR / "google_trends_top_queries.csv"
    return pd.read_csv(path) if path.exists() else pd.DataFrame()


def currency_for(city_key: str) -> str:
    return "HKD" if city_key == "hong-kong" else "SGD"


def format_number(value: float | None, decimals: int = 0) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"{value:,.{decimals}f}"


def show_source(text: str) -> None:
    st.markdown(f'<div class="source-footer">数据口径与来源：{text}</div>', unsafe_allow_html=True)
