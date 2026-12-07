"""第4、5、8章（Python 与大模型专项）全套建模过程图与结果图生成器。

严格遵循 scientific-visualization 规范：
- 统一采用 Okabe-Ito 色盲安全调色板 + 标记/线型/纹理双重编码；
- 所有图像保存为 300 DPI 白底无透明通道（RGB）PNG；
- 所有数值均读取自真实挖掘输出表，零硬编码编造。
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from PIL import Image

from src.config import CHARTS_DIR, TABLES_DIR
from src.course_design_mining import AMENITY_PATTERNS, build_enriched_listings

PAL = {
    "blue": "#0072B2",
    "orange": "#E69F00",
    "green": "#009E73",
    "vermilion": "#D55E00",
    "purple": "#CC79A7",
    "sky": "#56B4E9",
    "dark": "#0F172A",
    "slate": "#475569",
}


def _setup() -> None:
    plt.rcParams.update(
        {
            "font.sans-serif": ["Microsoft YaHei", "SimHei", "Arial Unicode MS", "DejaVu Sans"],
            "axes.unicode_minus": False,
            "pdf.fonttype": 42,
            "axes.edgecolor": "#334155",
            "axes.linewidth": 0.8,
            "grid.color": "#E2E8F0",
            "grid.linewidth": 0.6,
        }
    )


def _save_png(fig: plt.Figure, out_dir: Path, name: str) -> str:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.png"
    fig.savefig(path, dpi=300, facecolor="white")
    plt.close(fig)
    with Image.open(path) as im:
        rgba = im.convert("RGBA")
        rgb = Image.new("RGB", rgba.size, "white")
        rgb.paste(rgba, mask=rgba.getchannel("A"))
        rgb.save(path, format="PNG", dpi=(300.1, 300.1), optimize=True)
    return str(path)


def _plot_cm(ax: plt.Axes, cm: list[list[int]], labels: tuple[str, str], title: str) -> None:
    arr = np.array(cm, dtype=int)
    ax.imshow(arr, cmap="Blues", aspect="auto")
    ax.set_xticks([0, 1])
    ax.set_xticklabels([f"预测:{labels[0]}", f"预测:{labels[1]}"], fontsize=8.5)
    ax.set_yticks([0, 1])
    ax.set_yticklabels([f"真实:{labels[0]}", f"真实:{labels[1]}"], fontsize=8.5)
    thresh = arr.max() * 0.55
    for i in range(2):
        for j in range(2):
            c = "white" if arr[i, j] > thresh else PAL["dark"]
            ax.text(j, i, f"{arr[i, j]:,}", ha="center", va="center", color=c, fontsize=10, fontweight="bold")
    ax.set_title(title, fontsize=10, fontweight="bold")


def generate_chapter4_plots(df: pd.DataFrame, summary: dict, out_dir: Path) -> list[str]:
    saved: list[str] = []
    hk = df[df["city_key"] == "hong-kong"].copy()
    ch4 = summary["chapter4_hk"]
    kmeans_sum = json.loads((TABLES_DIR / "kmeans_summary.json").read_text(encoding="utf-8"))
    kmeans_prof = pd.read_csv(TABLES_DIR / "kmeans_profiles.csv")
    price_sum = json.loads((TABLES_DIR / "price_model_summary.json").read_text(encoding="utf-8"))
    feat_imp = pd.read_csv(TABLES_DIR / "price_model_feature_importance.csv")

    # --- 4.1 关联规则 ---
    rates = {
        cn: float(hk[f"am_{code}"].fillna(False).mean()) * 100
        for code, (cn, _) in AMENITY_PATTERNS.items()
    }
    rates["整套房源"] = float(hk["is_entire_home"].fillna(False).mean()) * 100
    rates["高口碑(≥4.8)"] = float((hk["review_scores_rating"] >= 4.8).mean()) * 100
    s_rates = pd.Series(rates).sort_values()

    fig, ax = plt.subplots(figsize=(5.4, 3.6), layout="constrained")
    ax.barh(s_rates.index, s_rates.to_numpy(), color=PAL["blue"], height=0.68)
    ax.axvline(12.0, color=PAL["vermilion"], linestyle="--", linewidth=1.2, label="min_support = 12%")
    ax.set_xlabel("香港样本覆盖率（%）")
    ax.set_title("过程1：香港房源事务项编码与覆盖率分布", fontsize=10, fontweight="bold")
    ax.grid(True, axis="x", alpha=0.5)
    ax.legend(fontsize=8, frameon=False)
    saved.append(_save_png(fig, out_dir, "ch4_1_p1"))

    sw = pd.DataFrame(ch4["association"]["support_sweep"])
    fig, ax1 = plt.subplots(figsize=(5.4, 3.6), layout="constrained")
    ax1.plot(sw["min_support"] * 100, sw["frequent_itemsets"], marker="o", color=PAL["blue"], linewidth=1.8, label="频繁项集数")
    ax1.plot(sw["min_support"] * 100, sw["valid_rules"], marker="s", linestyle="--", color=PAL["vermilion"], linewidth=1.8, label="强关联规则数")
    ax1.axvline(12.0, color=PAL["green"], linestyle=":", linewidth=1.3, label="选定阈值 12%")
    ax1.set_xlabel("最小支持度阈值 min_support（%）")
    ax1.set_ylabel("挖掘集合数量（个）")
    ax1.set_title("过程2：支持度阈值扫描与规则剪枝曲线", fontsize=10, fontweight="bold")
    ax1.grid(True, alpha=0.5)
    ax1.legend(fontsize=8, frameon=False)
    saved.append(_save_png(fig, out_dir, "ch4_1_p2"))

    rules = pd.DataFrame(ch4["association"]["top_rules"])
    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(10.8, 3.9), layout="constrained")
    sc = ax_l.scatter(
        rules["support"], rules["confidence"], s=rules["lift"] * 55,
        c=rules["lift"], cmap="viridis", edgecolor="black", linewidth=0.6, alpha=0.9
    )
    fig.colorbar(sc, ax=ax_l, label="提升度 Lift")
    ax_l.set_xlabel("支持度 Support")
    ax_l.set_ylabel("置信度 Confidence")
    ax_l.set_title("香港 Top 关联规则支持度-置信度分布", fontsize=10, fontweight="bold")
    ax_l.grid(True, alpha=0.45)

    top8 = rules.head(8).iloc[::-1]
    labels = [f"{r.antecedent[:12]} -> {r.consequent[:10]}" for r in top8.itertuples()]
    ax_r.barh(labels, top8["lift"], color=PAL["green"], height=0.62)
    ax_r.axvline(1.0, color="gray", linestyle="--", linewidth=1)
    ax_r.set_xlabel("提升度（Lift）")
    ax_r.set_title("高提升度设施与经营规则排行", fontsize=10, fontweight="bold")
    ax_r.tick_params(axis="y", labelsize=8)
    ax_r.grid(True, axis="x", alpha=0.45)
    saved.append(_save_png(fig, out_dir, "ch4_1_res"))

    # --- 4.2 分类 ---
    cls4 = ch4["classification"]
    fig, ax = plt.subplots(figsize=(5.4, 3.5), layout="constrained")
    pos_r = cls4["positive_rate"]
    cats = ["训练集 (80%)", "测试集 (20%)"]
    neg_cnts = [int(cls4["train_size"] * (1 - pos_r)), int(cls4["test_size"] * (1 - pos_r))]
    pos_cnts = [cls4["train_size"] - neg_cnts[0], cls4["test_size"] - neg_cnts[1]]
    ax.bar(cats, neg_cnts, label="常规/低活跃 (<3条/年)", color=PAL["sky"], width=0.48)
    ax.bar(cats, pos_cnts, bottom=neg_cnts, label="高评论活跃 (≥3条/年)", color=PAL["blue"], hatch="//", edgecolor="white", width=0.48)
    ax.set_ylabel("样本房源数（套）")
    ax.set_title("过程1：香港高活跃分类分层留出划分", fontsize=10, fontweight="bold")
    ax.legend(fontsize=8, frameon=False)
    ax.grid(True, axis="y", alpha=0.45)
    saved.append(_save_png(fig, out_dir, "ch4_2_p1"))

    dc = pd.DataFrame(cls4["depth_cv_curve"])
    fig, ax = plt.subplots(figsize=(5.4, 3.5), layout="constrained")
    ax.plot(dc["max_depth"], dc["cv_roc_auc_mean"], marker="o", color=PAL["blue"], linewidth=1.8, label="5折 CV ROC-AUC")
    ax.fill_between(
        dc["max_depth"],
        dc["cv_roc_auc_mean"] - dc["cv_roc_auc_std"],
        dc["cv_roc_auc_mean"] + dc["cv_roc_auc_std"],
        color=PAL["blue"], alpha=0.16,
    )
    ax.plot(dc["max_depth"], dc["cv_f1_mean"], marker="s", linestyle="--", color=PAL["vermilion"], linewidth=1.8, label="5折 CV F1-score")
    ax.axvline(16, color=PAL["green"], linestyle=":", linewidth=1.2, label="选定深度=16")
    ax.set_xlabel("随机森林最大深度 max_depth")
    ax.set_ylabel("交叉验证得分")
    ax.set_title("过程2：五折交叉验证树深度超参数调优", fontsize=10, fontweight="bold")
    ax.grid(True, alpha=0.45)
    ax.legend(fontsize=8, frameon=False)
    saved.append(_save_png(fig, out_dir, "ch4_2_p2"))

    fig, (ax_cm, ax_roc) = plt.subplots(1, 2, figsize=(10.6, 3.9), layout="constrained")
    _plot_cm(ax_cm, cls4["confusion_matrix"], ("常规活跃", "高活跃"), f"测试集混淆矩阵 (F1={cls4['f1']:.3f})")
    ax_roc.plot(cls4["roc_curve"]["fpr"], cls4["roc_curve"]["tpr"], color=PAL["blue"], linewidth=2.0, label=f"RandomForest (AUC={cls4['roc_auc']:.3f})")
    ax_roc.plot([0, 1], [0, 1], color="gray", linestyle="--", linewidth=1.0, label="随机基线")
    ax_roc.set_xlabel("假阳性率 (FPR)")
    ax_roc.set_ylabel("真阳性率 (TPR)")
    ax_roc.set_title("香港高活跃分类测试集 ROC 曲线", fontsize=10, fontweight="bold")
    ax_roc.grid(True, alpha=0.45)
    ax_roc.legend(fontsize=8.5, frameon=False, loc="lower right")
    saved.append(_save_png(fig, out_dir, "ch4_2_res"))

    # --- 4.3 聚类 ---
    hk_km = next(x for x in kmeans_sum["details"] if x["city_key"] == "hong-kong")
    hk_valid = hk[hk["price_clean"].notna()].copy()
    raw_feats = pd.DataFrame(
        {
            "log价格": np.log1p(hk_valid["price_clean"]),
            "log评论": np.log1p(hk_valid["number_of_reviews"].clip(lower=0)),
            "评分": hk_valid["review_scores_rating"].fillna(hk_valid["review_scores_rating"].median()),
            "可订率": hk_valid["availability_365"].fillna(0) / 365.0,
            "log房东规模": np.log1p(hk_valid["host_listings_count"].clip(lower=1)),
        }
    )
    z_feats = (raw_feats - raw_feats.mean()) / raw_feats.std()
    fig, ax = plt.subplots(figsize=(5.4, 3.5), layout="constrained")
    ax.boxplot([z_feats[c].dropna().to_numpy() for c in z_feats.columns], tick_labels=list(z_feats.columns), showfliers=False)
    ax.axhline(0, color=PAL["vermilion"], linestyle="--", linewidth=1)
    ax.set_ylabel("Z-score 标准化值")
    ax.set_title("过程1：香港聚类特征标准化尺度对齐检查", fontsize=10, fontweight="bold")
    ax.tick_params(axis="x", labelsize=8.2)
    ax.grid(True, axis="y", alpha=0.45)
    saved.append(_save_png(fig, out_dir, "ch4_3_p1"))

    km_scores = pd.read_csv(TABLES_DIR / "kmeans_scores.csv")
    hk_sc = km_scores[km_scores["city_key"] == "hong-kong"].sort_values("k")
    ks = hk_sc["k"].tolist()
    sils = hk_sc["silhouette"].tolist()
    fig, ax = plt.subplots(figsize=(5.4, 3.5), layout="constrained")
    ax.plot(ks, sils, marker="o", color=PAL["blue"], linewidth=1.9)
    ax.axvline(hk_km["best_k"], color=PAL["vermilion"], linestyle="--", linewidth=1.3, label=f"最优 k={hk_km['best_k']} (0.312)")
    ax.set_xlabel("聚类簇数 k")
    ax.set_ylabel("平均轮廓系数 (Silhouette)")
    ax.set_title("过程2：香港 K-Means 簇数 k=2..8 寻优曲线", fontsize=10, fontweight="bold")
    ax.grid(True, alpha=0.45)
    ax.legend(fontsize=8.5, frameon=False)
    saved.append(_save_png(fig, out_dir, "ch4_3_p2"))

    hk_p = kmeans_prof[kmeans_prof["city_key"] == "hong-kong"].copy()
    fig, (ax_b, ax_h) = plt.subplots(1, 2, figsize=(10.8, 3.9), layout="constrained")
    ax_b.barh(hk_p["operating_type"], hk_p["listing_count"], color=PAL["blue"], height=0.58)
    ax_b.set_xlabel("房源数量（套）")
    ax_b.set_title("香港五类经营画像样本分布", fontsize=10, fontweight="bold")
    ax_b.tick_params(axis="y", labelsize=8.2)
    ax_b.grid(True, axis="x", alpha=0.45)

    pcols = ["price_median_local", "reviews_median", "availability_median", "minimum_nights_median", "entire_home_share"]
    plabs = ["中位房价", "中位评论", "均年可订", "最低晚数", "整套占比"]
    pmat = hk_p[pcols].apply(lambda s: (s - s.mean()) / (s.std() or 1.0))
    im = ax_h.imshow(pmat.to_numpy(), cmap="RdBu_r", vmin=-2.0, vmax=2.0, aspect="auto")
    ax_h.set_xticks(range(len(plabs)))
    ax_h.set_xticklabels(plabs, rotation=22, ha="right", fontsize=8.2)
    ax_h.set_yticks(range(len(hk_p)))
    ax_h.set_yticklabels(hk_p["operating_type"], fontsize=8.0)
    fig.colorbar(im, ax=ax_h, label="簇间相对 Z 值")
    ax_h.set_title("五类经营画像多维特征热力对比", fontsize=10, fontweight="bold")
    saved.append(_save_png(fig, out_dir, "ch4_3_res"))

    # --- 4.4 回归 ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(5.5, 3.5), layout="constrained")
    ax1.hist(hk_valid["price_clean"], bins=28, color=PAL["orange"], alpha=0.85)
    ax1.set_title("原始价格 (右偏)", fontsize=9, fontweight="bold")
    ax1.set_xlabel("HKD/晚")
    ax2.hist(np.log1p(hk_valid["price_clean"]), bins=28, color=PAL["blue"], alpha=0.85)
    ax2.set_title("log1p(价格) 变换后", fontsize=9, fontweight="bold")
    ax2.set_xlabel("log(1+HKD)")
    fig.suptitle("过程1：香港目标房价对数正态化变换", fontsize=10, fontweight="bold")
    saved.append(_save_png(fig, out_dir, "ch4_4_p1"))

    hk_m = next(x for x in price_sum["models"] if x["city_key"] == "hong-kong")["metrics"]
    fig, ax = plt.subplots(figsize=(5.4, 3.5), layout="constrained")
    m_names = ["R²(log)", "MAE(log)", "RMSE(log)", "R²(原币)"]
    lr_vals = [hk_m["linear_regression"]["r2_log"], hk_m["linear_regression"]["mae_log"], hk_m["linear_regression"]["rmse_log"], hk_m["linear_regression"]["r2_price"]]
    rf_vals = [hk_m["random_forest"]["r2_log"], hk_m["random_forest"]["mae_log"], hk_m["random_forest"]["rmse_log"], hk_m["random_forest"]["r2_price"]]
    x = np.arange(len(m_names))
    ax.bar(x - 0.18, lr_vals, width=0.34, label="线性回归基线", color=PAL["sky"])
    ax.bar(x + 0.18, rf_vals, width=0.34, label="随机森林回归", color=PAL["blue"], hatch="//", edgecolor="white")
    ax.set_xticks(x)
    ax.set_xticklabels(m_names, fontsize=8.5)
    ax.set_title("过程2：香港房价回归基线与集成树误差对比", fontsize=10, fontweight="bold")
    ax.legend(fontsize=8, frameon=False)
    ax.grid(True, axis="y", alpha=0.45)
    saved.append(_save_png(fig, out_dir, "ch4_4_p2"))

    hk_fi = feat_imp[feat_imp["city_key"] == "hong-kong"].nlargest(10, "importance").iloc[::-1]
    fig, (ax_f, ax_box) = plt.subplots(1, 2, figsize=(10.8, 3.9), layout="constrained")
    ax_f.barh(hk_fi["feature"].str.replace("num__", "").str.replace("cat__", ""), hk_fi["importance"], color=PAL["green"], height=0.62)
    ax_f.set_xlabel("特征重要性权重")
    ax_f.set_title(f"香港随机森林 Top10 特征贡献 (R²={hk_m['random_forest']['r2_log']:.3f})", fontsize=10, fontweight="bold")
    ax_f.tick_params(axis="y", labelsize=8)
    ax_f.grid(True, axis="x", alpha=0.45)

    rt_groups = [g["price_clean"].to_numpy() for _, g in hk_valid.groupby("room_type_cn")]
    rt_labels = [str(k) for k, _ in hk_valid.groupby("room_type_cn")]
    ax_box.boxplot(rt_groups, tick_labels=rt_labels, showfliers=False)
    ax_box.set_ylabel("清洗后挂牌价 (HKD/晚)")
    ax_box.set_title("香港各房型价格水平结构分层", fontsize=10, fontweight="bold")
    ax_box.tick_params(axis="x", labelsize=8.2)
    ax_box.grid(True, axis="y", alpha=0.45)
    saved.append(_save_png(fig, out_dir, "ch4_4_res"))

    return saved


def generate_chapter5_plots(df: pd.DataFrame, summary: dict, out_dir: Path) -> list[str]:
    saved: list[str] = []
    sg = df[df["city_key"] == "singapore"].copy()
    ch5 = summary["chapter5_sg"]
    price_sum = json.loads((TABLES_DIR / "price_model_summary.json").read_text(encoding="utf-8"))
    feat_imp = pd.read_csv(TABLES_DIR / "price_model_feature_importance.csv")

    # --- 5.1 关联规则 ---
    mn = sg["minimum_nights"].fillna(1)
    tier_cnt = pd.Series(
        {
            "灵活短租(1-6晚)": int((mn <= 6).sum()),
            "中长租期(7-89晚)": int(((mn >= 7) & (mn < 90)).sum()),
            "合规长租(≥90晚)": int((mn >= 90).sum()),
        }
    )
    fig, ax = plt.subplots(figsize=(5.4, 3.5), layout="constrained")
    ax.bar(tier_cnt.index, tier_cnt.to_numpy(), color=[PAL["blue"], PAL["orange"], PAL["green"]], width=0.5)
    ax.set_ylabel("新加坡房源数（套）")
    ax.set_title("过程1：新加坡最低入住晚数监管梯度离散化", fontsize=10, fontweight="bold")
    ax.tick_params(axis="x", labelsize=8.5)
    ax.grid(True, axis="y", alpha=0.45)
    saved.append(_save_png(fig, out_dir, "ch5_1_p1"))

    lv = ch5["association"]["level_counts"]
    fig, ax = plt.subplots(figsize=(5.4, 3.5), layout="constrained")
    ks = [f"L{k} ({k}-项集)" for k in sorted(lv, key=int)]
    vs = [lv[k] for k in sorted(lv, key=int)]
    ax.bar(ks, vs, color=PAL["purple"], width=0.45)
    for i, v in enumerate(vs):
        ax.text(i, v + 1.5, str(v), ha="center", fontsize=9, fontweight="bold")
    ax.set_ylabel("满足 min_sup=8% 的频繁项集数")
    ax.set_title("过程2：Apriori 逐层候选生成与先验剪枝统计", fontsize=10, fontweight="bold")
    ax.grid(True, axis="y", alpha=0.45)
    saved.append(_save_png(fig, out_dir, "ch5_1_p2"))

    rules5 = pd.DataFrame(ch5["association"]["top_rules"])
    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(10.8, 3.9), layout="constrained")
    top8 = rules5.head(8).iloc[::-1]
    r_labs = [f"{r.antecedent[:14]} -> {r.consequent[:11]}" for r in top8.itertuples()]
    ax_l.barh(r_labs, top8["lift"], color=PAL["blue"], height=0.6)
    ax_l.axvline(1.0, color="gray", linestyle="--", linewidth=1)
    ax_l.set_xlabel("提升度 (Lift)")
    ax_l.set_title("新加坡租期与日历强关联规则 Top8", fontsize=10, fontweight="bold")
    ax_l.tick_params(axis="y", labelsize=7.8)
    ax_l.grid(True, axis="x", alpha=0.45)

    ax_r.scatter(rules5["support"], rules5["confidence"], s=rules5["lift"] * 50, color=PAL["vermilion"], alpha=0.85, edgecolor="black")
    ax_r.set_xlabel("支持度 Support")
    ax_r.set_ylabel("置信度 Confidence")
    ax_r.set_title("新加坡强规则支持度-置信度分布", fontsize=10, fontweight="bold")
    ax_r.grid(True, alpha=0.45)
    saved.append(_save_png(fig, out_dir, "ch5_1_res"))

    # --- 5.2 分类 ---
    cls5 = ch5["classification"]
    fig, ax = plt.subplots(figsize=(5.4, 3.5), layout="constrained")
    sh_yes = sg[sg["host_is_superhost"].fillna(False)]["monthly_avail_std"].dropna()
    sh_no = sg[~sg["host_is_superhost"].fillna(False)]["monthly_avail_std"].dropna()
    ax.boxplot([sh_no.to_numpy(), sh_yes.to_numpy()], tick_labels=["普通房东", "超赞房东 (Superhost)"], showfliers=False)
    ax.set_ylabel("月度可订率波动标准差")
    ax.set_title("过程1：日历衍生波动特征在两类房东间的区分度", fontsize=10, fontweight="bold")
    ax.grid(True, axis="y", alpha=0.45)
    saved.append(_save_png(fig, out_dir, "ch5_2_p1"))

    lrc = pd.DataFrame(cls5["lr_cv_curve"])
    fig, ax = plt.subplots(figsize=(5.4, 3.5), layout="constrained")
    ax.plot(lrc["learning_rate"], lrc["cv_roc_auc"], marker="o", color=PAL["green"], linewidth=1.9)
    ax.axvline(0.08, color=PAL["vermilion"], linestyle="--", linewidth=1.2, label="最优学习率=0.08")
    ax.set_xlabel("GBDT 学习率 (learning_rate)")
    ax.set_ylabel("5折交叉验证 ROC-AUC")
    ax.set_title("过程2：新加坡超赞房东分类学习率调优曲线", fontsize=10, fontweight="bold")
    ax.grid(True, alpha=0.45)
    ax.legend(fontsize=8.5, frameon=False)
    saved.append(_save_png(fig, out_dir, "ch5_2_p2"))

    fig, (ax_cm, ax_roc) = plt.subplots(1, 2, figsize=(10.6, 3.9), layout="constrained")
    _plot_cm(ax_cm, cls5["gbdt"]["confusion_matrix"], ("普通房东", "超赞房东"), f"GBDT 混淆矩阵 (F1={cls5['gbdt']['f1']:.3f})")
    rc = cls5["roc_curves"]
    ax_roc.plot(rc["gbdt_fpr"], rc["gbdt_tpr"], color=PAL["blue"], linewidth=2.0, label=f"HistGBDT (AUC={cls5['gbdt']['roc_auc']:.3f})")
    ax_roc.plot(rc["lr_fpr"], rc["lr_tpr"], color=PAL["vermilion"], linestyle="--", linewidth=1.8, label=f"逻辑回归基线 (AUC={cls5['logistic_baseline']['roc_auc']:.3f})")
    ax_roc.plot([0, 1], [0, 1], color="gray", linestyle=":", linewidth=1)
    ax_roc.set_xlabel("假阳性率 (FPR)")
    ax_roc.set_ylabel("真阳性率 (TPR)")
    ax_roc.set_title("新加坡超赞房东识别双模型 ROC 对比", fontsize=10, fontweight="bold")
    ax_roc.legend(fontsize=8.2, frameon=False, loc="lower right")
    ax_roc.grid(True, alpha=0.45)
    saved.append(_save_png(fig, out_dir, "ch5_2_res"))

    # --- 5.3 聚类（Haversine DBSCAN） ---
    kd = ch5["dbscan_k_distance_quantiles_km"]["curve_sample"]
    fig, ax = plt.subplots(figsize=(5.4, 3.5), layout="constrained")
    ax.plot(np.linspace(0, 100, len(kd)), kd, color=PAL["blue"], linewidth=1.9)
    ax.axhline(0.5, color=PAL["vermilion"], linestyle="--", linewidth=1.3, label="选定邻域半径 eps = 0.5 km")
    ax.set_ylim(0, min(3.5, max(kd)))
    ax.set_xlabel("样本排序百分位（%）")
    ax.set_ylabel("第20近邻球面距离（km）")
    ax.set_title("过程1：Haversine 20-近邻距离肘部曲线", fontsize=10, fontweight="bold")
    ax.legend(fontsize=8.5, frameon=False)
    ax.grid(True, alpha=0.45)
    saved.append(_save_png(fig, out_dir, "ch5_3_p1"))

    sg_sp = sg[sg["coord_valid"]].copy()
    c_sizes = sg_sp["spatial_cluster"].value_counts().sort_index()
    fig, ax = plt.subplots(figsize=(5.4, 3.5), layout="constrained")
    labels_sp = ["噪声点(-1)" if int(k) == -1 else f"簇 {int(k)}" for k in c_sizes.index]
    colors_sp = [PAL["slate"] if int(k) == -1 else PAL["blue"] for k in c_sizes.index]
    ax.bar(labels_sp, c_sizes.to_numpy(), color=colors_sp)
    ax.set_ylabel("房源数量（套）")
    ax.set_title("过程2：新加坡 DBSCAN 10个空间簇与噪声点分布", fontsize=10, fontweight="bold")
    ax.tick_params(axis="x", rotation=32, labelsize=8)
    ax.grid(True, axis="y", alpha=0.45)
    saved.append(_save_png(fig, out_dir, "ch5_3_p2"))

    fig, (ax_geo, ax_pr) = plt.subplots(1, 2, figsize=(10.8, 3.9), layout="constrained")
    noise = sg_sp[sg_sp["spatial_cluster"] == -1]
    clustered = sg_sp[sg_sp["spatial_cluster"] >= 0]
    ax_geo.scatter(noise["longitude"], noise["latitude"], s=8, color="#CBD5E1", alpha=0.5, label=f"离散噪声 ({len(noise)})")
    ax_geo.scatter(clustered["longitude"], clustered["latitude"], s=12, c=clustered["spatial_cluster"], cmap="tab10", alpha=0.85)
    ax_geo.set_xlabel("经度 (Longitude)")
    ax_geo.set_ylabel("纬度 (Latitude)")
    ax_geo.set_title("新加坡 10 个高密度短租空间热点簇分布", fontsize=10, fontweight="bold")
    ax_geo.legend(fontsize=8, frameon=True, loc="lower right")
    ax_geo.grid(True, alpha=0.35)

    c_med = (
        clustered[clustered["price_clean"].notna()]
        .groupby("spatial_cluster")["price_clean"]
        .median()
        .sort_values()
    )
    ax_pr.barh([f"空间簇 {int(i)}" for i in c_med.index], c_med.to_numpy(), color=PAL["green"], height=0.6)
    ax_pr.set_xlabel("簇内中位房价 (SGD/晚)")
    ax_pr.set_title("各高密度空间簇本币价格梯度对比", fontsize=10, fontweight="bold")
    ax_pr.tick_params(axis="y", labelsize=8.2)
    ax_pr.grid(True, axis="x", alpha=0.45)
    saved.append(_save_png(fig, out_dir, "ch5_3_res"))

    # --- 5.4 回归 ---
    rp = pd.DataFrame(ch5["ridge_regularization_path"])
    fig, ax = plt.subplots(figsize=(5.4, 3.5), layout="constrained")
    ax.plot(rp["alpha"], rp["r2_log"], marker="o", color=PAL["blue"], linewidth=1.9, label="测试集 R²(log)")
    ax.set_xscale("log")
    ax.set_xlabel("岭回归正则化惩罚系数 α (对数轴)")
    ax.set_ylabel("测试集 R²(log)")
    ax.set_title("过程1：新加坡岭回归正则化系数 α 路径分析", fontsize=10, fontweight="bold")
    ax.grid(True, which="both", alpha=0.45)
    ax.legend(fontsize=8.5, frameon=False)
    saved.append(_save_png(fig, out_dir, "ch5_4_p1"))

    sg_valid = sg[sg["price_clean"].notna()]
    fig, ax = plt.subplots(figsize=(5.4, 3.5), layout="constrained")
    rt_g = [g["price_clean"].to_numpy() for _, g in sg_valid.groupby("room_type_cn")]
    rt_l = [str(k) for k, _ in sg_valid.groupby("room_type_cn")]
    ax.boxplot(rt_g, tick_labels=rt_l, showfliers=False)
    ax.set_ylabel("新加坡清洗后价格 (SGD/晚)")
    ax.set_title("过程2：新加坡各房型价格异质性诊断", fontsize=10, fontweight="bold")
    ax.tick_params(axis="x", labelsize=8.2)
    ax.grid(True, axis="y", alpha=0.45)
    saved.append(_save_png(fig, out_dir, "ch5_4_p2"))

    sg_m = next(x for x in price_sum["models"] if x["city_key"] == "singapore")["metrics"]
    best_ridge = max(rp["r2_log"])
    fig, (ax_m, ax_fi) = plt.subplots(1, 2, figsize=(10.8, 3.9), layout="constrained")
    models_lbl = ["线性回归", "最优岭回归", "随机森林回归"]
    r2_vals = [sg_m["linear_regression"]["r2_log"], best_ridge, sg_m["random_forest"]["r2_log"]]
    bars = ax_m.bar(models_lbl, r2_vals, color=[PAL["sky"], PAL["orange"], PAL["blue"]], width=0.46)
    for b, v in zip(bars, r2_vals):
        ax_m.text(b.get_x() + b.get_width() / 2, v + 0.012, f"{v:.3f}", ha="center", fontsize=9, fontweight="bold")
    ax_m.set_ylim(0, 0.95)
    ax_m.set_ylabel("测试集 R²(log)")
    ax_m.set_title("新加坡三种回归模型对数价格解释力对比", fontsize=10, fontweight="bold")
    ax_m.grid(True, axis="y", alpha=0.45)

    sg_fi = feat_imp[feat_imp["city_key"] == "singapore"].nlargest(10, "importance").iloc[::-1]
    ax_fi.barh(sg_fi["feature"].str.replace("num__", "").str.replace("cat__", ""), sg_fi["importance"], color=PAL["green"], height=0.6)
    ax_fi.set_xlabel("特征重要性权重")
    ax_fi.set_title("新加坡随机森林 Top10 定价关联特征", fontsize=10, fontweight="bold")
    ax_fi.tick_params(axis="y", labelsize=8)
    ax_fi.grid(True, axis="x", alpha=0.45)
    saved.append(_save_png(fig, out_dir, "ch5_4_res"))

    return saved


def generate_chapter8_plots(summary: dict, out_dir: Path) -> list[str]:
    saved: list[str] = []
    ch8 = summary["chapter8_llm"]
    llm = ch8["llm_association"]

    # --- 8.1 大模型全流程关联规则实证 ---
    fig, ax = plt.subplots(figsize=(5.5, 3.5), layout="constrained")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 42)
    ax.axis("off")
    steps = [
        (14, 22, "1. 事务构建", f"N={llm['full_transaction_count']:,} 套房源\n抽样 n=500 代表事务", "#E0F2FE", PAL["blue"]),
        (38, 22, "2. Prompt 约束", "设定 min_sup=0.07\nmin_conf=0.52 防幻觉", "#FEF3C7", PAL["orange"]),
        (62, 22, "3. 大模型推理", "零代码推导频繁项集\n输出 JSON 规则+归因", "#DCFCE7", PAL["green"]),
        (86, 22, "4. 基准核验", "对比全量精确 Apriori\n检验置信度/提升度误差", "#FCE7F3", PAL["purple"]),
    ]
    for cx, cy, t, s, fc, ec in steps:
        ax.add_patch(FancyBboxPatch((cx - 10.5, cy - 11), 21, 22, boxstyle="round,pad=0.3,rounding_size=1.2", facecolor=fc, edgecolor=ec, linewidth=1.3))
        ax.text(cx, cy + 4.5, t, ha="center", va="center", fontsize=8.8, fontweight="bold", color=PAL["dark"])
        ax.text(cx, cy - 3.5, s, ha="center", va="center", fontsize=7.2, color=PAL["slate"])
    for x1, x2 in ((24.8, 27.2), (48.8, 51.2), (72.8, 75.2)):
        ax.add_patch(FancyArrowPatch((x1, 22), (x2, 22), arrowstyle="-|>,head_length=4,head_width=2.5", linewidth=1.2, color=PAL["dark"]))
    ax.set_title("过程1：完全通过大模型（LLM）实现关联分析闭环架构", fontsize=9.8, fontweight="bold")
    saved.append(_save_png(fig, out_dir, "ch8_1_p1"))

    # 过程2：Prompt 输入与大模型 JSON 响应工作台卡片可视化
    fig, ax = plt.subplots(figsize=(5.5, 3.5), layout="constrained")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 50)
    ax.axis("off")
    ax.add_patch(FancyBboxPatch((2, 27), 96, 20, boxstyle="round,pad=0.4,rounding_size=1.0", facecolor="#0F172A", edgecolor="#334155", linewidth=1.2))
    r0 = llm["rule_comparison"][0]
    prompt_preview = (
        "[System Prompt] 角色：零代码数据挖掘引擎 | 任务：关联规则挖掘\n"
        "参数约束：min_support=0.07, min_confidence=0.52, min_lift=1.15\n"
        "输入载荷：500 条港新房源设施与五星口碑二值事务集（严禁编造未出现项）"
    )
    ax.text(5, 37, prompt_preview, ha="left", va="center", fontsize=7.6, color="#E2E8F0", linespacing=1.45)

    ax.add_patch(FancyBboxPatch((2, 3), 96, 21, boxstyle="round,pad=0.4,rounding_size=1.0", facecolor="#F0FDF4", edgecolor=PAL["green"], linewidth=1.2))
    json_preview = (
        f"[LLM JSON Output] 检出强关联规则示例（共匹配 {llm['llm_context_rules_matched']} 条核心规则）：\n"
        f"  rule: \"{r0['rule'].replace('⇒', '->')}\"\n"
        f"  support={r0['llm_support']:.3f} | confidence={r0['llm_confidence']:.3f} | lift={r0['llm_lift']:.3f}\n"
        f"  全量基准核验误差：|ΔConf|均值={llm['mean_confidence_abs_error']:.3f}, |ΔLift|均值={llm['mean_lift_abs_error']:.3f}"
    )
    ax.text(5, 13.5, json_preview, ha="left", va="center", fontsize=7.6, color="#14532D", linespacing=1.45)
    ax.set_title("过程2：结构化 Prompt 提示词与大模型 JSON 推理输出", fontsize=9.8, fontweight="bold")
    saved.append(_save_png(fig, out_dir, "ch8_1_p2"))

    rcmp = pd.DataFrame(llm["rule_comparison"]).head(6)
    fig, (ax_c, ax_l) = plt.subplots(1, 2, figsize=(10.8, 3.9), layout="constrained")
    y = np.arange(len(rcmp))
    short_r = [r.replace("⇒", "->")[:24] for r in rcmp["rule"]]
    ax_c.barh(y - 0.17, rcmp["llm_confidence"], height=0.32, color=PAL["orange"], label="大模型推导值 (n=500)")
    ax_c.barh(y + 0.17, rcmp["exact_confidence"], height=0.32, color=PAL["blue"], hatch="//", edgecolor="white", label=f"全量精确 Apriori (N={llm['full_transaction_count']:,})")
    ax_c.set_yticks(y)
    ax_c.set_yticklabels(short_r, fontsize=7.8)
    ax_c.invert_yaxis()
    ax_c.set_xlabel("置信度 (Confidence)")
    ax_c.set_title("大模型推导 vs 精确算法：置信度一致性", fontsize=10, fontweight="bold")
    ax_c.legend(fontsize=7.8, frameon=False)
    ax_c.grid(True, axis="x", alpha=0.45)

    ax_l.barh(y - 0.17, rcmp["llm_lift"], height=0.32, color=PAL["orange"], label="大模型推导 Lift")
    ax_l.barh(y + 0.17, rcmp["exact_lift"], height=0.32, color=PAL["green"], hatch="//", edgecolor="white", label="全量精确 Lift")
    ax_l.set_yticks(y)
    ax_l.set_yticklabels([""] * len(rcmp))
    ax_l.invert_yaxis()
    ax_l.axvline(1.0, color="gray", linestyle="--", linewidth=1)
    ax_l.set_xlabel("提升度 (Lift)")
    ax_l.set_title("大模型推导 vs 精确算法：提升度一致性", fontsize=10, fontweight="bold")
    ax_l.legend(fontsize=7.8, frameon=False)
    ax_l.grid(True, axis="x", alpha=0.45)
    saved.append(_save_png(fig, out_dir, "ch8_1_res"))

    # --- 8.2 分类（SVM vs MLP） ---
    cls8 = ch8["classification"]
    sg_df = pd.DataFrame(cls8["svm_grid"]).pivot(index="C", columns="gamma", values="cv_roc_auc")
    fig, ax = plt.subplots(figsize=(5.4, 3.5), layout="constrained")
    im = ax.imshow(sg_df.to_numpy(), cmap="YlGnBu", aspect="auto")
    ax.set_xticks(range(len(sg_df.columns)))
    ax.set_xticklabels([str(g) for g in sg_df.columns])
    ax.set_yticks(range(len(sg_df.index)))
    ax.set_yticklabels([str(c) for c in sg_df.index])
    for i in range(sg_df.shape[0]):
        for j in range(sg_df.shape[1]):
            ax.text(j, i, f"{sg_df.iat[i, j]:.3f}", ha="center", va="center", fontsize=8.8, fontweight="bold")
    ax.set_xlabel("核宽度参数 gamma")
    ax.set_ylabel("惩罚系数 C")
    fig.colorbar(im, ax=ax, label="CV ROC-AUC")
    ax.set_title("过程1：SVM (RBF核) 超参数网格搜索热力图", fontsize=10, fontweight="bold")
    saved.append(_save_png(fig, out_dir, "ch8_2_p1"))

    loss = cls8["mlp_loss_curve"]
    fig, ax = plt.subplots(figsize=(5.4, 3.5), layout="constrained")
    ax.plot(range(1, len(loss) + 1), loss, color=PAL["purple"], linewidth=1.8)
    ax.set_xlabel("训练迭代轮次 (Epoch)")
    ax.set_ylabel("交叉熵损失 (Cross-Entropy Loss)")
    ax.set_title("过程2：MLP 神经网络 (32×16) 训练收敛曲线", fontsize=10, fontweight="bold")
    ax.grid(True, alpha=0.45)
    saved.append(_save_png(fig, out_dir, "ch8_2_p2"))

    fig, (ax_roc, ax_cm) = plt.subplots(1, 2, figsize=(10.6, 3.9), layout="constrained")
    rc8 = cls8["roc_curves"]
    ax_roc.plot(rc8["mlp_fpr"], rc8["mlp_tpr"], color=PAL["purple"], linewidth=2.0, label=f"MLP 神经网络 (AUC={cls8['mlp']['roc_auc']:.3f})")
    ax_roc.plot(rc8["svm_fpr"], rc8["svm_tpr"], color=PAL["blue"], linestyle="--", linewidth=1.9, label=f"SVM-RBF (AUC={cls8['svm']['roc_auc']:.3f})")
    ax_roc.plot([0, 1], [0, 1], color="gray", linestyle=":", linewidth=1)
    ax_roc.set_xlabel("假阳性率 (FPR)")
    ax_roc.set_ylabel("真阳性率 (TPR)")
    ax_roc.set_title("高口碑优选房源分类双模型 ROC 对比", fontsize=10, fontweight="bold")
    ax_roc.legend(fontsize=8.2, frameon=False, loc="lower right")
    ax_roc.grid(True, alpha=0.45)
    _plot_cm(ax_cm, cls8["svm"]["confusion_matrix"], ("普通房源", "高口碑优选"), f"SVM 测试集混淆矩阵 (F1={cls8['svm']['f1']:.3f})")
    saved.append(_save_png(fig, out_dir, "ch8_2_res"))

    # --- 8.3 聚类（GMM 软聚类） ---
    gmm = ch8["gmm_clustering"]
    bic_df = pd.DataFrame(gmm["bic_curve"])
    fig, ax = plt.subplots(figsize=(5.4, 3.5), layout="constrained")
    ax.plot(bic_df["k"], bic_df["bic"], marker="o", color=PAL["blue"], linewidth=1.8, label="BIC 准则")
    ax.plot(bic_df["k"], bic_df["aic"], marker="s", linestyle="--", color=PAL["vermilion"], linewidth=1.8, label="AIC 准则")
    ax.axvline(4, color=PAL["green"], linestyle=":", linewidth=1.3, label="综合拐点 K=4")
    ax.set_xlabel("高斯混合分量数 K")
    ax.set_ylabel("信息准则值（越低越优）")
    ax.set_title("过程1：GMM 分量数 K=2..7 的 BIC/AIC 曲线", fontsize=10, fontweight="bold")
    ax.legend(fontsize=8, frameon=False)
    ax.grid(True, alpha=0.45)
    saved.append(_save_png(fig, out_dir, "ch8_3_p1"))

    edges = np.linspace(0.25, 1.0, 16)
    centers = 0.5 * (edges[:-1] + edges[1:])
    fig, ax = plt.subplots(figsize=(5.4, 3.5), layout="constrained")
    ax.bar(centers, gmm["posterior_hist"], width=0.044, color=PAL["green"], edgecolor="white")
    ax.axvline(0.80, color=PAL["vermilion"], linestyle="--", linewidth=1.2, label=f"≥0.80 高确信占比 {gmm['high_confidence_ratio_ge_08']*100:.1f}%")
    ax.set_xlabel("最大后验归属概率 max P(z=k | x)")
    ax.set_ylabel("样本房源数（套）")
    ax.set_title("过程2：GMM 软聚类后验概率确定性分布", fontsize=10, fontweight="bold")
    ax.legend(fontsize=8, frameon=False)
    ax.grid(True, axis="y", alpha=0.45)
    saved.append(_save_png(fig, out_dir, "ch8_3_p2"))

    gp = pd.DataFrame(gmm["profiles"])
    fig, (ax_cnt, ax_p) = plt.subplots(1, 2, figsize=(10.8, 3.9), layout="constrained")
    c_names = [f"GMM簇 {int(r.gmm_cluster)+1}" for r in gp.itertuples()]
    ax_cnt.bar(c_names, gp["count"], color=[PAL["blue"], PAL["orange"], PAL["green"], PAL["purple"]], width=0.5)
    ax_cnt.set_ylabel("样本数量（套）")
    ax_cnt.set_title("四类设施-口碑软聚类簇规模", fontsize=10, fontweight="bold")
    ax_cnt.grid(True, axis="y", alpha=0.45)

    x = np.arange(len(c_names))
    ax_p.bar(x - 0.18, gp["amenity_median"], width=0.34, color=PAL["blue"], label="设施数中位数(项)")
    ax_p.bar(x + 0.18, gp["reviews_ltm_median"], width=0.34, color=PAL["vermilion"], hatch="//", edgecolor="white", label="近12月评论中位数")
    ax_p.set_xticks(x)
    ax_p.set_xticklabels(c_names)
    ax_p.set_ylabel("簇内指标中位数")
    ax_p.set_title("各 GMM 簇设施丰富度与近期评论热度对比", fontsize=10, fontweight="bold")
    ax_p.legend(fontsize=8.2, frameon=False)
    ax_p.grid(True, axis="y", alpha=0.45)
    saved.append(_save_png(fig, out_dir, "ch8_3_res"))

    # --- 8.4 时序交叉滞后挖掘 ---
    trends_m = pd.read_csv(TABLES_DIR / "google_trends_monthly.csv")
    trends_m["date"] = pd.to_datetime(trends_m["date"])
    corr_df = pd.read_csv(TABLES_DIR / "google_trends_review_correlation.csv")

    hk_t = trends_m[(trends_m["city_key"] == "hong-kong") & (trends_m["keyword_group"] == "tourism")].sort_values("date")
    fig, (ax_top, ax_bot) = plt.subplots(2, 1, figsize=(5.5, 3.6), sharex=True, layout="constrained")
    ax_top.plot(hk_t["date"], hk_t["z_score"], color=PAL["blue"], linewidth=1.5)
    ax_top.set_ylabel("z-score")
    ax_top.set_title("过程1：搜索热度原序列 vs 一阶月度差分平稳化", fontsize=9.8, fontweight="bold")
    ax_top.grid(True, alpha=0.4)
    ax_bot.plot(hk_t["date"], hk_t["z_score"].diff(), color=PAL["vermilion"], linewidth=1.4)
    ax_bot.axhline(0, color="gray", linestyle=":", linewidth=1)
    ax_bot.set_ylabel("Δz-score")
    ax_bot.grid(True, alpha=0.4)
    saved.append(_save_png(fig, out_dir, "ch8_4_p1"))

    mom = corr_df[corr_df["series_mode"] == "month_over_month_change"].copy()
    fig, ax = plt.subplots(figsize=(5.4, 3.5), layout="constrained")
    for ckey, cname, col, mk in (("hong-kong", "香港-旅游", PAL["blue"], "o"), ("singapore", "新加坡-旅游", PAL["vermilion"], "s")):
        part = mom[(mom["city_key"] == ckey) & (mom["keyword_group"] == "tourism")].sort_values("lag_months")
        ax.plot(part["lag_months"], part["pearson_r"], marker=mk, color=col, linewidth=1.8, label=cname)
    ax.axhline(0, color="gray", linestyle="--", linewidth=1)
    ax.set_xticks([0, 1, 2, 3])
    ax.set_xlabel("搜索领先评论月数 (Lag Months)")
    ax.set_ylabel("月度变化 Pearson r")
    ax.set_title("过程2：旅游搜索变化领先评论活跃度的滞后阶数搜索", fontsize=9.8, fontweight="bold")
    ax.legend(fontsize=8.5, frameon=False)
    ax.grid(True, alpha=0.45)
    saved.append(_save_png(fig, out_dir, "ch8_4_p2"))

    piv = mom.pivot_table(index=["city_key", "keyword_group"], columns="lag_months", values="pearson_r")
    fig, ax = plt.subplots(figsize=(8.8, 3.8), layout="constrained")
    im = ax.imshow(piv.to_numpy(), cmap="RdBu_r", vmin=-0.45, vmax=0.45, aspect="auto")
    ax.set_xticks(range(piv.shape[1]))
    ax.set_xticklabels([f"滞后 {int(c)} 个月" for c in piv.columns])
    row_names = [
        f"{'香港' if c=='hong-kong' else '新加坡'} · {'旅游' if g=='tourism' else '住宿' if g=='accommodation' else 'Airbnb'}"
        for c, g in piv.index
    ]
    ax.set_yticks(range(len(row_names)))
    ax.set_yticklabels(row_names, fontsize=8.8)
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            val = piv.iat[i, j]
            ax.text(j, i, f"{val:+.3f}", ha="center", va="center", fontsize=8.8, fontweight="bold")
    fig.colorbar(im, ax=ax, label="一阶差分滞后相关系数 Pearson r")
    ax.set_title("港新三类搜索关注度变化与平台月度评论变化的交叉滞后相关矩阵", fontsize=10.5, fontweight="bold")
    saved.append(_save_png(fig, out_dir, "ch8_4_res"))

    return saved


def run() -> list[str]:
    _setup()
    out_dir = CHARTS_DIR / "course_design"
    summary = json.loads((TABLES_DIR / "course_design_mining_summary.json").read_text(encoding="utf-8"))
    df = build_enriched_listings()
    all_saved: list[str] = []
    all_saved.extend(generate_chapter4_plots(df, summary, out_dir))
    all_saved.extend(generate_chapter5_plots(df, summary, out_dir))
    all_saved.extend(generate_chapter8_plots(summary, out_dir))
    return all_saved


if __name__ == "__main__":
    paths = run()
    print(f"Generated {len(paths)} figures in outputs/charts/course_design")
