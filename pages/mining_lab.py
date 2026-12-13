"""Data mining lab page."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from src.ui import (
    CHART_COLORS,
    CITY_NAMES,
    add_neighbourhood_boundaries,
    city_selector,
    cluster_profiles,
    course_design_summary,
    currency_for,
    feature_importance,
    format_neighbourhood,
    format_room_type,
    isolation_forest_anomalies,
    isolation_forest_summary,
    llm_association_summary,
    load_csv,
    load_parquet,
    page_header,
    price_model_summary,
    render_chart,
    show_source,
    translate_feature,
)


def render() -> None:
    page_header(
        "数据挖掘实验室",
        "集中展示聚类、房价预测、空间聚类、房东集中度、孤立森林异常检测与关联规则实证",
        badge="面向数据分析师与课程答辩",
        badge_tone="slate",
    )

    with st.container(border=True):
        city_key = city_selector("mining_city")
    if city_key is None:
        st.warning("请选择一个城市后继续。")
        return
    city_name = CITY_NAMES[city_key]
    unit = currency_for(city_key)

    tabs = st.tabs([
        "经营类型聚类",
        "房价预测模型",
        "孤立森林异常检测",
        "关联规则与大模型",
        "DBSCAN 空间聚类",
        "房东集中度 HHI",
    ])

    with tabs[0]:
        profiles = cluster_profiles()
        profile = profiles[profiles["city_key"] == city_key]
        clusters = load_parquet("data/processed/fact_listing_clusters.parquet")
        city_clusters = clusters[clusters["city_key"] == city_key]

        c1, c2 = st.columns([1, 1.15])
        with c1, st.container(border=True):
            max_cluster = int(profile["listing_count"].max())
            fig = px.bar(
                profile,
                x="operating_type",
                y="listing_count",
                color="operating_type",
                color_discrete_sequence=CHART_COLORS,
                title=f"{city_name} K-Means 经营类型规模",
                text="listing_count",
            )
            fig.update_traces(texttemplate="%{text:,}", textposition="outside", cliponaxis=False)
            fig.update_layout(
                showlegend=False,
                xaxis_title="",
                yaxis_title="房源数",
                yaxis_range=[0, max_cluster * 1.18],
                yaxis_tickformat=",",
            )
            render_chart(fig, key="mining_cluster_sizes", alt=f"{city_name} K-Means 各经营类型房源规模", height=350)

        with c2, st.container(border=True):
            st.markdown("#### 聚类业务画像")
            display = profile[[
                "operating_type",
                "listing_count",
                "price_median_local",
                "reviews_median",
                "rating_mean",
                "minimum_nights_median",
                "availability_median",
                "entire_home_share",
            ]].copy()
            display.columns = ["经营类型", "房源数", f"价格中位数({unit})", "评论中位数", "评分均值", "最低晚数", "可订天数", "整套占比"]
            display["整套占比"] = (display["整套占比"] * 100).round(1).astype(str) + "%"
            st.dataframe(display, width="stretch", hide_index=True, height=220)

        with st.container(border=True):
            scatter = city_clusters[city_clusters["price_clean"].notna()].copy()
            fig = px.scatter(
                scatter,
                x="price_clean",
                y="number_of_reviews",
                color="operating_type",
                color_discrete_sequence=CHART_COLORS,
                log_x=True,
                title=f"{city_name}经营类型聚类分布（对数价格 vs 评论数）",
                opacity=0.55,
            )
            fig.update_layout(xaxis_title=f"{unit}/晚（对数刻度）", yaxis_title="累计评论数", legend_title="经营类型")
            render_chart(fig, key="mining_cluster_scatter", alt=f"{city_name}经营类型聚类在价格与评论数上的分布", height=440)

    with tabs[1]:
        summary = price_model_summary()
        model = next((item for item in summary["models"] if item["city_key"] == city_key), None)
        if model is None:
            st.warning("当前城市没有模型结果。")
        else:
            metrics = model["metrics"]
            best = model["best_model"]
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("最佳模型", best.replace("_", " ").title(), border=True)
            c2.metric("测试集 R² (log 价格)", f"{metrics[best]['r2_log']:.3f}", border=True)
            c3.metric("MAE (log 价格)", f"{metrics[best]['mae_log']:.3f}", border=True)
            c4.metric("RMSE (log 价格)", f"{metrics[best]['rmse_log']:.3f}", border=True)

            st.markdown("")
            with st.container(border=True):
                imp = feature_importance()
                imp = imp[imp["city_key"] == city_key].head(15).copy()
                imp["feature_cn"] = imp["feature"].map(translate_feature)
                imp = imp.sort_values("importance")
                max_imp = float(imp["importance"].max())
                fig = px.bar(
                    imp,
                    x="importance",
                    y="feature_cn",
                    orientation="h",
                    text="importance",
                    title=f"{city_name}随机森林房价关键驱动因素 Top 15",
                    color_discrete_sequence=["#0F766E"],
                )
                fig.update_traces(texttemplate="%{text:.1%}", textposition="outside", cliponaxis=False)
                fig.update_layout(
                    xaxis_title="特征重要性占比",
                    yaxis_title="",
                    xaxis_tickformat=".0%",
                    xaxis_range=[0, max_imp * 1.18],
                )
                render_chart(fig, key="mining_price_importance", alt=f"{city_name}随机森林房价模型特征重要性前十五项", height=460)
                st.caption("模型目标为 log1p(挂牌价)；结果反映挂牌价格的统计关联，不代表成交价或因果关系。")

    with tabs[2]:
        iforest = isolation_forest_summary()
        anomalies = isolation_forest_anomalies()
        if not iforest or anomalies.empty:
            st.info("尚未生成孤立森林异常检测结果，请先运行 `python -m src.isolation_forest_analysis`。")
        else:
            m = iforest.get("metrics", {}).get(city_key, {})
            u = iforest.get("univariate_comparison", {}).get(city_key, {})
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("检出异常房源", f"{m.get('anomaly_count', 0):,}", border=True)
            c2.metric("异常检出率", f"{m.get('anomaly_rate', 0) * 100:.2f}%", border=True)
            c3.metric("异常判定阈值", f"{m.get('threshold_score', 0):.4f}", border=True)
            c4.metric("仅多维算法独有发现", f"{u.get('only_iforest_multivariate', 0):,} 套", border=True)

            st.markdown("")
            city_anom = anomalies[anomalies["city_key"] == city_key].copy()
            city_anom["neighbourhood_label"] = city_anom["neighbourhood"].map(format_neighbourhood)
            left, right = st.columns([1, 1.25])
            with left, st.container(border=True):
                cat_df = city_anom["anomaly_category"].value_counts().reset_index()
                cat_df.columns = ["异常类型", "房源数"]
                cat_df = cat_df.sort_values("房源数")
                max_cat = int(cat_df["房源数"].max())
                fig = px.bar(
                    cat_df,
                    x="房源数",
                    y="异常类型",
                    orientation="h",
                    color="异常类型",
                    color_discrete_sequence=CHART_COLORS,
                    title=f"{city_name}异常房源类型构成",
                    text="房源数",
                )
                fig.update_traces(texttemplate="%{text:,}", textposition="outside", cliponaxis=False)
                fig.update_layout(showlegend=False, xaxis_title="房源数", yaxis_title="", xaxis_range=[0, max_cat * 1.2])
                render_chart(fig, key="mining_iforest_categories", alt=f"{city_name}孤立森林异常房源类型分布", height=360)

            with right, st.container(border=True):
                fig = px.scatter(
                    city_anom,
                    x="price_local",
                    y="anomaly_score",
                    color="anomaly_category",
                    color_discrete_sequence=CHART_COLORS,
                    log_x=True,
                    hover_name="neighbourhood_label",
                    hover_data={"price_local": ":,.0f", "minimum_nights": True, "availability_365": True, "primary_driver": True},
                    title=f"{city_name}异常评分与挂牌价分布",
                )
                threshold = m.get("threshold_score")
                if threshold:
                    fig.add_hline(y=threshold, line_dash="dash", line_color="#E03A58", annotation_text=f"异常阈值 ({threshold:.4f})")
                fig.update_layout(xaxis_title=f"{unit}/晚（对数刻度）", yaxis_title="孤立森林异常分", legend_title="异常类型")
                render_chart(fig, key="mining_iforest_scatter", alt=f"{city_name}孤立森林异常评分与价格散点图", height=360)

            with st.container(border=True):
                st.markdown("#### 典型异常房源清单（按异常评分降序 Top 20）")
                show_cols = city_anom.sort_values("anomaly_score", ascending=False).head(20)[[
                    "neighbourhood_label",
                    "room_type",
                    "price_local",
                    "accommodates",
                    "minimum_nights",
                    "availability_365",
                    "number_of_reviews",
                    "anomaly_score",
                    "anomaly_category",
                    "primary_driver",
                ]].copy()
                show_cols["room_type"] = show_cols["room_type"].map(format_room_type)
                show_cols.columns = ["社区", "房型", f"挂牌价({unit})", "可住人数", "最低晚数", "年可订天", "累计评论", "异常分", "异常类型", "首要偏离维度"]
                st.dataframe(
                    show_cols,
                    width="stretch",
                    hide_index=True,
                    height=340,
                    column_config={
                        f"挂牌价({unit})": st.column_config.NumberColumn(format="%.0f"),
                        "最低晚数": st.column_config.NumberColumn(format="%.0f"),
                        "异常分": st.column_config.NumberColumn(format="%.4f"),
                    },
                )

    with tabs[3]:
        cd = course_design_summary()
        llm = llm_association_summary()
        chapter_key = "chapter4_hk" if city_key == "hong-kong" else "chapter5_sg"
        assoc = cd.get(chapter_key, {}).get("association", {})
        top_rules = assoc.get("top_rules", [])

        with st.container(border=True):
            st.markdown(f"#### {city_name}设施共现关联规则 Top 10（FP-Growth）")
            if top_rules:
                rules_df = pd.DataFrame(top_rules[:10])[["antecedent", "consequent", "support", "confidence", "lift"]].copy()
                rules_df.columns = ["前件设施组合", "后件设施组合", "支持度", "置信度", "提升度 (Lift)"]
                st.dataframe(
                    rules_df,
                    width="stretch",
                    hide_index=True,
                    height=320,
                    column_config={
                        "支持度": st.column_config.NumberColumn(format="%.4f"),
                        "置信度": st.column_config.NumberColumn(format="%.4f"),
                        "提升度 (Lift)": st.column_config.NumberColumn(format="%.3f"),
                    },
                )
            else:
                st.info("暂无当前城市的关联规则结果。")

        if llm:
            with st.container(border=True):
                st.markdown("#### 大模型零代码关联挖掘 vs 精确算法对照实证（第 8 章）")
                l1, l2, l3, l4 = st.columns(4)
                l1.metric("上下文抽样事务", f"{llm.get('context_sample_size', 0)} 条", border=True)
                l2.metric("精确规则总数", f"{llm.get('exact_total_rules', 0)} 条", border=True)
                l3.metric("置信度平均绝对误差", f"{llm.get('mean_confidence_abs_error', 0):.4f}", border=True)
                l4.metric("提升度平均绝对误差", f"{llm.get('mean_lift_abs_error', 0):.4f}", border=True)

                comp = pd.DataFrame(llm.get("rule_comparison", []))
                if not comp.empty:
                    comp_show = comp[["rule", "llm_confidence", "exact_confidence", "llm_lift", "exact_lift", "conf_abs_error"]].copy()
                    comp_show.columns = ["规则", "大模型置信度", "精确置信度", "大模型提升度", "精确提升度", "置信度误差"]
                    st.dataframe(comp_show, width="stretch", hide_index=True, height=280)

    with tabs[4]:
        spatial = load_csv("outputs/tables/spatial_cluster_summary.csv")
        spatial = spatial[spatial["city_key"] == city_key]
        points = load_parquet(
            "data/processed/fact_listing_spatial.parquet",
            columns=["city_key", "latitude", "longitude", "spatial_cluster", "spatial_cluster_label", "price_clean", "neighbourhood"],
        )
        points = points[(points["city_key"] == city_key) & points["latitude"].notna() & points["longitude"].notna()].copy()
        if len(points) > 4000:
            points = points.sample(4000, random_state=42)
        points["neighbourhood_label"] = points["neighbourhood"].map(format_neighbourhood)

        with st.container(border=True):
            try:
                fig = px.scatter_geo(
                    points,
                    lat="latitude",
                    lon="longitude",
                    color="spatial_cluster_label",
                    color_discrete_sequence=CHART_COLORS,
                    hover_name="neighbourhood_label",
                    hover_data={"price_clean": ":,.2f", "latitude": False, "longitude": False},
                    fitbounds="locations",
                    title=f"{city_name} DBSCAN 空间集聚分布",
                )
                add_neighbourhood_boundaries(fig, city_key)
                fig.update_layout(margin={"r": 0, "t": 44, "l": 0, "b": 0}, legend_title="空间簇")
                render_chart(fig, key="mining_spatial_map", alt=f"{city_name}房源在社区边界内的 DBSCAN 空间聚类图", height=500, scroll_zoom=True)
            except Exception as exc:  # noqa: BLE001
                st.warning(f"地理图暂不可用，改用经纬度散点图：{exc}")
                fallback = px.scatter(points, x="longitude", y="latitude", color="spatial_cluster_label", title="经纬度散点图")
                render_chart(fallback, key="mining_spatial_fallback", alt=f"{city_name}房源空间聚类经纬度散点图", height=500)

        with st.expander("展开查看空间聚类簇统计表", expanded=False):
            spatial_show = spatial[[
                "spatial_cluster",
                "listing_count",
                "top_district",
                "top_district_share",
                "median_price_local",
                "mean_rating",
            ]].copy()
            spatial_show["top_district"] = spatial_show["top_district"].map(format_neighbourhood)
            spatial_show["top_district_share"] = (spatial_show["top_district_share"] * 100).round(1)
            spatial_show.columns = ["簇编号", "房源数", "核心社区", "核心社区占比", f"价格中位数({unit})", "平均评分"]
            st.dataframe(
                spatial_show,
                width="stretch",
                hide_index=True,
                column_config={
                    "核心社区占比": st.column_config.NumberColumn(format="%.1f%%"),
                    f"价格中位数({unit})": st.column_config.NumberColumn(format="%.0f"),
                    "平均评分": st.column_config.NumberColumn(format="%.2f"),
                },
            )

    with tabs[5]:
        district = load_csv("outputs/tables/host_competition_district.csv")
        district = district[district["city_key"] == city_key].sort_values("hhi", ascending=False).copy()
        district["neighbourhood_label"] = district["neighbourhood"].map(format_neighbourhood)
        with st.container(border=True):
            top_hhi = district.head(15).sort_values("hhi")
            max_hhi = float(top_hhi["hhi"].max())
            fig = px.bar(
                top_hhi,
                x="hhi",
                y="neighbourhood_label",
                orientation="h",
                text="hhi",
                hover_data={"listing_count": True, "host_count": True, "gini": ":.3f", "neighbourhood_label": False},
                labels={"hhi": "HHI 指数", "listing_count": "房源数", "host_count": "房东数", "gini": "Gini 系数"},
                title=f"{city_name}社区房东集中度 HHI Top 15",
                color_discrete_sequence=["#E03A58"],
            )
            fig.update_traces(texttemplate="%{text:.3f}", textposition="outside", cliponaxis=False)
            fig.update_layout(xaxis_title="赫芬达尔指数 (HHI)", yaxis_title="", xaxis_range=[0, max_hhi * 1.18])
            render_chart(fig, key="mining_host_concentration", alt=f"{city_name}社区房东集中度 HHI 排名", height=480)

        with st.expander("展开查看各社区 HHI 与 Gini 明细", expanded=False):
            district_show = district[[
                "neighbourhood_label",
                "listing_count",
                "host_count",
                "hhi",
                "gini",
                "professional_listing_share",
            ]].copy()
            district_show["professional_listing_share"] = (district_show["professional_listing_share"] * 100).round(1)
            district_show.columns = ["社区", "房源数", "房东数", "HHI 指数", "Gini 系数", "专业房东房源占比"]
            st.dataframe(
                district_show,
                width="stretch",
                hide_index=True,
                column_config={
                    "HHI 指数": st.column_config.NumberColumn(format="%.4f"),
                    "Gini 系数": st.column_config.NumberColumn(format="%.4f"),
                    "专业房东房源占比": st.column_config.NumberColumn(format="%.1f%%"),
                },
            )
            st.caption("HHI 与 Gini 仅反映平台房源在房东之间的集中程度，不代表真实市场垄断结论。")

    show_source("K-Means、随机森林、孤立森林、FP-Growth、DBSCAN 与 HHI 结果均由项目代码基于真实数据生成，详见 outputs/tables。")


render()
