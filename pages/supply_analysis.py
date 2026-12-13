"""Market supply analysis page."""

from __future__ import annotations

import numpy as np
import plotly.express as px
import streamlit as st

from src.ui import (
    ROOM_COLORS,
    add_neighbourhood_boundaries,
    city_selector,
    currency_for,
    format_neighbourhood,
    listing_data,
    metric_card,
    page_header,
    render_chart,
    show_source,
)


def render() -> None:
    page_header(
        "市场供给分析",
        "按城市、社区、房型和价格区间交互式探索房源结构与空间分布",
        badge="面向平台区域运营",
        badge_tone="teal",
    )
    data = listing_data()

    with st.container(border=True):
        top_left, top_right = st.columns([1, 1.8])
        with top_left:
            city_key = city_selector("supply_city")
        if city_key is None:
            st.warning("请选择一个城市后继续。")
            return

        city = data[data["city_key"] == city_key].copy()
        districts = sorted(city["neighbourhood"].dropna().unique())
        room_types = sorted(city["room_type"].dropna().unique())
        room_labels = (
            city[["room_type", "room_type_cn"]]
            .drop_duplicates()
            .set_index("room_type")["room_type_cn"]
            .to_dict()
        )
        with top_right:
            selected_rooms = st.pills(
                "房型",
                room_types,
                format_func=lambda value: room_labels.get(value, value),
                selection_mode="multi",
                default=room_types,
                key="supply_rooms",
                wrap=True,
            ) or []

        filter_col, price_col = st.columns([1.25, 1])
        with filter_col:
            selected_districts = st.multiselect(
                "社区",
                districts,
                default=[],
                format_func=format_neighbourhood,
                placeholder="默认全部社区（可多选）",
                key="supply_districts",
                wrap=True,
            )
        valid_price = city["price_clean"].dropna()
        low = int(np.floor(valid_price.quantile(0.01))) if len(valid_price) else 0
        high = int(np.ceil(valid_price.quantile(0.99))) if len(valid_price) else 1
        with price_col:
            price_range = st.slider(
                f"清洗后价格区间（{currency_for(city_key)}/晚）",
                low,
                max(low + 1, high),
                (low, max(low + 1, high)),
                key="supply_price_range",
            )

    filtered = city[city["price_clean"].between(*price_range) | city["price_clean"].isna()]
    if selected_districts:
        filtered = filtered[filtered["neighbourhood"].isin(selected_districts)]
    if selected_rooms:
        filtered = filtered[filtered["room_type"].isin(selected_rooms)]

    if filtered.empty:
        st.warning("当前筛选条件没有房源，请调整社区、房型或价格区间。")
        show_source("Inside Airbnb 房源快照；价格为本币。")
        return

    unit = currency_for(city_key)
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("筛选后房源", f"{len(filtered):,}", "满足当前筛选条件")
    with c2:
        metric_card("房东数量", f"{filtered['host_key'].nunique():,}", "城市内 host_id 去重")
    with c3:
        metric_card(
            "价格中位数",
            f"{filtered['price_clean'].median():,.0f} {unit}" if filtered["price_clean"].notna().any() else "—",
            "每晚挂牌价中位数",
        )
    with c4:
        metric_card(
            "平均评分",
            f"{filtered['review_scores_rating'].mean():.2f}" if filtered["review_scores_rating"].notna().any() else "—",
            "样本非缺失评分均值",
        )

    st.markdown("")
    left, right = st.columns(2)
    with left, st.container(border=True):
        room_counts = filtered.groupby("room_type_cn", as_index=False).size().sort_values("size", ascending=False)
        max_rc = int(room_counts["size"].max())
        fig = px.bar(
            room_counts,
            x="room_type_cn",
            y="size",
            color="room_type_cn",
            color_discrete_map=ROOM_COLORS,
            text="size",
            title="筛选房源房型结构",
        )
        fig.update_traces(texttemplate="%{text:,}", textposition="outside", cliponaxis=False)
        fig.update_layout(
            showlegend=False,
            xaxis_title="",
            yaxis_title="房源数",
            yaxis_range=[0, max_rc * 1.18],
            yaxis_tickformat=",",
        )
        render_chart(fig, key="supply_room_structure", alt="当前筛选结果的各房型房源数量柱状图", height=360)

    with right, st.container(border=True):
        box_data = filtered[filtered["price_clean"].notna()]
        fig = px.box(
            box_data,
            x="room_type_cn",
            y="price_clean",
            color="room_type_cn",
            color_discrete_map=ROOM_COLORS,
            points="outliers",
            title=f"各房型价格分布（{unit}/晚）",
        )
        fig.update_layout(showlegend=False, xaxis_title="", yaxis_title=f"{unit}/晚", yaxis_tickformat=",")
        render_chart(fig, key="supply_price_distribution", alt="当前筛选结果中各房型每晚价格分布箱线图", height=360)

    c_rank, c_map = st.columns([1, 1.15])
    with c_rank, st.container(border=True):
        district = filtered.groupby("neighbourhood", as_index=False).agg(
            listing_count=("listing_key", "nunique"),
            median_price=("price_clean", "median"),
        )
        district = district.sort_values("listing_count", ascending=False).head(15).sort_values("listing_count")
        district["neighbourhood_label"] = district["neighbourhood"].map(format_neighbourhood)
        max_dc = int(district["listing_count"].max())
        fig = px.bar(
            district,
            x="listing_count",
            y="neighbourhood_label",
            orientation="h",
            text="listing_count",
            hover_data={"median_price": ":,.0f", "neighbourhood_label": False},
            labels={"listing_count": "房源数", "median_price": f"价格中位数({unit})"},
            title="热门供给社区 Top 15",
            color_discrete_sequence=["#0F766E"],
        )
        fig.update_traces(texttemplate="%{text:,}", textposition="outside", cliponaxis=False)
        fig.update_layout(xaxis_title="房源数", yaxis_title="", xaxis_range=[0, max_dc * 1.18], xaxis_tickformat=",")
        render_chart(fig, key="supply_district_ranking", alt="当前筛选结果中房源数量最高的社区排名", height=490)

    with c_map, st.container(border=True):
        map_data = filtered[filtered["coord_valid"]].copy()
        sampling_note = ""
        if len(map_data) > 4000:
            map_data = map_data.sample(4000, random_state=42)
            sampling_note = "地图抽样展示 4,000 套房源，上方统计图使用全部筛选样本。"

        if map_data.empty:
            st.info("当前筛选结果没有可用于地图展示的有效坐标。")
        else:
            map_data["neighbourhood_label"] = map_data["neighbourhood"].map(format_neighbourhood)
            try:
                fig = px.scatter_geo(
                    map_data,
                    lat="latitude",
                    lon="longitude",
                    color="room_type_cn",
                    hover_name="neighbourhood_label",
                    hover_data={"price_clean": ":,.2f", "review_scores_rating": ":.2f", "latitude": False, "longitude": False},
                    fitbounds="locations",
                    title="房源空间分布（本地社区边界）",
                    color_discrete_map=ROOM_COLORS,
                )
                add_neighbourhood_boundaries(fig, city_key)
                fig.update_layout(margin={"r": 0, "t": 44, "l": 0, "b": 0}, legend_title="房型")
                render_chart(
                    fig,
                    key="supply_listing_map",
                    alt="当前筛选房源在香港或新加坡社区边界内的空间分布",
                    height=490,
                    scroll_zoom=True,
                )
                if sampling_note:
                    st.caption(sampling_note)
            except Exception as exc:  # noqa: BLE001
                st.warning(f"地理图暂不可用，改用经纬度散点图。原因：{exc}")
                fig = px.scatter(
                    map_data,
                    x="longitude",
                    y="latitude",
                    color="room_type_cn",
                    hover_name="neighbourhood_label",
                    title="经纬度散点图",
                    color_discrete_map=ROOM_COLORS,
                )
                render_chart(fig, key="supply_listing_fallback", alt="当前筛选房源的经纬度散点分布", height=490)

    show_source("Inside Airbnb 房源快照；价格为本币，筛选条件会同步更新所有图表与地图。")


render()
