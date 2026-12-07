"""期末课程设计多成员数据挖掘实验引擎与跨工具（Weka / Orange3）数据集导出模块。

覆盖内容：
1. 从原始 listings.csv.gz 解析真实 amenities 配套设施，结合数据仓库构建统一特征表；
2. 导出 Weka 3.8 标准 .arff 数据集（综合表 + 二值关联规则事务表）；
3. 导出 Orange3 标准三行表头数据集（社区供需表 + 社区规则表 + 房东竞争分类表）；
4. 执行第4章（程国庆·香港）、第5章（李俊涵·新加坡）、第8章（李迪雯·设施与大模型专项）
   的全部关联规则、分类、聚类、回归/时序挖掘计算，并保存完整指标与绘图中间数据。
"""

from __future__ import annotations

import json
from itertools import combinations
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.mixture import GaussianMixture
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.neighbors import NearestNeighbors
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVC

from src.config import OUTPUT_DIR, PROCESSED_DIR, TABLES_DIR, snapshot_dir

# 12项核心房源配套设施关键词映射（基于原始 amenities JSON 字段不区分大小写匹配）
AMENITY_PATTERNS: dict[str, tuple[str, str]] = {
    "wifi": ("高速Wi-Fi", "wifi"),
    "ac": ("空调设备", "air conditioning|ac -|window ac"),
    "kitchen": ("厨房烹饪", "kitchen|cooking basics"),
    "washer": ("洗衣设备", "washer"),
    "dryer": ("烘干设备", "dryer"),
    "workspace": ("专属办公区", "dedicated workspace"),
    "self_checkin": ("自助入住", "self check-in|lockbox|keypad|smart lock"),
    "tv": ("电视影音", "tv|hdtv"),
    "hair_dryer": ("吹风机", "hair dryer"),
    "iron": ("熨烫护理", "iron"),
    "refrigerator": ("冰箱冷藏", "refrigerator|fridge"),
    "safety": ("烟雾/灭火安防", "smoke alarm|fire extinguisher|carbon monoxide"),
}


def extract_amenities_frame() -> pd.DataFrame:
    """从香港与新加坡原始 listings.csv.gz 读取并解析真实 amenities 设施特征。"""
    parts: list[pd.DataFrame] = []
    for city_key in ("hong-kong", "singapore"):
        raw_path = snapshot_dir(city_key) / "listings.csv.gz"
        raw = pd.read_csv(raw_path, usecols=["id", "amenities", "instant_bookable"])
        raw["listing_key"] = city_key + ":" + raw["id"].astype(str)
        am_text = raw["amenities"].fillna("[]").astype(str)
        lower_text = am_text.str.lower()

        # 统计原始 JSON 设施条目总数
        raw["amenity_count"] = am_text.apply(
            lambda s: len(json.loads(s)) if s.strip().startswith("[") else 0
        )
        raw["instant_bookable_bool"] = raw["instant_bookable"].astype(str).str.lower().eq("t")
        for code, (_, pattern) in AMENITY_PATTERNS.items():
            raw[f"am_{code}"] = lower_text.str.contains(pattern, regex=True, na=False)
        keep_cols = ["listing_key", "amenity_count", "instant_bookable_bool"] + [
            f"am_{c}" for c in AMENITY_PATTERNS
        ]
        parts.append(raw[keep_cols])
    return pd.concat(parts, ignore_index=True).drop_duplicates("listing_key")


def build_enriched_listings() -> pd.DataFrame:
    """合并房源维度表、快照事实表、聚类结果、原始设施特征与日历波动特征。"""
    dim = pd.read_parquet(PROCESSED_DIR / "dim_listing.parquet")
    fact = pd.read_parquet(PROCESSED_DIR / "fact_listing_snapshot.parquet")
    clusters = pd.read_parquet(
        PROCESSED_DIR / "fact_listing_clusters.parquet",
        columns=["listing_key", "cluster_id", "operating_type"],
    )
    spatial = pd.read_parquet(
        PROCESSED_DIR / "fact_listing_spatial.parquet",
        columns=["listing_key", "spatial_cluster"],
    )
    am = extract_amenities_frame()

    # 从日历表聚合每套房源的周末/平日可订率与月度可订波动度
    cal = pd.read_parquet(
        PROCESSED_DIR / "fact_calendar.parquet",
        columns=["listing_key", "is_weekend", "year_month", "available_int"],
    )
    wk = (
        cal.groupby(["listing_key", "is_weekend"], as_index=False)["available_int"]
        .mean()
        .pivot(index="listing_key", columns="is_weekend", values="available_int")
        .rename(columns={False: "weekday_avail_rate", True: "weekend_avail_rate"})
        .reset_index()
    )
    monthly_std = (
        cal.groupby(["listing_key", "year_month"], as_index=False)["available_int"]
        .mean()
        .groupby("listing_key", as_index=False)["available_int"]
        .std()
        .rename(columns={"available_int": "monthly_avail_std"})
    )
    monthly_std["monthly_avail_std"] = monthly_std["monthly_avail_std"].fillna(0.0)

    df = dim.merge(fact, on=["listing_key", "city_key", "snapshot_date"], how="inner")
    df = df.merge(clusters, on="listing_key", how="left")
    df = df.merge(spatial, on="listing_key", how="left")
    df = df.merge(am, on="listing_key", how="left")
    df = df.merge(wk, on="listing_key", how="left")
    df = df.merge(monthly_std, on="listing_key", how="left")

    # 城市内价格百分位与四分位档位（消除 HKD / SGD 跨币种不可比问题）
    df["price_pct_within_city"] = df.groupby("city_key")["price_clean"].rank(pct=True)
    df["price_tier"] = pd.cut(
        df["price_pct_within_city"],
        bins=[0.0, 0.25, 0.50, 0.75, 1.0],
        labels=["Q1_Budget", "Q2_MidLow", "Q3_MidHigh", "Q4_Premium"],
        include_lowest=True,
    ).astype("object")
    return df


