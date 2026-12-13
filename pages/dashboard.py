"""Dashboard overview page."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from src.ui import (
    CITY_COLORS,
    CITY_NAMES,
    ROOM_COLORS,
    city_data,
    insight_banner,
    isolation_forest_summary,
    listing_data,
    metric_card,
    monthly_review_data,
    page_header,
    render_chart,
    room_data,
    show_source,
)


def render() -> None:
    page_header(
        "香港与新加坡短租市场总览",
        "一页看清双城房源规模、房型结构与需求热度，并按角色直达决策与分析模块",
        badge="核心总览 · 双城决策看板",
        badge_tone="accent",
    )

    city = city_data()
    listings = listing_data()
    room = room_data()
    monthly = monthly_review_data()
    monthly["city_name"] = monthly["city_key"].map(CITY_NAMES)
    iforest = isolation_forest_summary()

    total_listings = int(city["listing_count"].sum())
    total_hosts = int(city["host_count"].sum())
    total_reviews = int(city["review_count_total"].sum())
    avg_rating = listings["review_scores_rating"].mean()

    cols = st.columns(4)
    with cols[0]:
        metric_card("两城房源总量", f"{total_listings:,}", "Inside Airbnb 清洗后快照合计")
    with cols[1]:
        metric_card("活跃房东数", f"{total_hosts:,}", "按城市内 host_id 去重")
    with cols[2]:
        metric_card("累计历史评论", f"{total_reviews:,}", "用于反映历史入住活跃度")
    with cols[3]:
        metric_card("综合平均评分", f"{avg_rating:.2f} / 5", "非缺失评分样本均值")

    hk = city[city["city_key"] == "hong-kong"].iloc[0]
    sg = city[city["city_key"] == "singapore"].iloc[0]
    hk_anom = iforest.get("metrics", {}).get("hong-kong", {}).get("anomaly_count", 0)
    sg_anom = iforest.get("metrics", {}).get("singapore", {}).get("anomaly_count", 0)

    bullets = [
        f"<strong>规模与结构：</strong>香港房源量是新加坡的 <strong>{hk['listing_count'] / sg['listing_count']:.2f} 倍</strong>；两城均以独立房间为主（香港 {hk['private_room_share']:.1%} / 新加坡 {sg['private_room_share']:.1%}）。",
        f"<strong>价格基线：</strong>香港中位数 <strong>{hk['price_median_local']:,.0f} HKD/晚</strong>，新加坡 <strong>{sg['price_median_local']:,.0f} SGD/晚</strong>（币种不同，分别在本币口径内建模）。",
    ]
    if hk_anom or sg_anom:
        bullets.append(
            f"<strong>风险预警：</strong>孤立森林算法共识别出 <strong>{hk_anom + sg_anom} 套</strong>多维异常定价/空置房源（香港 {hk_anom} 套 / 新加坡 {sg_anom} 套），可在「数据挖掘实验室」或「经营决策中心」查看。"
        )
    insight_banner("核心结论速览", bullets, tone="coral")

    nav1, nav2, nav3 = st.columns(3)
    with nav1, st.container(border=True):
        st.markdown("**房东 / 投资者入口**")
        st.caption("输入社区、房型与人数，直接获取建议定价区间与竞品分布")
        st.page_link("pages/decision_center.py", label="进入经营决策中心 →", icon=":material/lightbulb:")
    with nav2, st.container(border=True):
        st.markdown("**平台运营入口**")
        st.caption("定位高潜力与高竞争社区，查看供需四象限与趋势波动")
        st.page_link("pages/matching_analysis.py", label="进入供需匹配分析 →", icon=":material/compare_arrows:")
    with nav3, st.container(border=True):
        st.markdown("**模型与答辩验收入口**")
        st.caption("查看聚类、房价预测、孤立森林异常检测与关联规则实证")
        st.page_link("pages/mining_lab.py", label="进入数据挖掘实验室 →", icon=":material/science:")

    st.markdown("")
    c1, c2 = st.columns(2)
    with c1, st.container(border=True):
        max_listings = int(city["listing_count"].max())
        fig = px.bar(
            city,
            x="city_name",
            y="listing_count",
            color="city_name",
            color_discrete_map=CITY_COLORS,
            text="listing_count",
            title="香港与新加坡房源总量对比",
        )
        fig.update_traces(texttemplate="%{text:,}", textposition="outside", cliponaxis=False)
        fig.update_layout(
            showlegend=False,
            xaxis_title="",
            yaxis_title="房源数",
            yaxis_range=[0, max_listings * 1.18],
            yaxis_tickformat=",",
        )
        render_chart(fig, key="dashboard_listing_count", alt="香港与新加坡房源总量对比柱状图", height=350)

    with c2, st.container(border=True):
        fig = px.bar(
            room,
            x="city_name",
            y="room_type_share",
            color="room_type_cn",
            color_discrete_map=ROOM_COLORS,
            barmode="stack",
            text=room["room_type_share"].map(lambda v: f"{v:.1%}" if v >= 0.08 else ""),
            title="双城房型结构占比",
        )
        fig.update_traces(textposition="inside", insidetextanchor="middle", textfont_color="#FFFFFF")
        fig.update_layout(yaxis_tickformat=".0%", xaxis_title="", yaxis_title="占比", legend_title="房型")
        render_chart(fig, key="dashboard_room_mix", alt="香港与新加坡整套房源、独立房间等房型结构占比", height=350)

    c3, c4 = st.columns([1.35, 1])
    with c3, st.container(border=True):
        fig = px.line(
            monthly,
            x="year_month",
            y="review_count",
            color="city_name",
            color_discrete_map=CITY_COLORS,
            title="月度评论活跃度趋势",
        )
        fig.update_traces(line={"width": 2.4})
        fig.update_layout(
            xaxis_title="年月",
            yaxis_title="评论数",
            yaxis_tickformat=",",
            legend_title="城市",
            hovermode="x unified",
        )
        render_chart(fig, key="dashboard_review_activity", alt="香港与新加坡月度评论数量变化折线图", height=350)

    with c4, st.container(border=True):
        st.markdown("**双城核心指标对照**")
        display = city[[
            "city_key",
            "city_name",
            "listing_count",
            "host_count",
            "entire_home_share",
            "private_room_share",
            "price_median_local",
            "review_score_mean",
            "professional_host_share",
        ]].copy()
        display["价格中位数"] = display.apply(
            lambda r: f"{r['price_median_local']:,.0f} {'HKD' if r['city_key'] == 'hong-kong' else 'SGD'}",
            axis=1,
        )
        display = display.drop(columns=["city_key", "price_median_local"]).rename(
            columns={
                "city_name": "城市",
                "listing_count": "房源数",
                "host_count": "房东数",
                "entire_home_share": "整套占比",
                "private_room_share": "独立房占比",
                "review_score_mean": "平均评分",
                "professional_host_share": "专业房东",
            }
        )
        for column in ("整套占比", "独立房占比", "专业房东"):
            display[column] = (display[column] * 100).round(1).astype(str) + "%"
        display["平均评分"] = display["平均评分"].round(2)
        display = display[["城市", "房源数", "房东数", "价格中位数", "整套占比", "独立房占比", "平均评分", "专业房东"]]
        st.dataframe(display, width="stretch", hide_index=True, height=115)
        st.caption(
            f"香港专业房东占比 {hk['professional_host_share']:.1%}，新加坡 {sg['professional_host_share']:.1%}；"
            "图表均支持悬停查看明细与右上角导出 PNG。"
        )

    show_source("Inside Airbnb 2026-09 快照；所有统计指标均来自项目清洗后的真实数据仓库。")


render()
