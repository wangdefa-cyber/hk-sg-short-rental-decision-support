"""Generate a standalone ECharts dashboard with embedded real analysis results."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import CHARTS_DIR, PROCESSED_DIR, TABLES_DIR
from src.ui import NEIGHBOURHOOD_CN

ECHARTS_DIR = CHARTS_DIR / "echarts"
CITY_NAMES = {"hong-kong": "香港", "singapore": "新加坡"}
COLORS = ["#0F766E", "#E03A58", "#2563EB", "#D97706", "#7C3AED"]


def _fmt_district(name: str) -> str:
    cn = NEIGHBOURHOOD_CN.get(str(name))
    return f"{name}（{cn}）" if cn else str(name)


def _box_stats(values: pd.Series) -> list[float]:
    values = pd.to_numeric(values, errors="coerce").dropna().to_numpy()
    if values.size == 0:
        return [0, 0, 0, 0, 0]
    q1, median, q3 = np.quantile(values, [0.25, 0.5, 0.75])
    iqr = q3 - q1
    low = values[values >= q1 - 1.5 * iqr]
    high = values[values <= q3 + 1.5 * iqr]
    return [float(low.min() if low.size else values.min()), float(q1), float(median), float(q3), float(high.max() if high.size else values.max())]


def _prepare_data() -> dict:
    city = pd.read_parquet(PROCESSED_DIR / "dim_city.parquet")
    room = pd.read_csv(TABLES_DIR / "room_type_summary.csv")
    district = pd.read_csv(TABLES_DIR / "district_spatial_summary.csv")
    host = pd.read_csv(TABLES_DIR / "host_type_summary.csv")
    fact = pd.read_parquet(PROCESSED_DIR / "fact_listing_snapshot.parquet")
    dim = pd.read_parquet(PROCESSED_DIR / "dim_listing.parquet")
    listings = dim.merge(fact, on=["listing_key", "city_key", "snapshot_date"], how="inner")
    clusters = pd.read_parquet(PROCESSED_DIR / "fact_listing_clusters.parquet")
    supply = pd.read_csv(TABLES_DIR / "supply_demand_district.csv")
    reviews = pd.read_csv(TABLES_DIR / "review_monthly_by_city.csv")

    rental_price = listings[["city_key", "room_type_cn", "price_clean", "review_scores_rating", "number_of_reviews"]].dropna(subset=["price_clean"]).copy()
    rental_price["city_name"] = rental_price["city_key"].map(CITY_NAMES)
    boxes = []
    box_labels = []
    for city_key in tuple(CITY_NAMES):
        for room_type in ["整套房源", "独立房间", "合住房间", "酒店房间"]:
            values = rental_price[(rental_price["city_key"] == city_key) & (rental_price["room_type_cn"] == room_type)]["price_clean"]
            if len(values) >= 10:
                box_labels.append(f"{CITY_NAMES[city_key]}-{room_type}")
                boxes.append(_box_stats(values))

    top_district = district.sort_values(["city_key", "median_price_local"], ascending=[True, False]).groupby("city_key").head(10)
    raw_heat_cats = sorted(top_district["neighbourhood"].unique().tolist())
    heat_categories = [_fmt_district(x) for x in raw_heat_cats]
    heat_data = []
    for y, city_key in enumerate(CITY_NAMES):
        subset = top_district[top_district["city_key"] == city_key]
        for _, row in subset.iterrows():
            heat_data.append([raw_heat_cats.index(row["neighbourhood"]), y, round(float(row["median_price_local"]), 2)])

    scatter_sample = rental_price.sample(min(len(rental_price), 5000), random_state=42)
    scatter = [
        [round(float(row.price_clean), 2), round(float(row.review_scores_rating), 3), CITY_NAMES[row.city_key], row.room_type_cn]
        for row in scatter_sample.itertuples()
        if pd.notna(row.review_scores_rating)
    ]
    cluster_points = clusters.dropna(subset=["price_clean", "review_scores_rating"]).copy()
    cluster_points = cluster_points.sample(min(len(cluster_points), 5000), random_state=42)
    cluster_series = []
    for operating_type, group in cluster_points.groupby("operating_type"):
        cluster_series.append(
            {
                "name": operating_type,
                "data": [
                    [round(float(r.price_clean), 2), round(float(r.number_of_reviews or 0), 2), CITY_NAMES[r.city_key]]
                    for r in group.itertuples()
                ],
            }
        )

    supply_series = []
    for strategy, group in supply.groupby("market_strategy"):
        supply_series.append(
            {
                "name": strategy,
                "data": [
                    [round(float(r.supply_index), 4), round(float(r.demand_index), 4), _fmt_district(r.neighbourhood), CITY_NAMES[r.city_key], int(r.listing_count)]
                    for r in group.itertuples()
                ],
            }
        )

    review_series = []
    for city_key, group in reviews.groupby("city_key"):
        group = group.sort_values("year_month")
        review_series.append({"name": CITY_NAMES[city_key], "data": [[r.year_month, int(r.review_count)] for r in group.itertuples()]})

    trends_monthly = pd.read_csv(TABLES_DIR / "google_trends_monthly.csv")
    top_queries = pd.read_csv(TABLES_DIR / "google_trends_top_queries.csv")
    trends_series = []
    if not trends_monthly.empty:
        for (city_key, group, keyword), part in trends_monthly.groupby(["city_key", "keyword_group", "keyword"]):
            part = part.sort_values("year_month")
            trends_series.append(
                {
                    "city_key": city_key,
                    "city_name": CITY_NAMES.get(city_key, "全球"),
                    "keyword_group": group,
                    "keyword": keyword,
                    "data": [[r.year_month, round(float(r.z_score), 4)] for r in part.itertuples()],
                }
            )
    top_queries_records = []
    if not top_queries.empty:
        top_queries_records = top_queries.sort_values("search_interest", ascending=False).head(12)[
            ["query", "search_interest", "increase_percent"]
        ].to_dict("records")

    host_pivot = host.pivot(index="host_type", columns="city_name", values="listing_count").fillna(0)
    city_data = city.set_index("city_key")
    radar_max = [
        float(city_data["listing_count"].max()),
        float(city_data["host_count"].max()),
        1.0,
        5.0,
        float(city_data["professional_host_share"].max()),
    ]
    radar_values = [
        [
            float(city_data.loc[key, "listing_count"]),
            float(city_data.loc[key, "host_count"]),
            float(city_data.loc[key, "entire_home_share"]),
            float(city_data.loc[key, "review_score_mean"]),
            float(city_data.loc[key, "professional_host_share"]),
        ]
        for key in CITY_NAMES
    ]

    district_out = district[["city_name", "neighbourhood", "listing_density_per_km2", "median_price_local", "listing_count"]].copy()
    district_out["neighbourhood"] = district_out["neighbourhood"].map(_fmt_district)

    return {
        "source": "Inside Airbnb 2026-09 快照；Google Trends 2021-11 至 2026-11 月度导出",
        "city_names": list(CITY_NAMES.values()),
        "city_counts": city[["city_name", "listing_count", "host_count", "price_median_local", "review_score_mean"]].to_dict("records"),
        "room": room[["city_name", "room_type_cn", "listing_count", "room_type_share"]].to_dict("records"),
        "box_labels": box_labels,
        "boxes": boxes,
        "district": district_out.to_dict("records"),
        "heat_categories": heat_categories,
        "heat_data": heat_data,
        "monthly_reviews": review_series,
        "host": host_pivot.reset_index().to_dict("records"),
        "scatter": scatter,
        "cluster_series": cluster_series,
        "supply_series": supply_series,
        "radar_indicators": [
            {"name": "房源数量", "max": radar_max[0]},
            {"name": "房东数量", "max": radar_max[1]},
            {"name": "整套房源占比", "max": 1},
            {"name": "平均评分", "max": 5},
            {"name": "专业房东占比", "max": 1},
        ],
        "radar_values": [{"name": name, "value": values} for name, values in zip(CITY_NAMES.values(), radar_values)],
        "trends_status": json.loads((TABLES_DIR / "google_trends_status.json").read_text(encoding="utf-8")),
        "trends_series": trends_series,
        "top_queries": top_queries_records,
    }


def run() -> Path:
    ECHARTS_DIR.mkdir(parents=True, exist_ok=True)
    data = _prepare_data()
    data_json = json.dumps(data, ensure_ascii=False)
    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>香港与新加坡短租市场分析 · ECharts 交互看板</title>
<style>
  :root {{ --bg:#F8FAFC; --panel:#FFFFFF; --text:#0F172A; --muted:#64748B; --border:#E2E8F0; --accent:#E03A58; --teal:#0F766E; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--text); font-family:"Inter","Microsoft YaHei","Segoe UI",sans-serif; }}
  header {{ padding:26px 36px 20px; background:linear-gradient(135deg,#FFF1F2 0%,#FFFFFF 48%,#F0FDFA 100%); border-bottom:1px solid var(--border); }}
  .eyebrow {{ display:inline-block; font-size:11px; font-weight:700; letter-spacing:0.08em; color:var(--accent); background:#FFE4E6; padding:3px 10px; border-radius:999px; margin-bottom:8px; }}
  h1 {{ margin:0 0 6px; font-size:26px; font-weight:750; letter-spacing:-0.01em; color:var(--text); }}
  .sub {{ color:var(--muted); font-size:13.5px; }}
  .grid {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:18px; padding:22px 28px 40px; max-width:1440px; margin:0 auto; }}
  .card {{ background:var(--panel); border:1px solid var(--border); border-radius:14px; overflow:hidden; box-shadow:0 1px 3px rgba(15,23,42,.05); }}
  .card.full {{ grid-column:1 / -1; }}
  .card h2 {{ font-size:15.5px; font-weight:700; margin:0; padding:16px 18px 4px; color:var(--text); }}
  .note {{ color:var(--muted); font-size:12px; padding:2px 18px 10px; }}
  .chart {{ width:100%; height:350px; }}
  .chart.tall {{ height:450px; }}
  @media (max-width:1100px) {{ .grid {{ grid-template-columns:1fr; }} .card.full {{ grid-column:auto; }} }}
</style>
<script src="echarts.min.js"></script>
</head>
<body>
<header>
  <div class="eyebrow">ECHARTS INTERACTIVE DASHBOARD</div>
  <h1>香港与新加坡短租市场多维分析看板</h1>
  <div class="sub">城市短租平台供需匹配与经营决策支持系统 · Inside Airbnb 2026-09 快照 · Google Trends 2021-11 至 2026-11</div>
</header>
<div class="grid">
  <section class="card" id="secTop"><h2>房源总量对比</h2><div class="note">单位：套；来源：Inside Airbnb</div><div id="cityBar" class="chart"></div></section>
  <section class="card"><h2>房型结构占比</h2><div class="note">单位：套与占比；左环香港、右环新加坡</div><div id="roomPie" class="chart"></div></section>
  <section class="card"><h2>清洗后价格分布</h2><div class="note">单位：本币/晚；香港 HKD、新加坡 SGD；箱线图隐藏须外极端值</div><div id="priceBox" class="chart tall"></div></section>
  <section class="card"><h2>社区房源密度 Top 20</h2><div class="note">单位：套/平方公里；中英社区对照</div><div id="densityBar" class="chart tall"></div></section>
  <section class="card full"><h2>高价社区价格中位数热力图</h2><div class="note">单位：本币/晚；每个城市展示价格中位数最高的 10 个社区</div><div id="priceHeat" class="chart"></div></section>
  <section class="card"><h2>月度评论活跃度</h2><div class="note">单位：条/月；评论量是需求活动代理，不是订单量</div><div id="reviewLine" class="chart"></div></section>
  <section class="card"><h2>房东经营规模结构</h2><div class="note">单位：套；按房源持有数量划分房东类型</div><div id="hostBar" class="chart"></div></section>
  <section class="card" id="secTrends"><h2>旅游搜索兴趣（标准化 z-score）</h2><div class="note">红实线圆点为香港，深青虚线方点为新加坡</div><div id="trendsTourism" class="chart"></div></section>
  <section class="card"><h2>住宿搜索兴趣（标准化 z-score）</h2><div class="note">香港 hotel 与新加坡 hotel；仅比较标准化趋势</div><div id="trendsHotel" class="chart"></div></section>
  <section class="card"><h2>Airbnb 搜索兴趣（标准化 z-score）</h2><div class="note">香港、新加坡与全球 Airbnb；各序列独立归一化导出</div><div id="trendsAirbnb" class="chart"></div></section>
  <section class="card"><h2>全球 Airbnb 相关搜索词 Top 12</h2><div class="note">按相对搜索热度（0–100）排序</div><div id="topQueries" class="chart"></div></section>
  <section class="card" id="secBottom"><h2>价格与评分关系</h2><div class="note">单位：本币/晚与评分；仅展示真实有效价格样本</div><div id="priceScatter" class="chart"></div></section>
  <section class="card"><h2>K-Means 经营类型聚类</h2><div class="note">单位：本币/晚与累计评论数；数据驱动聚类画像</div><div id="clusterScatter" class="chart"></div></section>
  <section class="card full"><h2>社区供需匹配四象限</h2><div class="note">S、D 为城市内百分位指数；M=D/(S+ε)，气泡大小表示社区房源数</div><div id="supplyScatter" class="chart tall"></div></section>
  <section class="card full"><h2>双城综合结构雷达对比</h2><div class="note">用于规模、房东与评分结构对比；价格因币种不同不纳入跨城雷达</div><div id="cityRadar" class="chart"></div></section>
</div>
<script>
const DATA = {data_json};
const PALETTE = ['#0F766E', '#E03A58', '#2563EB', '#D97706', '#7C3AED', '#0891B2'];
const CITY_COL = {{ '香港': '#E03A58', '新加坡': '#0F766E', '全球': '#2563EB' }};
const STRAT_COL = {{ '潜在机会区': '#0F766E', '竞争成熟区': '#2563EB', '供给压力区': '#E03A58', '谨慎观察区': '#D97706' }};
const axisStyle = {{ axisLine: {{ lineStyle: {{ color: '#CBD5E1' }} }}, axisLabel: {{ color: '#475569' }}, splitLine: {{ lineStyle: {{ color: '#F1F5F9' }} }}, nameTextStyle: {{ color: '#64748B' }} }};
const theme = {{
  aria: {{ enabled: true }},
  color: PALETTE,
  textStyle: {{ color: '#1E293B', fontFamily: 'Inter, Microsoft YaHei, sans-serif' }},
  title: {{ textStyle: {{ color: '#0F172A' }} }},
  legend: {{ textStyle: {{ color: '#334155' }} }},
  tooltip: {{ backgroundColor: '#FFFFFF', borderColor: '#CBD5E1', borderWidth: 1, textStyle: {{ color: '#0F172A' }} }}
}};
const charts = [];
function init(id, option) {{
  const chart = echarts.init(document.getElementById(id));
  chart.setOption(Object.assign({{}}, theme, option));
  charts.push(chart);
  return chart;
}}
init('cityBar', {{
  tooltip: {{ trigger: 'axis' }},
  grid: {{ left: 64, right: 24, top: 34, bottom: 42 }},
  xAxis: Object.assign({{ type: 'category', data: DATA.city_counts.map(x => x.city_name) }}, axisStyle),
  yAxis: Object.assign({{ type: 'value', name: '套', max: v => Math.ceil(v.max * 1.15) }}, axisStyle),
  series: [{{ type: 'bar', barMaxWidth: 72, data: DATA.city_counts.map(x => x.listing_count), itemStyle: {{ color: p => ['#E03A58', '#0F766E'][p.dataIndex], borderRadius: [8, 8, 0, 0] }}, label: {{ show: true, position: 'top', color: '#0F172A', fontWeight: 600 }} }}]
}});
const roomCities = DATA.city_names;
const roomTypes = [...new Set(DATA.room.map(x => x.room_type_cn))];
init('roomPie', {{
  tooltip: {{ trigger: 'item', formatter: '{{a}}<br>{{b}}：{{c}} 套 ({{d}}%)' }},
  legend: {{ bottom: 4 }},
  series: roomCities.map((city, i) => ({{
    name: city,
    type: 'pie',
    radius: ['36%', '62%'],
    center: [i === 0 ? '27%' : '73%', '45%'],
    data: roomTypes.map(t => {{ const r = DATA.room.find(x => x.city_name === city && x.room_type_cn === t); return {{ name: t, value: r ? r.listing_count : 0 }}; }}),
    label: {{ show: false }},
    itemStyle: {{ borderColor: '#FFFFFF', borderWidth: 2 }}
  }}))
}});
init('priceBox', {{
  tooltip: {{ trigger: 'item' }},
  grid: {{ left: 68, right: 24, top: 28, bottom: 110 }},
  xAxis: Object.assign({{ type: 'category', data: DATA.box_labels, axisLabel: {{ rotate: 30, color: '#475569' }} }}, axisStyle),
  yAxis: Object.assign({{ type: 'value', name: '本币/晚' }}, axisStyle),
  series: [{{ type: 'boxplot', data: DATA.boxes, itemStyle: {{ color: '#CCFBF1', borderColor: '#0F766E', borderWidth: 1.6 }} }}]
}});
const densityTop = DATA.district.slice().sort((a, b) => b.listing_density_per_km2 - a.listing_density_per_km2).slice(0, 15).reverse();
init('densityBar', {{
  tooltip: {{ trigger: 'axis' }},
  grid: {{ left: 190, right: 34, top: 18, bottom: 38 }},
  xAxis: Object.assign({{ type: 'value', name: '套/km²' }}, axisStyle),
  yAxis: Object.assign({{ type: 'category', data: densityTop.map(x => x.city_name + ' · ' + x.neighbourhood), axisLabel: {{ color: '#334155', fontSize: 11 }} }}, axisStyle),
  series: [{{ type: 'bar', data: densityTop.map(x => Number(x.listing_density_per_km2.toFixed(1))), itemStyle: {{ color: '#0F766E', borderRadius: [0, 5, 5, 0] }}, label: {{ show: true, position: 'right', color: '#334155', fontSize: 11 }} }}]
}});
init('priceHeat', {{
  tooltip: {{ formatter: p => DATA.heat_categories[p.value[0]] + '<br>' + DATA.city_names[p.value[1]] + '：' + p.value[2] }},
  grid: {{ left: 72, right: 24, top: 22, bottom: 120 }},
  xAxis: Object.assign({{ type: 'category', data: DATA.heat_categories, axisLabel: {{ rotate: 38, fontSize: 10.5, color: '#334155' }} }}, axisStyle),
  yAxis: Object.assign({{ type: 'category', data: DATA.city_names }}, axisStyle),
  visualMap: {{ min: 0, max: Math.max(...DATA.heat_data.map(x => x[2])), calculable: true, orient: 'horizontal', left: 'center', bottom: 4, inRange: {{ color: ['#F0FDFA', '#5EEAD4', '#0F766E', '#E03A58'] }}, textStyle: {{ color: '#475569' }} }},
  series: [{{ type: 'heatmap', data: DATA.heat_data, label: {{ show: false }}, itemStyle: {{ borderColor: '#FFFFFF', borderWidth: 1.5 }} }}]
}});
init('reviewLine', {{
  tooltip: {{ trigger: 'axis' }},
  legend: {{ top: 2 }},
  grid: {{ left: 62, right: 24, top: 38, bottom: 40 }},
  xAxis: Object.assign({{ type: 'time' }}, axisStyle),
  yAxis: Object.assign({{ type: 'value', name: '条/月' }}, axisStyle),
  series: DATA.monthly_reviews.map(s => ({{ name: s.name, type: 'line', showSymbol: false, smooth: true, lineStyle: {{ width: 2.3, color: CITY_COL[s.name] }}, itemStyle: {{ color: CITY_COL[s.name] }}, data: s.data }}))
}});
init('hostBar', {{
  tooltip: {{ trigger: 'axis' }},
  legend: {{ top: 2 }},
  grid: {{ left: 62, right: 24, top: 38, bottom: 48 }},
  xAxis: Object.assign({{ type: 'category', data: DATA.host.map(x => x.host_type) }}, axisStyle),
  yAxis: Object.assign({{ type: 'value', name: '套' }}, axisStyle),
  series: DATA.city_names.map(c => ({{ name: c, type: 'bar', data: DATA.host.map(x => x[c] || 0), itemStyle: {{ color: CITY_COL[c], borderRadius: [5, 5, 0, 0] }} }}))
}});
init('priceScatter', {{
  tooltip: {{ formatter: p => p.value[2] + ' / ' + p.value[3] + '<br>价格 ' + p.value[0] + '，评分 ' + p.value[1] }},
  grid: {{ left: 65, right: 24, top: 28, bottom: 42 }},
  xAxis: Object.assign({{ type: 'log', name: '本币/晚' }}, axisStyle),
  yAxis: Object.assign({{ type: 'value', name: '评分', min: 1, max: 5 }}, axisStyle),
  series: [{{ type: 'scatter', symbolSize: 5, data: DATA.scatter, itemStyle: {{ color: '#0F766E', opacity: .38 }} }}]
}});
init('clusterScatter', {{
  tooltip: {{ formatter: p => p.seriesName + '<br>' + p.value[2] + '<br>价格 ' + p.value[0] + '，评论 ' + p.value[1] }},
  legend: {{ type: 'scroll', top: 2 }},
  grid: {{ left: 65, right: 24, top: 44, bottom: 42 }},
  xAxis: Object.assign({{ type: 'log', name: '本币/晚' }}, axisStyle),
  yAxis: Object.assign({{ type: 'log', name: '评论数（log）', min: 1 }}, axisStyle),
  series: DATA.cluster_series.map(s => ({{ name: s.name, type: 'scatter', symbolSize: 5, data: s.data, itemStyle: {{ opacity: .55 }} }}))
}});
init('supplyScatter', {{
  tooltip: {{ formatter: p => p.value[3] + ' · ' + p.value[2] + '<br>供给 S=' + p.value[0] + '，需求 D=' + p.value[1] + '<br>房源 ' + p.value[4] + ' 套' }},
  legend: {{ type: 'scroll', top: 4 }},
  grid: {{ left: 62, right: 28, top: 48, bottom: 44 }},
  xAxis: Object.assign({{ type: 'value', name: '供给指数 S', min: 0, max: 1 }}, axisStyle),
  yAxis: Object.assign({{ type: 'value', name: '需求代理指数 D', min: 0, max: 1 }}, axisStyle),
  series: DATA.supply_series.map(s => ({{
    name: s.name,
    type: 'scatter',
    symbolSize: v => Math.max(9, Math.min(44, Math.sqrt(v[4]) * 1.8)),
    data: s.data,
    itemStyle: {{ color: STRAT_COL[s.name] || '#0F766E', opacity: .75 }}
  }}))
}});
init('cityRadar', {{
  tooltip: {{}},
  legend: {{ bottom: 4 }},
  radar: {{
    indicator: DATA.radar_indicators,
    splitArea: {{ areaStyle: {{ color: ['#FFFFFF', '#F8FAFC'] }} }},
    splitLine: {{ lineStyle: {{ color: '#E2E8F0' }} }},
    axisLine: {{ lineStyle: {{ color: '#CBD5E1' }} }},
    axisName: {{ color: '#334155', fontWeight: 600 }}
  }},
  series: [{{ type: 'radar', data: DATA.radar_values.map(v => ({{ name: v.name, value: v.value, lineStyle: {{ color: CITY_COL[v.name], width: 2.2 }}, itemStyle: {{ color: CITY_COL[v.name] }}, areaStyle: {{ color: CITY_COL[v.name], opacity: .14 }} }})) }}]
}});
function trendsOption(group) {{
  const part = DATA.trends_series.filter(x => x.keyword_group === group);
  const styles = {{
    'hong-kong': {{ color: '#E03A58', lineStyle: 'solid', symbol: 'circle' }},
    'singapore': {{ color: '#0F766E', lineStyle: 'dashed', symbol: 'rect' }},
    'global': {{ color: '#2563EB', lineStyle: 'dotted', symbol: 'diamond' }}
  }};
  return {{
    tooltip: {{ trigger: 'axis' }},
    legend: {{ top: 2 }},
    grid: {{ left: 55, right: 20, top: 38, bottom: 38 }},
    xAxis: Object.assign({{ type: 'time' }}, axisStyle),
    yAxis: Object.assign({{ type: 'value', name: 'z-score', min: -3.2, max: 3.6 }}, axisStyle),
    series: part.map(s => ({{
      name: s.city_name,
      type: 'line',
      showSymbol: true,
      symbolSize: 5,
      data: s.data,
      lineStyle: {{ width: 2.2, type: styles[s.city_key].lineStyle, color: styles[s.city_key].color }},
      itemStyle: {{ color: styles[s.city_key].color }},
      symbol: styles[s.city_key].symbol
    }}))
  }};
}}
init('trendsTourism', trendsOption('tourism'));
init('trendsHotel', trendsOption('accommodation'));
init('trendsAirbnb', trendsOption('airbnb'));
const tq = DATA.top_queries.slice().reverse();
init('topQueries', {{
  tooltip: {{ trigger: 'axis' }},
  grid: {{ left: 105, right: 32, top: 18, bottom: 38 }},
  xAxis: Object.assign({{ type: 'value', name: '热度（0–100）', max: 112 }}, axisStyle),
  yAxis: Object.assign({{ type: 'category', data: tq.map(x => x.query) }}, axisStyle),
  series: [{{ type: 'bar', data: tq.map(x => x.search_interest), itemStyle: {{ color: '#2563EB', borderRadius: [0, 5, 5, 0] }}, label: {{ show: true, position: 'right', color: '#334155' }} }}]
}});
window.addEventListener('resize', () => charts.forEach(c => c.resize()));
</script>
</body>
</html>'''
    path = ECHARTS_DIR / "dashboard.html"
    path.write_text(html, encoding="utf-8")
    return path


if __name__ == "__main__":
    print(run())