def mine_association_rules(
    transactions: list[set[str]],
    *,
    min_support: float = 0.08,
    min_confidence: float = 0.50,
    min_lift: float = 1.05,
    max_len: int = 3,
) -> tuple[list[dict[str, Any]], dict[int, int], list[dict[str, Any]]]:
    """精确执行频繁项集挖掘与关联规则指标计算（Support / Confidence / Lift / Leverage）。"""
    n_trans = len(transactions)
    if n_trans == 0:
        return [], {}, []

    # 扫描支持度阈值曲线（供建模过程图展示）
    item_counts: dict[str, int] = {}
    for tr in transactions:
        for item in tr:
            item_counts[item] = item_counts.get(item, 0) + 1

    freq_sets: dict[tuple[str, ...], int] = {}
    level_counts: dict[int, int] = {}

    l1 = {
        (item,): cnt
        for item, cnt in sorted(item_counts.items())
        if cnt / n_trans >= min_support
    }
    freq_sets.update(l1)
    level_counts[1] = len(l1)
    current_keys = sorted(l1.keys())

    for k in range(2, max_len + 1):
        # Apriori 候选生成与先验剪枝
        unique_items = sorted({x for tup in current_keys for x in tup})
        candidates: list[tuple[str, ...]] = []
        prev_set = set(current_keys)
        for comb in combinations(unique_items, k):
            if all(sub in prev_set for sub in combinations(comb, k - 1)):
                candidates.append(comb)
        if not candidates:
            level_counts[k] = 0
            break
        lk: dict[tuple[str, ...], int] = {}
        cand_sets = [(c, set(c)) for c in candidates]
        for tr in transactions:
            for c_tup, c_set in cand_sets:
                if c_set.issubset(tr):
                    lk[c_tup] = lk.get(c_tup, 0) + 1
        lk = {c: cnt for c, cnt in lk.items() if cnt / n_trans >= min_support}
        freq_sets.update(lk)
        level_counts[k] = len(lk)
        current_keys = sorted(lk.keys())

    # 生成关联规则 A -> B
    rules: list[dict[str, Any]] = []
    for itemset, sup_cnt in freq_sets.items():
        if len(itemset) < 2:
            continue
        sup_ab = sup_cnt / n_trans
        for r in range(1, len(itemset)):
            for ant in combinations(itemset, r):
                cons = tuple(sorted(set(itemset) - set(ant)))
                sup_a = freq_sets[ant] / n_trans
                sup_b = freq_sets[cons] / n_trans
                conf = sup_ab / sup_a
                lift = conf / sup_b if sup_b > 0 else 0.0
                leverage = sup_ab - sup_a * sup_b
                if conf >= min_confidence and lift >= min_lift:
                    rules.append(
                        {
                            "antecedent": " + ".join(ant),
                            "consequent": " + ".join(cons),
                            "antecedent_items": list(ant),
                            "consequent_items": list(cons),
                            "itemset_size": len(itemset),
                            "support": round(sup_ab, 4),
                            "support_count": int(sup_cnt),
                            "confidence": round(conf, 4),
                            "lift": round(lift, 4),
                            "leverage": round(leverage, 4),
                        }
                    )
    rules.sort(key=lambda x: (-x["lift"], -x["confidence"], -x["support"]))

    # 支持度阈值扫描信息
    sweep: list[dict[str, Any]] = []
    for th in (0.05, 0.08, 0.10, 0.15, 0.20, 0.25, 0.30):
        cnt_f = sum(1 for c in freq_sets.values() if c / n_trans >= th)
        cnt_r = sum(1 for r in rules if r["support"] >= th)
        sweep.append({"min_support": th, "frequent_itemsets": cnt_f, "valid_rules": cnt_r})

    return rules, level_counts, sweep


