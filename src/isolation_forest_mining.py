"""第9章专项：基于孤立森林（Isolation Forest）的城市短租异常房源检测算法实现。

本模块面向《数据挖掘课程设计报告》新增算法应用章节，完整包含五个带详细注释的程序块：
1. 程序块一：多维短租经营特征构建与稳健预处理（build_anomaly_features）
2. 程序块二：分城市孤立森林训练与论文标准异常得分计算（fit_city_isolation_forest）
3. 程序块三：子采样规模与污染率超参数敏感性检验（evaluate_parameter_sensitivity）
4. 程序块四：单变量分位数对比与多维异常类型归因（attribute_anomaly_types）
5. 程序块五：规范算法流程图与科研级结果图表导出（export_iforest_figures）
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from PIL import Image
from scipy.stats import spearmanr
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import RobustScaler

from src.config import CHARTS_DIR, PROCESSED_DIR, TABLES_DIR

# Okabe-Ito 色盲安全调色板（白底高对比度子集）
OKABE_ITO = {
    "blue": "#0072B2",
    "vermilion": "#D55E00",
    "bluish_green": "#009E73",
    "reddish_purple": "#CC79A7",
    "orange": "#E69F00",
    "sky_blue": "#56B4E9",
    "black": "#1F2933",
    "gray": "#6B7280",
}

CITY_NAMES = {"hong-kong": "中国香港", "singapore": "新加坡"}
CURRENCY_CODES = {"hong-kong": "HKD", "singapore": "SGD"}

# 用于多维异常检测的8个核心经营特征及其业务中文名称
FEATURE_LABELS = {
    "log_price_local": "对数挂牌价",
    "log_price_per_guest": "对数人均单价",
    "log_min_nights": "对数最低入住晚数",
    "avail_rate_365": "年可订天数占比",
    "log_reviews_ltm": "对数近12月评论数",
    "log_reviews_total": "对数累计评论数",
    "log_host_listings": "对数房东房源数",
    "accommodates": "可容纳人数",
}


def _configure_matplotlib() -> None:
    """统一配置科研绘图字体、PDF TrueType 嵌入（Type 42）与坐标轴样式。"""
    plt.rcParams.update(
        {
            "font.sans-serif": ["Microsoft YaHei", "SimHei", "Arial Unicode MS", "DejaVu Sans"],
            "axes.unicode_minus": False,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "axes.edgecolor": "#334155",
            "axes.linewidth": 0.8,
            "grid.color": "#E2E8F0",
            "grid.linewidth": 0.6,
        }
    )


def _save_opaque_figure(fig: plt.Figure, out_dir: Path, stem: str) -> tuple[Path, Path]:
    """将图像保存为 300 DPI 无透明通道白底 PNG 与矢量 PDF，符合科研制图规范。"""
    out_dir.mkdir(parents=True, exist_ok=True)
    png_path = out_dir / f"{stem}.png"
    pdf_path = out_dir / f"{stem}.pdf"
    fig.savefig(png_path, dpi=300, facecolor="white")
    fig.savefig(pdf_path, facecolor="white")
    plt.close(fig)
    with Image.open(png_path) as img:
        rgba = img.convert("RGBA")
        rgb = Image.new("RGB", rgba.size, "white")
        rgb.paste(rgba, mask=rgba.getchannel("A"))
        rgb.save(png_path, format="PNG", dpi=(300.1, 300.1), optimize=True)
    return png_path, pdf_path


# ==============================================================================
# 程序块一：多维短租经营特征构建与稳健预处理
# ==============================================================================
def build_anomaly_features() -> pd.DataFrame:
    """读取数据仓库维度表与快照事实表，构建用于孤立森林的8维特征表。

    注意：此处选取原始本币报价 price_local > 0 的全部有效报价房源，而非已剔除
    1%–99% 极值的 price_clean 子集，以便将多维孤立森林结果与传统单变量分位数规则
    （price_outlier）进行客观交叉比对。
    """
    dim = pd.read_parquet(PROCESSED_DIR / "dim_listing.parquet")
    fact = pd.read_parquet(PROCESSED_DIR / "fact_listing_snapshot.parquet")
    df = dim.merge(fact, on=["listing_key", "city_key", "snapshot_date"], how="inner")
    df = df[df["price_local"].notna() & (df["price_local"] > 0)].copy()

    # 对高度右偏的金额、频次、晚数变量做 log1p 压缩，保留量纲单调性与极值相对距离
    safe_guests = df["accommodates"].fillna(1).clip(lower=1)
    df["price_per_guest_raw"] = df["price_local"] / safe_guests
    df["log_price_local"] = np.log1p(df["price_local"])
    df["log_price_per_guest"] = np.log1p(df["price_per_guest_raw"])
    df["log_min_nights"] = np.log1p(df["minimum_nights"].clip(lower=0))
    df["avail_rate_365"] = (df["availability_365"].clip(0, 365) / 365.0)
    df["log_reviews_ltm"] = np.log1p(df["number_of_reviews_ltm"].clip(lower=0))
    df["log_reviews_total"] = np.log1p(df["number_of_reviews"].clip(lower=0))
    df["log_host_listings"] = np.log1p(df["host_listings_count"].clip(lower=1))
    return df


# ==============================================================================
# 程序块二：分城市孤立森林模型训练与标准异常分数计算
# ==============================================================================
def fit_city_isolation_forest(
    city_df: pd.DataFrame,
    *,
    contamination: float = 0.03,
    n_estimators: int = 300,
    max_samples: int = 256,
    random_state: int = 42,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """在单一城市内部独立训练孤立森林，避免 HKD 与 SGD 跨币种混杂。

    scikit-learn 中 score_samples(X) 返回 -s(x, psi)，其中 s(x, psi) = 2^(-E(h(x))/c(psi))
    即为 Liu et al. (2008) 原论文定义的异常得分（越接近 1 越异常，约 0.5 为正常簇内部样本）。
    """
    feature_cols = list(FEATURE_LABELS.keys())
    raw_matrix = city_df[feature_cols].to_numpy(dtype=float)

    # 第一步：中位数填补少量缺失值；第二步：用 RobustScaler 按中位数与四分位距缩放
    imputer = SimpleImputer(strategy="median")
    imputed = imputer.fit_transform(raw_matrix)
    scaler = RobustScaler(quantile_range=(25.0, 75.0))
    scaled = scaler.fit_transform(imputed)

    # 第三步：构建包含 300 棵孤立树（iTree）的孤立森林，子采样上限 psi = 256
    effective_samples = min(max_samples, len(city_df))
    model = IsolationForest(
        n_estimators=n_estimators,
        max_samples=effective_samples,
        contamination=contamination,
        random_state=random_state,
        n_jobs=1,
    )
    pred = model.fit_predict(scaled)  # -1 表示异常点，1 表示正常点
    paper_anomaly_score = -model.score_samples(scaled)  # 还原为 (0, 1) 论文标准异常得分
    decision_val = model.decision_function(scaled)  # < 0 判定为异常
    threshold_score = float(paper_anomaly_score[pred == -1].min())

    out = city_df.copy()
    out["iforest_label"] = pred
    out["is_iforest_anomaly"] = pred == -1
    out["anomaly_score"] = paper_anomaly_score
    out["decision_margin"] = decision_val

    # 记录每个特征的稳健 Z 偏离值，用于后续对异常个体做可解释归因
    for idx, col in enumerate(feature_cols):
        out[f"z_{col}"] = scaled[:, idx]

    metrics = {
        "sample_count": len(out),
        "n_estimators": n_estimators,
        "max_samples": int(effective_samples),
        "contamination": contamination,
        "anomaly_count": int((pred == -1).sum()),
        "anomaly_rate": float((pred == -1).mean()),
        "threshold_score": round(threshold_score, 4),
        "normal_score_median": round(float(np.median(paper_anomaly_score[pred == 1])), 4),
        "anomaly_score_median": round(float(np.median(paper_anomaly_score[pred == -1])), 4),
        "anomaly_score_max": round(float(paper_anomaly_score.max()), 4),
    }
    return out, metrics


# ==============================================================================
# 程序块三：子采样规模与污染率超参数敏感性检验
# ==============================================================================
def evaluate_parameter_sensitivity(city_df: pd.DataFrame) -> list[dict[str, Any]]:
    """测试不同 max_samples 与 contamination 对异常得分排序一致性的影响。"""
    feature_cols = list(FEATURE_LABELS.keys())
    imputed = SimpleImputer(strategy="median").fit_transform(city_df[feature_cols])
    scaled = RobustScaler().fit_transform(imputed)

    base_model = IsolationForest(
        n_estimators=300,
        max_samples=min(256, len(city_df)),
        contamination=0.03,
        random_state=42,
        n_jobs=1,
    )
    base_pred = base_model.fit_predict(scaled) == -1
    base_score = -base_model.score_samples(scaled)

    records: list[dict[str, Any]] = []
    for psi in (64, 128, 256, 512):
        for cont in (0.01, 0.02, 0.03, 0.05):
            mdl = IsolationForest(
                n_estimators=300,
                max_samples=min(psi, len(city_df)),
                contamination=cont,
                random_state=42,
                n_jobs=1,
            )
            cur_pred = mdl.fit_predict(scaled) == -1
            cur_score = -mdl.score_samples(scaled)
            rho, _ = spearmanr(base_score, cur_score)
            union_cnt = int(np.logical_or(base_pred, cur_pred).sum())
            inter_cnt = int(np.logical_and(base_pred, cur_pred).sum())
            jaccard = inter_cnt / union_cnt if union_cnt > 0 else 1.0
            records.append(
                {
                    "max_samples": psi,
                    "contamination": cont,
                    "detected_count": int(cur_pred.sum()),
                    "spearman_rho_vs_baseline": round(float(rho), 4),
                    "jaccard_vs_baseline": round(float(jaccard), 4),
                }
            )
    return records


# ==============================================================================
# 程序块四：单变量分位数对比与多维异常类型可解释归因
# ==============================================================================
def attribute_anomaly_types(scored_df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """对比孤立森林与单变量 1%–99% 价格分位数规则，并对检出异常做业务归因分类。"""
    df = scored_df.copy()
    univariate_flag = df["price_outlier"].fillna(False).astype(bool)
    iforest_flag = df["is_iforest_anomaly"].astype(bool)

    both = int((univariate_flag & iforest_flag).sum())
    only_iforest = int((~univariate_flag & iforest_flag).sum())
    only_univariate = int((univariate_flag & ~iforest_flag).sum())

    def _classify_row(row: pd.Series) -> str:
        if not row["is_iforest_anomaly"]:
            return "正常经营房源"
        # 根据稳健 Z 分数识别主导偏离模式
        if row["z_log_price_local"] >= 2.2 or row["z_log_price_per_guest"] >= 2.2:
            if row["number_of_reviews_ltm"] == 0 and row["avail_rate_365"] >= 0.7:
                return "高价零评常年空置型"
            return "极端高价溢价偏离型"
        if row["z_log_min_nights"] >= 2.5 or row["minimum_nights"] >= 60:
            return "超长最低租期限制型"
        if row["z_log_host_listings"] >= 2.5 and row["z_log_reviews_total"] >= 1.5:
            return "超大规模高频商业运营型"
        return "多维供需指标组合偏离型"

    df["anomaly_category"] = df.apply(_classify_row, axis=1)
    z_cols = [f"z_{c}" for c in FEATURE_LABELS]
    abs_z = df[z_cols].abs()
    top_col_idx = np.argmax(abs_z.to_numpy(), axis=1)
    ordered_features = list(FEATURE_LABELS.keys())
    df["primary_driver"] = [FEATURE_LABELS[ordered_features[i]] for i in top_col_idx]

    cat_counts = (
        df[df["is_iforest_anomaly"]]["anomaly_category"]
        .value_counts()
        .to_dict()
    )
    comparison = {
        "both_detected": both,
        "only_iforest_multivariate": only_iforest,
        "only_univariate_price": only_univariate,
        "category_breakdown": {k: int(v) for k, v in cat_counts.items()},
    }
    return df, comparison


# ==============================================================================
# 程序块五：算法流程图与科研级结果图表生成
# ==============================================================================
def _draw_flowchart(out_dir: Path) -> Path:
    """绘制 Visio 风格的孤立森林异常检测算法双阶段流程图。"""
    fig, ax = plt.subplots(figsize=(10.5, 5.6), layout="constrained")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 56)
    ax.axis("off")

    # 阶段背景框
    bg1 = FancyBboxPatch(
        (2, 6), 45, 43, boxstyle="round,pad=0.6,rounding_size=1.5",
        facecolor="#F8FAFC", edgecolor="#94A3B8", linewidth=1.1, linestyle="--"
    )
    bg2 = FancyBboxPatch(
        (53, 6), 45, 43, boxstyle="round,pad=0.6,rounding_size=1.5",
        facecolor="#F8FAFC", edgecolor="#94A3B8", linewidth=1.1, linestyle="--"
    )
    ax.add_patch(bg1)
    ax.add_patch(bg2)
    ax.text(24.5, 51.5, "阶段一：孤立森林训练（构建 T=300 棵 iTree）", ha="center", va="center", fontsize=11, fontweight="bold", color="#0F172A")
    ax.text(75.5, 51.5, "阶段二：路径长度评估与多维异常归因", ha="center", va="center", fontsize=11, fontweight="bold", color="#0F172A")

    def box(cx: float, cy: float, w: float, h: float, title: str, sub: str, fill: str, edge: str) -> None:
        patch = FancyBboxPatch(
            (cx - w / 2, cy - h / 2), w, h,
            boxstyle="round,pad=0.35,rounding_size=1.0",
            facecolor=fill, edgecolor=edge, linewidth=1.4
        )
        ax.add_patch(patch)
        ax.text(cx, cy + 1.05, title, ha="center", va="center", fontsize=9.5, fontweight="bold", color="#0F172A")
        ax.text(cx, cy - 1.35, sub, ha="center", va="center", fontsize=8.0, color="#334155")

    def arrow(x1: float, y1: float, x2: float, y2: float) -> None:
        arr = FancyArrowPatch(
            (x1, y1), (x2, y2),
            arrowstyle="-|>,head_length=5,head_width=3",
            mutation_scale=1.2, linewidth=1.3, color="#334155"
        )
        ax.add_patch(arr)

    # 左半部分节点
    box(24.5, 42.5, 38, 6.8, "1. 短租多维特征输入与分城隔离", "香港 (n=5,603) / 新加坡 (n=2,728) · 8维经营特征", "#E0F2FE", OKABE_ITO["blue"])
    box(24.5, 32.5, 38, 6.8, "2. 缺失填补与稳健缩放预处理", "中位数填补 + RobustScaler (IQR 四分位距缩放)", "#E0F2FE", OKABE_ITO["blue"])
    box(24.5, 22.5, 38, 6.8, "3. 无放回随机子采样", "每棵树独立抽取 ψ=256 个房源子样本 X'", "#FEF3C7", OKABE_ITO["orange"])
    box(24.5, 12.0, 38, 7.2, "4. 随机特征 q 与切分点 p 递归分割", "直至叶节点样本数=1 或达高度上限 l=ceil(log2(ψ))", "#FEF3C7", OKABE_ITO["orange"])

    arrow(24.5, 39.1, 24.5, 35.9)
    arrow(24.5, 29.1, 24.5, 25.9)
    arrow(24.5, 19.1, 24.5, 15.6)

    # 跨阶段连接箭头
    arrow(43.5, 12.0, 56.5, 42.5)

    # 右半部分节点
    box(75.5, 42.5, 38, 6.8, "5. 遍历森林计算样本路径长度 h(x)", "统计样本在 300 棵 iTree 中的叶节点深度均值 E(h(x))", "#DCFCE7", OKABE_ITO["bluish_green"])
    box(75.5, 32.5, 38, 6.8, "6. 计算 BST 归一化异常得分 s(x, ψ)", "s(x, ψ) = 2^( -E(h(x)) / c(ψ) ) ∈ (0, 1)", "#DCFCE7", OKABE_ITO["bluish_green"])
    box(75.5, 22.5, 38, 6.8, "7. 阈值判定与单变量分位数交叉核验", "按污染率 α=3% 截断，对比 price_outlier 单变量规则", "#FCE7F3", OKABE_ITO["reddish_purple"])
    box(75.5, 12.0, 38, 7.2, "8. 稳健 Z 偏离度归因与风控输出", "划分为高价空置、超长租期、大规模商业等四类异常", "#FFEDD5", OKABE_ITO["vermilion"])

    arrow(75.5, 39.1, 75.5, 35.9)
    arrow(75.5, 29.1, 75.5, 25.9)
    arrow(75.5, 19.1, 75.5, 15.6)

    fig.suptitle("孤立森林（Isolation Forest）短租异常房源检测算法流程", fontsize=13, fontweight="bold", y=0.98)
    png_path, _ = _save_opaque_figure(fig, out_dir, "iforest_01_flowchart")
    return png_path


def export_iforest_figures(
    results_by_city: dict[str, pd.DataFrame],
    metrics_by_city: dict[str, dict[str, Any]],
    sensitivity_by_city: dict[str, list[dict[str, Any]]],
    out_dir: Path,
) -> list[str]:
    """导出第9章全套4张科研级图表（300 DPI 不透明 PNG + 矢量 PDF）。"""
    _configure_matplotlib()
    saved_paths: list[str] = []
    saved_paths.append(str(_draw_flowchart(out_dir)))

    # 图2：两城异常得分分布直方图 + 子采样超参数敏感性曲线
    fig, axes = plt.subplots(1, 3, figsize=(11.4, 3.8), layout="constrained")
    for idx, city_key in enumerate(("hong-kong", "singapore")):
        ax = axes[idx]
        cdf = results_by_city[city_key]
        thr = metrics_by_city[city_key]["threshold_score"]
        normal_scores = cdf.loc[~cdf["is_iforest_anomaly"], "anomaly_score"]
        anom_scores = cdf.loc[cdf["is_iforest_anomaly"], "anomaly_score"]
        bins = np.linspace(float(cdf["anomaly_score"].min()), float(cdf["anomaly_score"].max()), 34)
        ax.hist(normal_scores, bins=bins, color=OKABE_ITO["blue"], alpha=0.78, label=f"正常房源 (n={len(normal_scores):,})")
        ax.hist(anom_scores, bins=bins, color=OKABE_ITO["vermilion"], alpha=0.90, hatch="//", edgecolor="white", linewidth=0.4, label=f"检出异常 (n={len(anom_scores):,})")
        ax.axvline(thr, color=OKABE_ITO["black"], linestyle="--", linewidth=1.3, label=f"阈值 s={thr:.3f}")
        ax.set_title(f"{CITY_NAMES[city_key]}异常得分分布", fontsize=10.5, fontweight="bold")
        ax.set_xlabel("孤立森林异常得分 s(x, ψ)")
        ax.set_ylabel("房源数量（套）")
        ax.grid(True, axis="y", alpha=0.5)
        ax.legend(fontsize=8, frameon=False, loc="upper right")

    ax3 = axes[2]
    for city_key, color, marker, ls in (
        ("hong-kong", OKABE_ITO["blue"], "o", "-"),
        ("singapore", OKABE_ITO["vermilion"], "s", "--"),
    ):
        sens_df = pd.DataFrame(sensitivity_by_city[city_key])
        sub = sens_df[sens_df["contamination"] == 0.03].sort_values("max_samples")
        ax3.plot(
            sub["max_samples"],
            sub["spearman_rho_vs_baseline"],
            color=color,
            marker=marker,
            linestyle=ls,
            linewidth=1.8,
            markersize=5.5,
            label=CITY_NAMES[city_key],
        )
    ax3.set_title("子采样规模 ψ 对得分秩相关的影响", fontsize=10.5, fontweight="bold")
    ax3.set_xlabel("每棵孤立树子采样规模 ψ (α=3%)")
    ax3.set_ylabel("与基准 (ψ=256) 的 Spearman ρ")
    ax3.set_ylim(0.92, 1.005)
    ax3.set_xticks([64, 128, 256, 512])
    ax3.grid(True, alpha=0.5)
    ax3.legend(fontsize=8.5, frameon=False, loc="lower right")
    fig.suptitle("香港与新加坡孤立森林异常得分分布及超参数稳健性检验", fontsize=12.5, fontweight="bold")
    p2, _ = _save_opaque_figure(fig, out_dir, "iforest_02_score_distribution")
    saved_paths.append(str(p2))

    # 图3：正常房源 vs 单变量价格异常 vs 多维孤立森林新检出异常 二维投影对比
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.4), layout="constrained")
    for idx, city_key in enumerate(("hong-kong", "singapore")):
        ax = axes[idx]
        cdf = results_by_city[city_key].copy()
        uni = cdf["price_outlier"].fillna(False).astype(bool)
        ifo = cdf["is_iforest_anomaly"].astype(bool)

        normal = cdf[~uni & ~ifo]
        both = cdf[uni & ifo]
        multi_only = cdf[~uni & ifo]
        uni_only = cdf[uni & ~ifo]

        ax.scatter(
            normal["price_local"], normal["number_of_reviews_ltm"] + 0.5,
            s=11, alpha=0.28, color="#94A3B8", marker="o", label=f"正常样本 ({len(normal):,})", rasterized=True
        )
        if not uni_only.empty:
            ax.scatter(
                uni_only["price_local"], uni_only["number_of_reviews_ltm"] + 0.5,
                s=34, alpha=0.85, color=OKABE_ITO["orange"], marker="^", label=f"仅单变量价格极值 ({len(uni_only)})"
            )
        ax.scatter(
            multi_only["price_local"], multi_only["number_of_reviews_ltm"] + 0.5,
            s=40, alpha=0.90, color=OKABE_ITO["blue"], marker="s", edgecolor="white", linewidth=0.4,
            label=f"多维组合新检出异常 ({len(multi_only)})"
        )
        ax.scatter(
            both["price_local"], both["number_of_reviews_ltm"] + 0.5,
            s=52, alpha=0.95, color=OKABE_ITO["vermilion"], marker="D", edgecolor="black", linewidth=0.5,
            label=f"双重共同检出异常 ({len(both)})"
        )
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_title(f"{CITY_NAMES[city_key]}（本币：{CURRENCY_CODES[city_key]}）", fontsize=11, fontweight="bold")
        ax.set_xlabel(f"挂牌价格（{CURRENCY_CODES[city_key]}/晚，对数轴）")
        ax.set_ylabel("近 12 个月评论数 + 0.5（对数轴）")
        ax.grid(True, which="both", alpha=0.35)
        ax.legend(fontsize=8, frameon=True, facecolor="white", framealpha=0.9, loc="upper right")
    fig.suptitle("孤立森林多维异常检测与传统单变量价格分位数（1%–99%）交叉对比", fontsize=12.5, fontweight="bold")
    p3, _ = _save_opaque_figure(fig, out_dir, "iforest_03_multivariate_scatter")
    saved_paths.append(str(p3))

    # 图4：各类异常房源在8个经营维度上的中位稳健偏离画像（热力矩阵 + 类型占比）
    all_anom = pd.concat(
        [df[df["is_iforest_anomaly"]] for df in results_by_city.values()],
        ignore_index=True,
    )
    z_cols = [f"z_{k}" for k in FEATURE_LABELS]
    profile = all_anom.groupby("anomaly_category")[z_cols].median()
    profile.columns = [FEATURE_LABELS[k] for k in FEATURE_LABELS]
    counts = all_anom["anomaly_category"].value_counts()
    profile = profile.loc[counts.index]

    fig, (ax_heat, ax_bar) = plt.subplots(
        1, 2, figsize=(11.2, 4.1), gridspec_kw={"width_ratios": [2.4, 1.0]}, layout="constrained"
    )
    vmax = float(np.nanmax(np.abs(profile.to_numpy())))
    vmax = max(2.5, min(vmax, 6.0))
    im = ax_heat.imshow(profile.to_numpy(), cmap="RdBu_r", vmin=-vmax, vmax=vmax, aspect="auto")
    ax_heat.set_xticks(range(len(profile.columns)))
    ax_heat.set_xticklabels(profile.columns, rotation=28, ha="right", fontsize=8.8)
    ax_heat.set_yticks(range(len(profile.index)))
    ax_heat.set_yticklabels(profile.index, fontsize=9.2)
    for r in range(profile.shape[0]):
        for c in range(profile.shape[1]):
            val = profile.iat[r, c]
            txt_color = "white" if abs(val) > vmax * 0.58 else "#0F172A"
            ax_heat.text(c, r, f"{val:+.2f}", ha="center", va="center", fontsize=8.2, color=txt_color, fontweight="bold")
    cbar = fig.colorbar(im, ax=ax_heat, shrink=0.88, pad=0.02)
    cbar.set_label("中位稳健偏离度（Robust Z-score）", fontsize=8.5)
    ax_heat.set_title("各类型异常房源的多维特征偏离画像", fontsize=10.8, fontweight="bold")

    y_pos = np.arange(len(counts))
    bars = ax_bar.barh(y_pos, counts.to_numpy(), color=OKABE_ITO["blue"], edgecolor="#1E3A8A", height=0.58)
    ax_bar.set_yticks(y_pos)
    ax_bar.set_yticklabels([""] * len(counts))
    ax_bar.invert_yaxis()
    ax_bar.set_xlabel("检出异常房源数（套）")
    ax_bar.set_title("两城异常类型样本量", fontsize=10.8, fontweight="bold")
    ax_bar.grid(True, axis="x", alpha=0.45)
    for bar, val in zip(bars, counts.to_numpy()):
        ax_bar.text(val + 1.5, bar.get_y() + bar.get_height() / 2, f"{int(val)}", va="center", fontsize=8.8, fontweight="bold")
    ax_bar.set_xlim(0, float(counts.max()) * 1.22)
    fig.suptitle("检出异常房源的四类经营风险归因与特征偏离矩阵", fontsize=12.5, fontweight="bold")
    p4, _ = _save_opaque_figure(fig, out_dir, "iforest_04_anomaly_profiles")
    saved_paths.append(str(p4))

    return saved_paths


def run() -> dict[str, Any]:
    """执行第9章孤立森林全流程，保存汇总指标、异常房源明细表与4张科研图表。"""
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    chart_dir = CHARTS_DIR / "course_design"
    df = build_anomaly_features()

    results_by_city: dict[str, pd.DataFrame] = {}
    metrics_by_city: dict[str, dict[str, Any]] = {}
    sensitivity_by_city: dict[str, list[dict[str, Any]]] = {}
    comparison_by_city: dict[str, dict[str, Any]] = {}
    top_cases: list[dict[str, Any]] = []

    for city_key in ("hong-kong", "singapore"):
        part = df[df["city_key"] == city_key].copy()
        scored, metrics = fit_city_isolation_forest(part)
        attributed, comp = attribute_anomaly_types(scored)
        sens = evaluate_parameter_sensitivity(part)

        results_by_city[city_key] = attributed
        metrics_by_city[city_key] = metrics
        comparison_by_city[city_key] = comp
        sensitivity_by_city[city_key] = sens

        top5 = attributed[attributed["is_iforest_anomaly"]].nlargest(5, "anomaly_score")
        for row in top5.itertuples():
            top_cases.append(
                {
                    "city_name": CITY_NAMES[city_key],
                    "currency": CURRENCY_CODES[city_key],
                    "listing_id": str(row.listing_id),
                    "neighbourhood": str(row.neighbourhood),
                    "room_type": str(row.room_type),
                    "price_local": round(float(row.price_local), 2),
                    "accommodates": int(row.accommodates) if pd.notna(row.accommodates) else 1,
                    "minimum_nights": int(row.minimum_nights) if pd.notna(row.minimum_nights) else 1,
                    "availability_365": int(row.availability_365) if pd.notna(row.availability_365) else 0,
                    "number_of_reviews_ltm": int(row.number_of_reviews_ltm) if pd.notna(row.number_of_reviews_ltm) else 0,
                    "host_listings_count": int(row.host_listings_count) if pd.notna(row.host_listings_count) else 1,
                    "anomaly_score": round(float(row.anomaly_score), 4),
                    "univariate_price_outlier": bool(row.price_outlier) if pd.notna(row.price_outlier) else False,
                    "anomaly_category": str(row.anomaly_category),
                    "primary_driver": str(row.primary_driver),
                }
            )

    all_scored = pd.concat(list(results_by_city.values()), ignore_index=True)
    anomalies_export = all_scored[all_scored["is_iforest_anomaly"]][
        [
            "city_key",
            "city_name",
            "listing_id",
            "neighbourhood",
            "room_type",
            "price_local",
            "accommodates",
            "minimum_nights",
            "availability_365",
            "number_of_reviews_ltm",
            "number_of_reviews",
            "host_listings_count",
            "price_outlier",
            "anomaly_score",
            "anomaly_category",
            "primary_driver",
        ]
    ].sort_values(["city_key", "anomaly_score"], ascending=[True, False])
    anomalies_export.to_csv(
        TABLES_DIR / "isolation_forest_anomalies.csv",
        index=False,
        encoding="utf-8-sig",
    )

    figures = export_iforest_figures(results_by_city, metrics_by_city, sensitivity_by_city, chart_dir)
    summary = {
        "algorithm": "Isolation Forest (Liu, Ting & Zhou, ICDM 2008)",
        "features": FEATURE_LABELS,
        "metrics": metrics_by_city,
        "univariate_comparison": comparison_by_city,
        "sensitivity": sensitivity_by_city,
        "top_cases": top_cases,
        "figures": figures,
        "caveat": "孤立森林识别的是多维统计分布上的离群挂牌记录，代表潜在异常定价、特殊租期约束或极端规模化运营，不等同于违规欺诈定性结论。",
    }
    (TABLES_DIR / "isolation_forest_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return summary


if __name__ == "__main__":
    res = run()
    print(json.dumps(res["metrics"], ensure_ascii=False, indent=2))
