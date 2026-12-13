"""Demand attention analysis page."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from src.ui import (
    CITY_COLORS,
    CITY_NAMES,
    insight_banner,
    metric_card,
    page_header,
    render_chart,
    show_source,
    trends_cross_city,
    trends_monthly,
    trends_review_correlation,
    trends_seasonality,
    trends_series_metrics,
    trends_status,
    trends_top_queries,
)

GROUP_NAMES = {"tourism": "旅游", "accommodation": "住宿", "airbnb": "Airbnb"}


def _format_facet_labels(fig, labels: dict[str, str]) -> None:
    for annotation in fig.layout.annotations:
        if "=" in annotation.text:
            value = annotation.text.split("=", 1)[1]
            annotation.text = labels.get(value, value)


def render() -> None:
    page_header(
        "需求关注分析",
        "结合 Google Trends 搜索热度与评论活跃度，识别旅游旺季与双城需求节奏",
        badge="面向市场与需求分析",
        badge_tone="teal",
    )
    status = trends_status()
    parsed = [item for item in status if item.get("status") == "parsed"]
    if not parsed:
        st.warning("Google Trends 尚未解析。请到“数据管理中心”运行解析。")
        st.dataframe(pd.DataFrame(status), width="stretch", hide_index=True)
        return

    with st.container(border=True):
        selected_groups = st.pills(
            "搜索主题",
            options=list(GROUP_NAMES),
            format_func=lambda value: GROUP_NAMES[value],
            selection_mode="multi",
            default=list(GROUP_NAMES),
            key="demand_keyword_groups",
            wrap=True,
        ) or []
    if not selected_groups:
        st.warning("请至少选择一个搜索主题。")
        return

    monthly = trends_monthly()
    series_metrics = trends_series_metrics()
    seasonality = trends_seasonality()
    correlation = trends_review_correlation()
    cross_city = trends_cross_city()
    top_queries = trends_top_queries()

    monthly = monthly[monthly["keyword_group"].isin(selected_groups)].copy()
    series_metrics = series_metrics[series_metrics["keyword_group"].isin(selected_groups)].copy()
    seasonality = seasonality[seasonality["keyword_group"].isin(selected_groups)].copy()
    correlation = correlation[correlation["keyword_group"].isin(selected_groups)].copy()
    cross_city = cross_city[cross_city["keyword_group"].isin(selected_groups)].copy()

    if monthly.empty:
        st.warning("当前搜索主题没有可展示的趋势数据。")
        return

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("真实序列", f"{series_metrics['source_file'].nunique()}", "Google Trends 独立导出")
    with c2:
        metric_card("月度观测", f"{len(monthly):,}", f"{monthly['date'].min()} 至 {monthly['date'].max()}")
    with c3:
        metric_card("缺失值", f"{int(monthly['interest_index'].isna().sum())}", "原始序列未插值")
    with c4:
        metric_card("城市对照", f"{len(cross_city)}", "标准化水平与月度变化")

    insight_banner(
        "口径说明",
        [
            "各 Google Trends 文件独立归一化至 0–100，跨城趋势采用每条序列的 <strong>z-score</strong> 比较。",
            "搜索热度与评论活动相关性采用 <strong>一阶月度差分</strong>，避免共同趋势导致的虚假高相关。",
        ],
    )

    series_city = monthly[monthly["city_key"].isin(CITY_NAMES)].copy()
    chart_height = max(320, 220 * len(selected_groups))

    with st.container(border=True):
        fig = px.line(
            series_city,
            x="date",
            y="z_score",
            color="city_name",
            line_dash="city_name",
            facet_row="keyword_group",
            category_orders={"keyword_group": selected_groups},
            color_discrete_map=CITY_COLORS,
            labels={
                "date": "日期",
                "z_score": "标准化搜索兴趣",
                "city_name": "城市",
                "keyword_group": "搜索主题",
            },
            title="香港与新加坡标准化搜索趋势（z-score）",
        )
        fig.add_hline(y=0, line_dash="dot", line_color="#94A3B8")
        _format_facet_labels(fig, GROUP_NAMES)
        fig.update_xaxes(title_text="日期")
        fig.update_yaxes(title_text="z-score")
        fig.update_layout(legend_title_text="城市", hovermode="x unified")
        render_chart(
            fig,
            key="demand_standardized_trends",
            alt="按旅游、住宿和 Airbnb 搜索主题分面的香港与新加坡标准化趋势",
            height=chart_height,
        )

    c_left, c_right = st.columns(2)
    with c_left, st.container(border=True):
        seasonality["group_name"] = seasonality["keyword_group"].map(GROUP_NAMES)
        fig = px.line(
            seasonality,
            x="month",
            y="mean_interest",
            color="city_name",
            line_dash="city_name",
            symbol="city_name",
            facet_row="group_name",
            color_discrete_map=CITY_COLORS,
            labels={
                "month": "月份",
                "mean_interest": "平均热度",
                "city_name": "城市",
                "group_name": "搜索主题",
            },
            title="完整年份（2022–2025）月度季节性",
        )
        _format_facet_labels(fig, GROUP_NAMES)
        fig.update_xaxes(dtick=1, title="月份")
        fig.update_yaxes(title_text="平均热度")
        fig.update_layout(legend_title_text="城市", hovermode="x unified")
        render_chart(
            fig,
            key="demand_seasonality",
            alt="香港与新加坡不同搜索主题在十二个月中的平均搜索兴趣",
            height=chart_height,
        )

    with c_right, st.container(border=True):
        change_corr = correlation[correlation["series_mode"] == "month_over_month_change"].copy()
        if not change_corr.empty:
            fig = px.line(
                change_corr,
                x="lag_months",
                y="pearson_r",
                color="city_name",
                line_dash="city_name",
                symbol="city_name",
                facet_row="keyword_group",
                color_discrete_map=CITY_COLORS,
                labels={
                    "lag_months": "滞后月数",
                    "pearson_r": "Pearson r",
                    "city_name": "城市",
                    "keyword_group": "搜索主题",
                },
                title="月度变化相关（滞后 0–3 月）",
            )
            fig.add_hline(y=0, line_dash="dot", line_color="#94A3B8")
            _format_facet_labels(fig, GROUP_NAMES)
            fig.update_xaxes(title_text="滞后月数")
            fig.update_yaxes(title_text="Pearson r")
            fig.update_layout(legend_title_text="城市")
            render_chart(
                fig,
                key="demand_review_correlation",
                alt="Google Trends 月度变化与评论活动变化在不同滞后月份上的相关系数",
                height=chart_height,
            )

    if not top_queries.empty:
        with st.container(border=True):
            top = top_queries.sort_values("search_interest", ascending=False).head(12).sort_values("search_interest")
            fig = px.bar(
                top,
                x="search_interest",
                y="query",
                orientation="h",
                text="search_interest",
                title="全球 Airbnb 相关搜索词 Top 12",
                color_discrete_sequence=["#2563EB"],
            )
            fig.update_traces(texttemplate="%{text}", textposition="outside", cliponaxis=False)
            fig.update_layout(showlegend=False, xaxis_title="相对搜索热度（0–100）", yaxis_title="", xaxis_range=[0, 114])
            render_chart(fig, key="demand_top_queries", alt="全球 Airbnb 相关搜索词按搜索兴趣排序的前十二项", height=400)

    with st.expander("展开查看相关性与跨城市明细数据表", expanded=False):
        if not cross_city.empty:
            st.markdown("**跨城市对照表**")
            display = cross_city[["group_name", "series_mode", "n_months", "pearson_r_standardized", "pearson_p", "spearman_rho_standardized", "spearman_p"]].copy()
            display["series_mode"] = display["series_mode"].map({"level": "水平", "month_over_month_change": "月度变化"})
            display.columns = ["搜索主题", "序列模式", "样本月数", "Pearson r", "Pearson p", "Spearman ρ", "Spearman p"]
            st.dataframe(
                display,
                width="stretch",
                hide_index=True,
                height=220,
                column_config={
                    "Pearson r": st.column_config.NumberColumn(format="%.3f"),
                    "Pearson p": st.column_config.NumberColumn(format="%.4f"),
                    "Spearman ρ": st.column_config.NumberColumn(format="%.3f"),
                    "Spearman p": st.column_config.NumberColumn(format="%.4f"),
                },
            )
        if not change_corr.empty:
            st.markdown("**滞后相关性明细**")
            corr_show = change_corr[["city_name", "keyword_group", "lag_months", "n_months", "pearson_r", "pearson_p", "spearman_rho", "spearman_p"]].copy()
            corr_show["keyword_group"] = corr_show["keyword_group"].map(GROUP_NAMES)
            corr_show.columns = ["城市", "搜索主题", "滞后月数", "样本月数", "Pearson r", "Pearson p", "Spearman ρ", "Spearman p"]
            st.dataframe(
                corr_show,
                width="stretch",
                hide_index=True,
                height=220,
                column_config={
                    "Pearson r": st.column_config.NumberColumn(format="%.3f"),
                    "Pearson p": st.column_config.NumberColumn(format="%.4f"),
                    "Spearman ρ": st.column_config.NumberColumn(format="%.3f"),
                    "Spearman p": st.column_config.NumberColumn(format="%.4f"),
                },
            )

    show_source("Google Trends 为相对搜索兴趣指数，不代表真实订单量；评论数量为需求活动代理，不代表入住人数。")


render()