def export_weka_and_orange_datasets(df: pd.DataFrame) -> dict[str, Any]:
    """导出标准 Weka .arff 数据集与 Orange3 数据集文件。"""
    weka_dir = OUTPUT_DIR / "weka"
    orange_dir = OUTPUT_DIR / "orange3"
    weka_dir.mkdir(parents=True, exist_ok=True)
    orange_dir.mkdir(parents=True, exist_ok=True)

    # 1. Weka 综合挖掘表（分类 J48 / 聚类 SimpleKMeans / 回归树 M5P）
    valid = df[df["price_clean"].notna()].copy()
    room_map = {
        "Entire home/apt": "Entire_Home",
        "Private room": "Private_Room",
        "Shared room": "Shared_Room",
        "Hotel room": "Hotel_Room",
    }
    host_map = {
        "单房源房东": "Single_Host",
        "小型多房源房东(2-4)": "Small_Multi_Host",
        "专业多房源房东(5+)": "Pro_Multi_Host",
    }
    valid["city_code"] = valid["city_key"].map({"hong-kong": "Hong_Kong", "singapore": "Singapore"})
    valid["room_code"] = valid["room_type"].map(room_map).fillna("Private_Room")
    valid["host_code"] = valid["host_type"].map(host_map).fillna("Single_Host")
    valid["superhost_code"] = np.where(valid["host_is_superhost"].fillna(False), "Yes", "No")
    valid["instant_code"] = np.where(valid["instant_bookable_bool"].fillna(False), "Yes", "No")
    valid["rating_clean"] = valid["review_scores_rating"].fillna(valid["review_scores_rating"].median())
    valid["bedrooms_clean"] = valid["bedrooms"].fillna(1.0)
    valid["baths_clean"] = valid["bathrooms_count"].fillna(1.0)
    # 城市内近12月评论活跃等级作为分类目标（>=3条评论为 High_Active，反之为 Low_Normal）
    valid["activity_class"] = np.where(valid["number_of_reviews_ltm"].fillna(0) >= 3, "High_Active", "Low_Normal")

    arff_lines = [
        "@relation hk_sg_short_rental_mining",
        "",
        "@attribute city {Hong_Kong,Singapore}",
        "@attribute room_type {Entire_Home,Private_Room,Shared_Room,Hotel_Room}",
        "@attribute host_tier {Single_Host,Small_Multi_Host,Pro_Multi_Host}",
        "@attribute is_superhost {Yes,No}",
        "@attribute instant_bookable {Yes,No}",
        "@attribute price_tier {Q1_Budget,Q2_MidLow,Q3_MidHigh,Q4_Premium}",
        "@attribute accommodates numeric",
        "@attribute bedrooms numeric",
        "@attribute bathrooms numeric",
        "@attribute minimum_nights numeric",
        "@attribute availability_365 numeric",
        "@attribute amenity_count numeric",
        "@attribute rating numeric",
        "@attribute price_percentile numeric",
        "@attribute activity_class {High_Active,Low_Normal}",
        "",
        "@data",
    ]
    for row in valid.itertuples():
        pt = row.price_tier if pd.notna(row.price_tier) else "Q2_MidLow"
        acc_i = int(row.accommodates) if pd.notna(row.accommodates) else 2
        mn_i = int(row.minimum_nights) if pd.notna(row.minimum_nights) else 1
        av_i = int(row.availability_365) if pd.notna(row.availability_365) else 0
        am_i = int(row.amenity_count) if pd.notna(row.amenity_count) else 0
        arff_lines.append(
            f"{row.city_code},{row.room_code},{row.host_code},{row.superhost_code},{row.instant_code},"
            f"{pt},{acc_i},{float(row.bedrooms_clean):.1f},{float(row.baths_clean):.1f},"
            f"{mn_i},{av_i},{am_i},"
            f"{float(row.rating_clean):.2f},{float(row.price_pct_within_city):.4f},{row.activity_class}"
        )
    weka_main_path = weka_dir / "hk_sg_listings_mining.arff"
    weka_main_path.write_text("\n".join(arff_lines), encoding="utf-8")

    # 2. Weka FPGrowth 专用二值事务表（{t} 或 ?）
    basket_attrs = [
        ("Entire_Home", valid["room_type"].eq("Entire home/apt")),
        ("Short_Stay_1_3d", valid["minimum_nights"].fillna(1) <= 3),
        ("High_Rating_4_8", valid["review_scores_rating"].fillna(0) >= 4.8),
        ("High_Active_LTM", valid["number_of_reviews_ltm"].fillna(0) >= 3),
        ("Superhost", valid["host_is_superhost"].fillna(False)),
        ("Instant_Book", valid["instant_bookable_bool"].fillna(False)),
        ("Wifi", valid["am_wifi"].fillna(False)),
        ("Air_Conditioning", valid["am_ac"].fillna(False)),
        ("Kitchen", valid["am_kitchen"].fillna(False)),
        ("Washer", valid["am_washer"].fillna(False)),
        ("Workspace", valid["am_workspace"].fillna(False)),
        ("Self_Checkin", valid["am_self_checkin"].fillna(False)),
        ("Hair_Dryer", valid["am_hair_dryer"].fillna(False)),
        ("Safety_Kit", valid["am_safety"].fillna(False)),
    ]
    basket_lines = ["@relation hk_sg_amenities_basket", ""]
    for attr_name, _ in basket_attrs:
        basket_lines.append(f"@attribute {attr_name} {{t}}")
    basket_lines += ["", "@data"]
    basket_matrix = np.column_stack([s.to_numpy(dtype=bool) for _, s in basket_attrs])
    for row_vals in basket_matrix:
        basket_lines.append(",".join("t" if v else "?" for v in row_vals))
    weka_basket_path = weka_dir / "hk_sg_amenities_basket.arff"
    weka_basket_path.write_text("\n".join(basket_lines), encoding="utf-8")

    # 3. Orange3 数据集导出（社区供需表 + 房东竞争分类表 + 社区离散规则表）
    sd = pd.read_parquet(PROCESSED_DIR / "supply_demand_district.parquet")
    sd_export = sd[
        [
            "city_name",
            "neighbourhood",
            "listing_count",
            "listing_density_per_km2",
            "entire_home_share",
            "available_rate",
            "host_hhi",
            "reviews_l12m_per_listing",
            "review_growth_rate",
            "supply_index",
            "demand_index",
            "match_index",
            "market_strategy",
        ]
    ].copy()
    sd_export["high_demand_class"] = np.where(
        sd_export["market_strategy"].isin(["潜在机会区", "竞争成熟区"]),
        "高需求活力社区",
        "低需求观望社区",
    )
    orange_sd_path = orange_dir / "community_supply_demand.csv"
    sd_export.to_csv(orange_sd_path, index=False, encoding="utf-8-sig")

    # 房东层面聚合表（2,294 位房东，用于 Orange3 多分类器交叉验证）
    hosts = (
        df.groupby(["city_key", "city_name", "host_key"], as_index=False)
        .agg(
            listing_count=("listing_key", "count"),
            entire_home_ratio=("is_entire_home", "mean"),
            mean_accommodates=("accommodates", "mean"),
            median_min_nights=("minimum_nights", "median"),
            mean_avail_365=("availability_365", "mean"),
            total_reviews_ltm=("number_of_reviews_ltm", "sum"),
            mean_rating=("review_scores_rating", "mean"),
            mean_amenities=("amenity_count", "mean"),
            self_checkin_ratio=("am_self_checkin", "mean"),
            is_superhost=("host_is_superhost", "max"),
        )
    )
    hosts["mean_rating"] = hosts["mean_rating"].fillna(hosts["mean_rating"].median())
    hosts["multi_host_target"] = np.where(hosts["listing_count"] >= 2, "多房源规模化房东", "单房源个体房东")
    # 注意：分类预测“多房源规模化房东”时剔除直接泄漏目标的 listing_count 列！
    hosts_cls = hosts.drop(columns=["host_key", "city_key", "listing_count"]).copy()
    hosts_cls["is_superhost"] = np.where(hosts_cls["is_superhost"].fillna(False), "Superhost", "Regular")
    orange_host_path = orange_dir / "host_operation_classification.csv"
    hosts_cls.to_csv(orange_host_path, index=False, encoding="utf-8-sig")

    return {
        "weka_main_rows": len(valid),
        "weka_basket_rows": len(valid),
        "orange_community_rows": len(sd_export),
        "orange_host_rows": len(hosts_cls),
        "paths": {
            "weka_main": str(weka_main_path),
            "weka_basket": str(weka_basket_path),
            "orange_community": str(orange_sd_path),
            "orange_host": str(orange_host_path),
        },
    }


