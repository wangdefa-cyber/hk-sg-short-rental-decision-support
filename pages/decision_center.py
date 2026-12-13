"""Explainable operating decision page."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from src.decision_engine import available_options, recommend
from src.ui import (
    CITY_NAMES,
    city_selector,
    format_neighbourhood,
    isolation_forest_anomalies,
    listing_data,
    page_header,
    render_chart,
    show_source,
)


def render() -> None:
    page_header(
        "经营决策中心",
        "输入拟运营房源的城市、社区、房型与定位，一键生成可解释定价区间与竞争诊断",
        badge="面向房东与拟入场投资者",
        badge_tone="accent",
    )
    options = available_options()

    with st.container(border=True):
        st.markdown("**第一步：设定您的房源条件**")
        city_key = city_selector("decision_city")
        if city_key is None:
            st.warning("请选择一个城市后继续。")
            return

        first, second, third = st.columns([1.2, 1, 1])
        with first:
            district = st.selectbox(
                "社区",
                options["neighbourhoods"][city_key],
                format_func=format_neighbourhood,
                key="decision_district",
            )
        with second:
            room_type = st.selectbox(
                "房型",
                options["room_types"][city_key],
                key="decision_room",
            )
        with third:
            guests = st.slider("可容纳人数", 1, 16, 2, key="decision_guests")

        positioning = st.segmented_control(
            "经营定位",
            options["positioning"],
            default=options["positioning"][0],
            selection_mode="single",
            width="stretch",
            key="decision_position",
        )
        if positioning is None:
            st.warning("请选择一个经营定位。")
            return

        input_signature = (city_key, district, room_type, guests, positioning)
        generate = st.button(
            "生成经营建议",
            type="primary",
            icon=":material/insights:",
            width="stretch",
            key="generate_decision",
        )

    if generate:
        result = recommend(city_key, district, room_type, guests, positioning)
        st.session_state["decision_result"] = result
        st.session_state["decision_result_signature"] = input_signature

    if st.session_state.get("decision_result_signature") != input_signature:
        st.session_state.pop("decision_result", None)

    result = st.session_state.get("decision_result")
    if result is None:
        st.info("设置上方房源参数后，点击“生成经营建议”即可获得定价区间、竞品分布与风险提示。")
        show_source("建议依据当前同类房源、价格分位、评论活动和社区供需结果生成。")
        return

    st.markdown("")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("可比房源", f"{result['comparable_count']:,}", help=result["comparison_level"], border=True)
    c2.metric("同类价格中位数", f"{result['price_median_local']:,.2f}", help=result["currency"] + "/晚", border=True)
    c3.metric("建议价格下沿", f"{result['suggested_price_low_local']:,.2f}", help=result["currency"] + "/晚", border=True)
    c4.metric("建议价格上沿", f"{result['suggested_price_high_local']:,.2f}", help=result["currency"] + "/晚", border=True)

    st.markdown("")
    left, right = st.columns([1.05, 1.15])
    with left, st.container(border=True):
        st.markdown(f"#### 经营判断 · {CITY_NAMES[city_key]} {format_neighbourhood(result['neighbourhood'])}")
        st.caption(f"社区供需定位：**{result['strategy']}** · 货币单位：**{result['currency']}/晚**")
        for warning in result["warnings"]:
            st.warning(warning)
        for explanation in result["explanations"]:
            st.markdown(f"- {explanation}")
        for counterfactual in result["counterfactuals"]:
            st.info(counterfactual)

        anomalies = isolation_forest_anomalies()
        if not anomalies.empty:
            dist_anom = anomalies[
                (anomalies["city_key"] == city_key) & (anomalies["neighbourhood"] == result["neighbourhood"])
            ]
            if not dist_anom.empty:
                top_cat = dist_anom["anomaly_category"].value_counts().index[0]
                st.warning(
                    f"孤立森林异常监控：该社区检出 {len(dist_anom)} 套多维异常房源（主要类型：{top_cat}），"
                    "定价时请避免参考极端挂牌价。"
                )

    with right, st.container(border=True):
        listings = listing_data()
        comparable = listings[
            (listings["city_key"] == city_key)
            & (listings["neighbourhood"] == result["neighbourhood"])
            & (listings["room_type"] == result["room_type"])
            & listings["price_clean"].notna()
        ]
        if not comparable.empty:
            fig = px.box(
                comparable,
                x="room_type_cn",
                y="price_clean",
                points="outliers",
                title="同社区同房型价格分布与建议区间",
                color_discrete_sequence=["#0F766E"],
            )
            fig.add_hrect(
                y0=result["suggested_price_low_local"],
                y1=result["suggested_price_high_local"],
                fillcolor="#0F766E",
                opacity=0.12,
                line_width=0,
            )
            fig.add_hline(
                y=result["suggested_price_low_local"],
                line_dash="dot",
                line_color="#0F766E",
                annotation_text="建议下沿",
            )
            fig.add_hline(
                y=result["suggested_price_high_local"],
                line_dash="dot",
                line_color="#E03A58",
                annotation_text="建议上沿",
            )
            fig.update_layout(
                showlegend=False,
                xaxis_title="",
                yaxis_title=f"{result['currency']}/晚",
                yaxis_tickformat=",",
            )
            render_chart(
                fig,
                key="decision_comparable_price",
                alt="当前社区同房型房源价格分布及建议价格上下沿",
                height=440,
            )
        else:
            st.info("该社区同房型样本较少，暂不绘制价格箱线图。")

    if result["market"]:
        with st.expander("展开查看社区供需原始参数", expanded=False):
            st.json(result["market"])

    st.caption(result["caveat"])
    show_source("建议逻辑逐项引用可比房源数量、价格分位数、评分、评论活动、社区供需指数及孤立森林异常结果。")


render()
