"""Supply-demand matching page."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from src.ui import (
    CITY_NAMES,
    STRATEGY_COLORS,
    city_selector,
    format_neighbourhood,
    page_header,
    render_chart,
    show_source,
    supply_demand_data,
)


def render() -> None:
    page_header(
        "供需匹配分析",
        "通过社区级供给指数 (S) 与需求代理指数 (D) 四象限，定位高潜力机会区与竞争红海",
        badge="面向区域拓展与选址",
        badge_tone="teal",
    )
    data = supply_demand_data()

    with st.container(border=True):
        top_left, top_right = st.columns([1, 2])
        with top_left:
            city_key = city_selector("match_city")
        if city_key is None:
            st.warning("请选择一个城市后继续。")
            return
        city = data[data["city_key"] == city_key].copy()
        strategies = sorted(city["market_strategy"].unique())
        with top_right:
            selected = st.pills(
                "市场类型",
                strategies,
                default=strategies,
                selection_mode="multi",
                key="match_strategies",
                wrap=True,
            ) or []

    if not selected:
        st.warning("请至少选择一种市场类型。")
        return

    city = city[city["market_strategy"].isin(selected)]
    if city.empty:
        st.warning("当前筛选条件没有社区，请调整市场类型。")
        return

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("筛选社区数", len(city), border=True)
    c2.metric("潜在机会区", int((city["market_strategy"] == "潜在机会区").sum()), border=True)
    c3.metric("供给压力区", int((city["market_strategy"] == "供给压力区").sum()), border=True)
    c4.metric("匹配指数中位数", f"{city['match_index'].median():.3f}", border=True)

    st.markdown("")
    city = city.copy()
    city["neighbourhood_label"] = city["neighbourhood"].map(format_neighbourhood)
    with st.container(border=True):
        fig = px.scatter(
            city,
            x="supply_index",
            y="demand_index",
            color="market_strategy",
            color_discrete_map=STRATEGY_COLORS,
            size="listing_count",
            size_max=44,
            hover_name="neighbourhood_label",
            hover_data={
                "match_index": ":.3f",
                "listing_count": True,
                "median_price_local": ":.2f",
                "supply_index": ":.3f",
                "demand_index": ":.3f",
            },
            title=f"{CITY_NAMES[city_key]}社区供需匹配四象限（气泡大小 = 房源数）",
            labels={
                "supply_index": "供给指数 S",
                "demand_index": "需求代理指数 D",
                "market_strategy": "市场类型",
            },
        )
        fig.add_vline(x=float(city["supply_cut"].iloc[0]), line_dash="dash", line_color="#94A3B8")
        fig.add_hline(y=float(city["demand_cut"].iloc[0]), line_dash="dash", line_color="#94A3B8")
        quad_labels = [
            (0.02, 0.98, "左上：潜在机会区（低供给·高需求）", "#0F766E", "left", "top"),
            (0.98, 0.98, "右上：竞争成熟区（高供给·高需求）", "#2563EB", "right", "top"),
            (0.98, 0.02, "右下：供给压力区（高供给·低需求）", "#E03A58", "right", "bottom"),
            (0.02, 0.02, "左下：谨慎观察区（低供给·低需求）", "#D97706", "left", "bottom"),
        ]
        for qx, qy, qtext, qcolor, xanchor, yanchor in quad_labels:
            fig.add_annotation(
                xref="paper",
                yref="paper",
                x=qx,
                y=qy,
                text=qtext,
                showarrow=False,
                xanchor=xanchor,
                yanchor=yanchor,
                font={"size": 11, "color": qcolor},
                bgcolor="rgba(255,255,255,0.78)",
                borderpad=3,
            )
        render_chart(
            fig,
            key="matching_supply_demand_scatter",
            alt=f"{CITY_NAMES[city_key]}各社区供给指数与需求代理指数四象限散点图",
            height=540,
        )

    display = city.sort_values("match_index", ascending=False)[[
        "neighbourhood_label",
        "listing_count",
        "supply_index",
        "demand_index",
        "match_index",
        "market_strategy",
        "median_price_local",
        "available_rate",
        "reviews_l12m",
        "reviews_l12m_per_listing",
    ]].copy()
    display.columns = ["社区", "房源数", "供给指数 S", "需求代理 D", "匹配指数 M", "市场类型", "价格中位数", "未来可订率", "近12月评论", "每房源评论"]

    with st.container(border=True):
        heading, action = st.columns([3, 1])
        with heading:
            st.markdown("#### 社区供需匹配明细")
        with action:
            st.download_button(
                "导出 CSV",
                data=display.to_csv(index=False).encode("utf-8-sig"),
                file_name=f"{CITY_NAMES[city_key]}社区供需匹配.csv",
                mime="text/csv",
                icon=":material/download:",
                width="stretch",
                key="download_matching_result",
            )

        display["未来可订率"] = (display["未来可订率"] * 100).round(1)
        st.dataframe(
            display,
            width="stretch",
            hide_index=True,
            height=420,
            column_config={
                "供给指数 S": st.column_config.NumberColumn(format="%.3f"),
                "需求代理 D": st.column_config.NumberColumn(format="%.3f"),
                "匹配指数 M": st.column_config.NumberColumn(format="%.3f"),
                "价格中位数": st.column_config.NumberColumn(format="%.0f"),
                "未来可订率": st.column_config.NumberColumn(format="%.1f%%"),
                "每房源评论": st.column_config.NumberColumn(format="%.2f"),
            },
        )

    low_sample = city[city["listing_count"] < 10]
    if not low_sample.empty:
        st.warning("部分社区房源少于 10 套，供需指数易受个别房源波动影响，不宜直接作为投资依据。")
    show_source("需求侧在社区层使用评论活动代理；M=D/(S+ε) 为研究性相对指标，不代表真实订单供需比。")


render()