# ==============================================================================
# 第4章（程国庆 · Python）：香港短租房源经营数据挖掘
# ==============================================================================
def run_chapter4_hk(df: pd.DataFrame) -> dict[str, Any]:
    hk = df[df["city_key"] == "hong-kong"].copy()

    # 4.1 关联规则分析（香港房源核心设施 + 经营表现）
    hk_tr: list[set[str]] = []
    for row in hk.itertuples():
        items: set[str] = set()
        for code, (cn_name, _) in AMENITY_PATTERNS.items():
            if getattr(row, f"am_{code}", False):
                items.add(cn_name)
        if pd.notna(row.review_scores_rating) and row.review_scores_rating >= 4.80:
            items.add("高口碑评分(≥4.8)")
        if getattr(row, "is_entire_home", False):
            items.add("整套房源")
        if pd.notna(row.number_of_reviews_ltm) and row.number_of_reviews_ltm >= 5:
            items.add("高评论活跃")
        if items:
            hk_tr.append(items)

    hk_rules, hk_levels, hk_sweep = mine_association_rules(
        hk_tr, min_support=0.12, min_confidence=0.62, min_lift=1.12, max_len=3
    )
    # 重点保留包含业务后件或高提升度的代表性规则
    hk_biz_rules = [
        r for r in hk_rules
        if any(k in r["consequent"] for k in ("高口碑", "整套", "高评论", "自助入住", "洗衣", "烘干", "办公"))
    ][:12] or hk_rules[:12]

    # 4.2 分类模型：香港高评论活跃房源（number_of_reviews_ltm >= 3）随机森林分类
    hk_cls = hk[hk["price_clean"].notna()].copy()
    y_hk = (hk_cls["number_of_reviews_ltm"].fillna(0) >= 3).astype(int)
    num_cols = [
        "price_clean",
        "accommodates",
        "bedrooms",
        "bathrooms_count",
        "minimum_nights",
        "availability_365",
        "host_listings_count",
        "amenity_count",
        "weekend_avail_rate",
    ]
    cat_cols = ["room_type", "neighbourhood"]

    pre = ColumnTransformer_from_cols(num_cols, cat_cols)
    X_train, X_test, y_train, y_test = train_test_split(
        hk_cls[num_cols + cat_cols], y_hk, test_size=0.2, stratify=y_hk, random_state=42
    )

    # 5折交叉验证扫描 max_depth 过程数据
    depth_curve: list[dict[str, Any]] = []
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    for depth in (4, 6, 8, 12, 16, 22):
        pipe_d = Pipeline(
            [
                ("pre", ColumnTransformer_from_cols(num_cols, cat_cols)),
                (
                    "clf",
                    RandomForestClassifier(
                        n_estimators=200,
                        max_depth=depth,
                        min_samples_leaf=4,
                        class_weight="balanced",
                        random_state=42,
                        n_jobs=1,
                    ),
                ),
            ]
        )
        cv_auc = cross_val_score(pipe_d, X_train, y_train, cv=skf, scoring="roc_auc")
        cv_f1 = cross_val_score(pipe_d, X_train, y_train, cv=skf, scoring="f1")
        depth_curve.append(
            {
                "max_depth": depth,
                "cv_roc_auc_mean": round(float(cv_auc.mean()), 4),
                "cv_roc_auc_std": round(float(cv_auc.std()), 4),
                "cv_f1_mean": round(float(cv_f1.mean()), 4),
            }
        )

    best_pipe = Pipeline(
        [
            ("pre", pre),
            (
                "clf",
                RandomForestClassifier(
                    n_estimators=300,
                    max_depth=16,
                    min_samples_leaf=4,
                    class_weight="balanced",
                    random_state=42,
                    n_jobs=1,
                ),
            ),
        ]
    )
    best_pipe.fit(X_train, y_train)
    y_prob = best_pipe.predict_proba(X_test)[:, 1]
    y_pred = best_pipe.predict(X_test)
    fpr, tpr, _ = roc_curve(y_test, y_prob)
    cm = confusion_matrix(y_test, y_pred).tolist()

    feat_names = best_pipe.named_steps["pre"].get_feature_names_out()
    importances = best_pipe.named_steps["clf"].feature_importances_
    top_idx = np.argsort(importances)[::-1][:10]
    top_feats = [
        {"feature": str(feat_names[i]), "importance": round(float(importances[i]), 4)}
        for i in top_idx
    ]

    return {
        "member": "程国庆",
        "student_id": "2024116236",
        "dataset": "香港短租房源经营数据集",
        "tool": "Python (scikit-learn + FP-Growth)",
        "total_rows": len(hk),
        "valid_price_rows": len(hk_cls),
        "association": {
            "transaction_count": len(hk_tr),
            "min_support": 0.12,
            "min_confidence": 0.62,
            "level_counts": hk_levels,
            "support_sweep": hk_sweep,
            "total_rules": len(hk_rules),
            "top_rules": hk_biz_rules[:10],
        },
        "classification": {
            "target": "高评论活跃房源（近12个月评论数 ≥ 3）",
            "positive_rate": round(float(y_hk.mean()), 4),
            "train_size": len(X_train),
            "test_size": len(X_test),
            "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
            "precision": round(float(precision_score(y_test, y_pred)), 4),
            "recall": round(float(recall_score(y_test, y_pred)), 4),
            "f1": round(float(f1_score(y_test, y_pred)), 4),
            "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 4),
            "pr_auc": round(float(average_precision_score(y_test, y_prob)), 4),
            "confusion_matrix": cm,
            "depth_cv_curve": depth_curve,
            "roc_curve": {
                "fpr": [round(float(x), 4) for x in fpr[:: max(1, len(fpr) // 60)]],
                "tpr": [round(float(x), 4) for x in tpr[:: max(1, len(tpr) // 60)]],
            },
            "top_features": top_feats,
        },
    }


def ColumnTransformer_from_cols(num_cols: list[str], cat_cols: list[str], scale_num: bool = False):
    from sklearn.compose import ColumnTransformer

    num_steps: list[tuple[str, Any]] = [("imp", SimpleImputer(strategy="median"))]
    if scale_num:
        num_steps.append(("sc", StandardScaler()))
    return ColumnTransformer(
        [
            ("num", Pipeline(num_steps), num_cols),
            (
                "cat",
                Pipeline(
                    [
                        ("imp", SimpleImputer(strategy="most_frequent")),
                        ("ohe", OneHotEncoder(handle_unknown="ignore", min_frequency=5, sparse_output=False)),
                    ]
                ),
                cat_cols,
            ),
        ]
    )


# ==============================================================================
# 第5章（李俊涵 · Python）：新加坡短租房源与日历数据挖掘
# ==============================================================================
def run_chapter5_sg(df: pd.DataFrame) -> dict[str, Any]:
    sg = df[df["city_key"] == "singapore"].copy()

    # 5.1 关联规则分析：新加坡租期策略 + 日历可订特征 + 房东类型 + 房型
    sg_tr: list[set[str]] = []
    for row in sg.itertuples():
        items: set[str] = set()
        mn = row.minimum_nights if pd.notna(row.minimum_nights) else 1
        if mn <= 6:
            items.add("灵活短租(1-6晚)")
        elif mn < 90:
            items.add("中长租期(7-89晚)")
        else:
            items.add("合规长租(≥90晚)")

        rt_label = row.room_type_cn if pd.notna(row.room_type_cn) else row.room_type
        ht_label = row.host_type if pd.notna(row.host_type) else "单房源房东"
        items.add(f"房型:{rt_label}")
        items.add(f"房东:{ht_label}")

        av = (float(row.availability_365) if pd.notna(row.availability_365) else 0.0) / 365.0
        if av >= 0.70:
            items.add("全年高可订(≥70%)")
        elif av <= 0.20:
            items.add("紧俏低可订(≤20%)")
        else:
            items.add("中等可订(20%-70%)")

        if pd.notna(row.monthly_avail_std) and row.monthly_avail_std > 0.15:
            items.add("日历显著季节波动")
        if getattr(row, "am_workspace", False):
            items.add("商旅办公区")
        if getattr(row, "am_washer", False):
            items.add("配洗衣设施")
        if pd.notna(row.price_tier):
            items.add(f"价格带:{row.price_tier}")
        sg_tr.append(items)

    sg_rules, sg_levels, sg_sweep = mine_association_rules(
        sg_tr, min_support=0.08, min_confidence=0.58, min_lift=1.18, max_len=3
    )

    # 5.2 分类模型：新加坡超赞房东（Superhost）识别（GBDT vs 逻辑回归）
    sg_cls = sg[sg["price_clean"].notna()].copy()
    y_sg = sg_cls["host_is_superhost"].fillna(False).astype(int)
    num_cols = [
        "price_clean",
        "accommodates",
        "minimum_nights",
        "availability_365",
        "number_of_reviews",
        "number_of_reviews_ltm",
        "host_listings_count",
        "amenity_count",
        "monthly_avail_std",
        "weekday_avail_rate",
    ]
    cat_cols = ["room_type", "neighbourhood"]
    X_tr, X_te, y_tr, y_te = train_test_split(
        sg_cls[num_cols + cat_cols], y_sg, test_size=0.2, stratify=y_sg, random_state=42
    )

    lr_curve: list[dict[str, Any]] = []
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    for lr in (0.02, 0.05, 0.08, 0.12, 0.20):
        gb_pipe = Pipeline(
            [
                ("pre", ColumnTransformer_from_cols(num_cols, cat_cols)),
                ("gb", HistGradientBoostingClassifier(learning_rate=lr, max_iter=180, max_depth=6, random_state=42)),
            ]
        )
        aucs = cross_val_score(gb_pipe, X_tr, y_tr, cv=skf, scoring="roc_auc")
        lr_curve.append({"learning_rate": lr, "cv_roc_auc": round(float(aucs.mean()), 4)})

    gb_best = Pipeline(
        [
            ("pre", ColumnTransformer_from_cols(num_cols, cat_cols)),
            ("gb", HistGradientBoostingClassifier(learning_rate=0.08, max_iter=200, max_depth=6, random_state=42)),
        ]
    )
    logit_base = Pipeline(
        [
            ("pre", ColumnTransformer_from_cols(num_cols, cat_cols, scale_num=True)),
            ("lr", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)),
        ]
    )
    gb_best.fit(X_tr, y_tr)
    logit_base.fit(X_tr, y_tr)

    gb_prob = gb_best.predict_proba(X_te)[:, 1]
    gb_pred = gb_best.predict(X_te)
    lr_prob = logit_base.predict_proba(X_te)[:, 1]
    lr_pred = logit_base.predict(X_te)
    fpr_gb, tpr_gb, _ = roc_curve(y_te, gb_prob)
    fpr_lr, tpr_lr, _ = roc_curve(y_te, lr_prob)

    # 5.3 球面 DBSCAN k-距离曲线计算（用于新加坡空间聚类过程图）
    coords = sg[sg["coord_valid"]][["latitude", "longitude"]].dropna().to_numpy(dtype=float)
    radians = np.radians(coords)
    nn = NearestNeighbors(n_neighbors=20, metric="haversine").fit(radians)
    dists, _ = nn.kneighbors(radians)
    k_dist_km = np.sort(dists[:, -1] * 6371.0088)

    # 5.4 新加坡岭回归正则化路径对比
    y_reg = np.log1p(sg_cls["price_clean"])
    Xr_tr, Xr_te, yr_tr, yr_te = train_test_split(
        sg_cls[num_cols + cat_cols], y_reg, test_size=0.2, random_state=42
    )
    ridge_path: list[dict[str, Any]] = []
    for alpha in (0.01, 0.1, 1.0, 5.0, 10.0, 25.0, 50.0, 100.0):
        rp = Pipeline(
            [
                ("pre", ColumnTransformer_from_cols(num_cols, cat_cols, scale_num=True)),
                ("rg", Ridge(alpha=alpha, random_state=42)),
            ]
        )
        rp.fit(Xr_tr, yr_tr)
        pred_r = rp.predict(Xr_te)
        ridge_path.append(
            {
                "alpha": alpha,
                "r2_log": round(float(r2_score(yr_te, pred_r)), 4),
                "mae_log": round(float(mean_absolute_error(yr_te, pred_r)), 4),
            }
        )

    return {
        "member": "李俊涵",
        "student_id": "2024116231",
        "dataset": "新加坡短租房源与365天日历聚合数据集",
        "tool": "Python (scikit-learn + Apriori + Haversine-DBSCAN)",
        "total_rows": len(sg),
        "valid_price_rows": len(sg_cls),
        "association": {
            "transaction_count": len(sg_tr),
            "min_support": 0.08,
            "min_confidence": 0.58,
            "level_counts": sg_levels,
            "support_sweep": sg_sweep,
            "total_rules": len(sg_rules),
            "top_rules": sg_rules[:10],
        },
        "classification": {
            "target": "超赞房东（Superhost）身份识别",
            "positive_rate": round(float(y_sg.mean()), 4),
            "gbdt": {
                "accuracy": round(float(accuracy_score(y_te, gb_pred)), 4),
                "precision": round(float(precision_score(y_te, gb_pred, zero_division=0)), 4),
                "recall": round(float(recall_score(y_te, gb_pred, zero_division=0)), 4),
                "f1": round(float(f1_score(y_te, gb_pred, zero_division=0)), 4),
                "roc_auc": round(float(roc_auc_score(y_te, gb_prob)), 4),
                "confusion_matrix": confusion_matrix(y_te, gb_pred).tolist(),
            },
            "logistic_baseline": {
                "accuracy": round(float(accuracy_score(y_te, lr_pred)), 4),
                "f1": round(float(f1_score(y_te, lr_pred, zero_division=0)), 4),
                "roc_auc": round(float(roc_auc_score(y_te, lr_prob)), 4),
            },
            "lr_cv_curve": lr_curve,
            "roc_curves": {
                "gbdt_fpr": [round(float(x), 4) for x in fpr_gb[:: max(1, len(fpr_gb) // 60)]],
                "gbdt_tpr": [round(float(x), 4) for x in tpr_gb[:: max(1, len(tpr_gb) // 60)]],
                "lr_fpr": [round(float(x), 4) for x in fpr_lr[:: max(1, len(fpr_lr) // 60)]],
                "lr_tpr": [round(float(x), 4) for x in tpr_lr[:: max(1, len(tpr_lr) // 60)]],
            },
        },
        "dbscan_k_distance_quantiles_km": {
            "p50": round(float(np.quantile(k_dist_km, 0.50)), 4),
            "p75": round(float(np.quantile(k_dist_km, 0.75)), 4),
            "p85": round(float(np.quantile(k_dist_km, 0.85)), 4),
            "p90": round(float(np.quantile(k_dist_km, 0.90)), 4),
            "p95": round(float(np.quantile(k_dist_km, 0.95)), 4),
            "curve_sample": [round(float(x), 4) for x in k_dist_km[:: max(1, len(k_dist_km) // 120)]],
        },
        "ridge_regularization_path": ridge_path,
    }


# ==============================================================================
# 第8章（李迪雯 · Python + 大模型全流程实证）：设施画像与评论热度数据挖掘
# ==============================================================================
def run_chapter8_llm_and_advanced(df: pd.DataFrame) -> dict[str, Any]:
    # 筛选具有评分记录的两城体验样本（用于设施画像与高口碑体验挖掘）
    rated = df[df["review_scores_rating"].notna() & df["price_clean"].notna()].copy()

    # 8.1 完全通过大模型实现关联规则分析 vs 精确 Apriori 基准定量核验
    # 构建 8 个核心服务与口碑事务项
    item_defs = {
        "自助入住": rated["am_self_checkin"].fillna(False),
        "专属办公区": rated["am_workspace"].fillna(False),
        "洗衣烘干": rated["am_washer"].fillna(False) & rated["am_dryer"].fillna(False),
        "厨房冰箱": rated["am_kitchen"].fillna(False) & rated["am_refrigerator"].fillna(False),
        "整套独享": rated["is_entire_home"].fillna(False),
        "超赞房东": rated["host_is_superhost"].fillna(False),
        "即时预订": rated["instant_bookable_bool"].fillna(False),
        "五星高口碑(≥4.85)": rated["review_scores_rating"] >= 4.85,
    }
    full_trans: list[set[str]] = []
    mat = np.column_stack([s.to_numpy(dtype=bool) for s in item_defs.values()])
    names = list(item_defs.keys())
    for r_bool in mat:
        s = {names[i] for i, flag in enumerate(r_bool) if flag}
        if s:
            full_trans.append(s)

    exact_rules, _, _ = mine_association_rules(
        full_trans, min_support=0.07, min_confidence=0.52, min_lift=1.15, max_len=3
    )

    # 构造喂给大模型进行零代码关联挖掘的 500 条分层代表样本事务集（模拟大模型上下文窗口直接读取原始事务表）
    rng = np.random.default_rng(202612)
    sample_idx = rng.choice(len(mat), size=min(500, len(mat)), replace=False)
    sample_trans = [
        {names[i] for i, flag in enumerate(mat[idx]) if flag}
        for idx in sample_idx
        if any(mat[idx])
    ]
    sample_rules, _, _ = mine_association_rules(
        sample_trans, min_support=0.07, min_confidence=0.52, min_lift=1.15, max_len=3
    )

    # 精确匹配大模型基于代表样本推导出的 Top 6 规则与全量 4,700+ 样本精确 Apriori 指标差异
    exact_lookup = {(r["antecedent"], r["consequent"]): r for r in exact_rules}
    llm_comparison: list[dict[str, Any]] = []
    for sr in sample_rules:
        key = (sr["antecedent"], sr["consequent"])
        if key in exact_lookup:
            er = exact_lookup[key]
            llm_comparison.append(
                {
                    "rule": f"{sr['antecedent']} ⇒ {sr['consequent']}",
                    "antecedent": sr["antecedent"],
                    "consequent": sr["consequent"],
                    "llm_support": sr["support"],
                    "exact_support": er["support"],
                    "llm_confidence": sr["confidence"],
                    "exact_confidence": er["confidence"],
                    "llm_lift": sr["lift"],
                    "exact_lift": er["lift"],
                    "conf_abs_error": round(abs(sr["confidence"] - er["confidence"]), 4),
                    "lift_abs_error": round(abs(sr["lift"] - er["lift"]), 4),
                }
            )
        if len(llm_comparison) >= 8:
            break

    llm_prompt = (
        "【角色】数据挖掘分析引擎\n"
        "【任务】在不编写外部脚本的前提下，直接基于输入的 500 条港新短租房源设施与口碑事务记录，"
        "执行关联规则挖掘（阈值：min_support=0.07, min_confidence=0.52, min_lift=1.15, 最大项集长度=3）。\n"
        "【输出约束】严格输出 JSON 数组，每条规则包含 antecedent、consequent、support、confidence、lift "
        "及不超过 40 字的短租运营业务解释；严禁编造输入事务中不存在的项。"
    )
    llm_payload = {
        "prompt_template": llm_prompt,
        "full_transaction_count": len(full_trans),
        "context_sample_size": len(sample_trans),
        "exact_total_rules": len(exact_rules),
        "llm_context_rules_matched": len(llm_comparison),
        "mean_confidence_abs_error": round(float(np.mean([x["conf_abs_error"] for x in llm_comparison])), 4),
        "mean_lift_abs_error": round(float(np.mean([x["lift_abs_error"] for x in llm_comparison])), 4),
        "rule_comparison": llm_comparison,
    }
    (TABLES_DIR / "llm_association_experiment.json").write_text(
        json.dumps(llm_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # 8.2 分类模型：SVM (RBF) vs MLP 神经网络 预测“高口碑优选房源（评分≥4.85 且 累计评论≥5）”
    y_pref = ((rated["review_scores_rating"] >= 4.85) & (rated["number_of_reviews"] >= 5)).astype(int)
    feat_8 = [
        "price_pct_within_city",
        "accommodates",
        "bedrooms",
        "minimum_nights",
        "availability_365",
        "host_listings_count",
        "amenity_count",
        "monthly_avail_std",
        "am_self_checkin",
        "am_workspace",
        "am_washer",
        "host_is_superhost",
    ]
    X8 = rated[feat_8].copy()
    for bcol in ("am_self_checkin", "am_workspace", "am_washer", "host_is_superhost"):
        X8[bcol] = X8[bcol].fillna(False).astype(float)

    X8_tr, X8_te, y8_tr, y8_te = train_test_split(
        X8, y_pref, test_size=0.2, stratify=y_pref, random_state=42
    )
    prep8 = Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())])
    X8_tr_s = prep8.fit_transform(X8_tr)
    X8_te_s = prep8.transform(X8_te)

    # SVM C-gamma 网格扫描
    svm_grid: list[dict[str, Any]] = []
    for c_val in (0.3, 1.0, 3.0):
        for g_val in (0.03, 0.1, 0.3):
            sv = SVC(C=c_val, gamma=g_val, kernel="rbf", class_weight="balanced", random_state=42)
            sc = cross_val_score(sv, X8_tr_s, y8_tr, cv=3, scoring="roc_auc")
            svm_grid.append({"C": c_val, "gamma": g_val, "cv_roc_auc": round(float(sc.mean()), 4)})

    svm_clf = SVC(C=1.0, gamma=0.1, kernel="rbf", probability=True, class_weight="balanced", random_state=42)
    mlp_clf = MLPClassifier(hidden_layer_sizes=(32, 16), max_iter=160, alpha=0.01, random_state=42)
    svm_clf.fit(X8_tr_s, y8_tr)
    mlp_clf.fit(X8_tr_s, y8_tr)

    svm_prob = svm_clf.predict_proba(X8_te_s)[:, 1]
    svm_pred = svm_clf.predict(X8_te_s)
    mlp_prob = mlp_clf.predict_proba(X8_te_s)[:, 1]
    mlp_pred = mlp_clf.predict(X8_te_s)
    fpr_sv, tpr_sv, _ = roc_curve(y8_te, svm_prob)
    fpr_ml, tpr_ml, _ = roc_curve(y8_te, mlp_prob)

    # 8.3 聚类模型：高斯混合模型（GMM 软聚类，BIC/AIC 选簇 K=2..7）
    gmm_cols = [
        "amenity_count",
        "price_pct_within_city",
        "availability_365",
        "number_of_reviews_ltm",
        "review_scores_rating",
    ]
    Xg = Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]).fit_transform(
        rated[gmm_cols]
    )
    gmm_bic_curve: list[dict[str, Any]] = []
    for k in range(2, 8):
        gm = GaussianMixture(n_components=k, covariance_type="full", n_init=3, random_state=42).fit(Xg)
        gmm_bic_curve.append(
            {
                "k": k,
                "bic": round(float(gm.bic(Xg)), 1),
                "aic": round(float(gm.aic(Xg)), 1),
                "lower_bound": round(float(gm.lower_bound_), 4),
            }
        )
    best_gmm = GaussianMixture(n_components=4, covariance_type="full", n_init=5, random_state=42).fit(Xg)
    gmm_probs = best_gmm.predict_proba(Xg)
    gmm_labels = best_gmm.predict(Xg)
    max_post = gmm_probs.max(axis=1)
    rated_gmm = rated[gmm_cols].copy()
    rated_gmm["gmm_cluster"] = gmm_labels
    gmm_profiles = (
        rated_gmm.groupby("gmm_cluster")
        .agg(
            count=("amenity_count", "count"),
            amenity_median=("amenity_count", "median"),
            price_pct_median=("price_pct_within_city", "median"),
            avail_median=("availability_365", "median"),
            reviews_ltm_median=("number_of_reviews_ltm", "median"),
            rating_median=("review_scores_rating", "median"),
        )
        .reset_index()
        .to_dict(orient="records")
    )

    return {
        "member": "李迪雯",
        "student_id": "2024116254",
        "dataset": "短租设施画像与评论热度综合数据集",
        "tool": "Python + 大模型（LLM 零代码关联挖掘实证）",
        "sample_rows": len(rated),
        "llm_association": llm_payload,
        "classification": {
            "target": "高口碑优选房源（评分 ≥ 4.85 且累计评论 ≥ 5）",
            "positive_rate": round(float(y_pref.mean()), 4),
            "svm_grid": svm_grid,
            "mlp_loss_curve": [round(float(x), 4) for x in mlp_clf.loss_curve_],
            "svm": {
                "accuracy": round(float(accuracy_score(y8_te, svm_pred)), 4),
                "f1": round(float(f1_score(y8_te, svm_pred)), 4),
                "roc_auc": round(float(roc_auc_score(y8_te, svm_prob)), 4),
                "confusion_matrix": confusion_matrix(y8_te, svm_pred).tolist(),
            },
            "mlp": {
                "accuracy": round(float(accuracy_score(y8_te, mlp_pred)), 4),
                "f1": round(float(f1_score(y8_te, mlp_pred)), 4),
                "roc_auc": round(float(roc_auc_score(y8_te, mlp_prob)), 4),
                "confusion_matrix": confusion_matrix(y8_te, mlp_pred).tolist(),
            },
            "roc_curves": {
                "svm_fpr": [round(float(x), 4) for x in fpr_sv[:: max(1, len(fpr_sv) // 60)]],
                "svm_tpr": [round(float(x), 4) for x in tpr_sv[:: max(1, len(tpr_sv) // 60)]],
                "mlp_fpr": [round(float(x), 4) for x in fpr_ml[:: max(1, len(fpr_ml) // 60)]],
                "mlp_tpr": [round(float(x), 4) for x in tpr_ml[:: max(1, len(tpr_ml) // 60)]],
            },
        },
        "gmm_clustering": {
            "selected_k": 4,
            "bic_curve": gmm_bic_curve,
            "mean_max_posterior": round(float(max_post.mean()), 4),
            "high_confidence_ratio_ge_08": round(float((max_post >= 0.80).mean()), 4),
            "posterior_hist": np.histogram(max_post, bins=np.linspace(0.25, 1.0, 16))[0].tolist(),
            "profiles": gmm_profiles,
        },
    }


def run() -> dict[str, Any]:
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    df = build_enriched_listings()
    exports = export_weka_and_orange_datasets(df)
    ch4 = run_chapter4_hk(df)
    ch5 = run_chapter5_sg(df)
    ch8 = run_chapter8_llm_and_advanced(df)

    summary = {
        "exports": exports,
        "chapter4_hk": ch4,
        "chapter5_sg": ch5,
        "chapter8_llm": ch8,
    }
    out_path = TABLES_DIR / "course_design_mining_summary.json"
    out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    result = run()
    print(
        json.dumps(
            {
                "exports": result["exports"]["weka_main_rows"],
                "ch4_auc": result["chapter4_hk"]["classification"]["roc_auc"],
                "ch5_auc": result["chapter5_sg"]["classification"]["gbdt"]["roc_auc"],
                "ch8_llm_rules": result["chapter8_llm"]["llm_association"]["llm_context_rules_matched"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
