"""按期末《数据挖掘课程设计报告》封面规范生成“短租市场数据”与“算法程序”子目录及说明文件。"""

from __future__ import annotations

import shutil
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_SUBDIR = ROOT / "短租市场数据"
CODE_SUBDIR = ROOT / "算法程序"


def build() -> dict[str, int]:
    DATA_SUBDIR.mkdir(parents=True, exist_ok=True)
    CODE_SUBDIR.mkdir(parents=True, exist_ok=True)

    # 1. 整理核心数据文件到“短租市场数据/”
    dim = pd.read_parquet(ROOT / "data" / "processed" / "dim_listing.parquet")
    fact = pd.read_parquet(ROOT / "data" / "processed" / "fact_listing_snapshot.parquet")
    merged = dim.merge(fact, on=["listing_key", "city_key", "snapshot_date"], how="inner")
    core_cols = [
        "listing_key",
        "city_key",
        "city_name",
        "snapshot_date",
        "neighbourhood",
        "room_type",
        "accommodates",
        "bedrooms",
        "bathrooms_count",
        "minimum_nights",
        "price_local",
        "price_clean",
        "price_outlier",
        "availability_365",
        "number_of_reviews",
        "number_of_reviews_ltm",
        "review_scores_rating",
        "host_listings_count",
        "host_type",
        "host_is_superhost",
    ]
    merged[core_cols].to_csv(
        DATA_SUBDIR / "01_香港与新加坡短租房源核心数据集.csv",
        index=False,
        encoding="utf-8-sig",
    )

    copy_data_pairs = [
        (ROOT / "outputs" / "tables" / "supply_demand_district.csv", "02_社区供需匹配与竞争指标表.csv"),
        (ROOT / "outputs" / "tables" / "google_trends_monthly.csv", "03_Google_Trends月度标准化序列.csv"),
        (ROOT / "outputs" / "tables" / "isolation_forest_anomalies.csv", "04_孤立森林检出异常房源明细表.csv"),
        (ROOT / "outputs" / "weka" / "hk_sg_listings_mining.arff", "05_Weka跨城房源综合挖掘集.arff"),
        (ROOT / "outputs" / "weka" / "hk_sg_amenities_basket.arff", "06_Weka配套设施关联事务表.arff"),
        (ROOT / "outputs" / "orange3" / "community_supply_demand.csv", "07_Orange3社区供需分析表.csv"),
        (ROOT / "outputs" / "orange3" / "host_operation_classification.csv", "08_Orange3房东规模分类表.csv"),
    ]
    for src, dst_name in copy_data_pairs:
        if src.exists():
            shutil.copy2(src, DATA_SUBDIR / dst_name)

    data_readme = """# 短租市场数据说明文件

## 一、数据来源与获取口径

1. **Inside Airbnb 城市公开短租快照（CC BY 4.0）**
   - **中国香港快照**：2026-09-20（原始房源 6,614 套、日历 2,414,110 条、评论 122,715 条、行政分区 18 个）
   - **新加坡快照**：2026-09-23（原始房源 3,208 套、日历 1,170,950 条、评论 46,000 条、规划分区 55 个）
   - 原始压缩包存放于项目 `data/raw/` 目录，完整下载 URL 与 SHA256 校验值记录于 `data_manifest.json`。

2. **Google Trends 月度搜索兴趣数据**
   - 包含香港、新加坡旅游/住宿/Airbnb 关键词及全球基准共 7 条月度序列（2021-11 至 2026-11，共 427 条观测，0 缺失）与 1 份全球相关搜索词表。
   - 因各导出文件由 Google Trends 独立按 0–100 归一化，跨文件比较统一采用序列内部 `z-score` 与一阶月度变化，不直接比较原始数值绝对高低。

## 二、本目录核心数据文件清单

| 文件名 | 记录数 | 适用工具 | 用途说明 |
|---|---:|---|---|
| `01_香港与新加坡短租房源核心数据集.csv` | 9,822 | Python / Excel | 两城房源清洗后核心属性、本币价格、评论活跃度与房东结构总表 |
| `02_社区供需匹配与竞争指标表.csv` | 60 | Python / Power BI | 活跃社区房源密度、房东 HHI、供给指数 S、需求代理指数 D 与匹配指数 M |
| `03_Google_Trends月度标准化序列.csv` | 427 | Python / Excel | 7 条月度搜索热度原始值、z-score 及月度环比变化 |
| `04_孤立森林检出异常房源明细表.csv` | 251 | Python | 第 9 章孤立森林算法检出的两城多维异常挂牌记录、异常得分及风险归因 |
| `05_Weka跨城房源综合挖掘集.arff` | 8,161 | Weka 3.8.6 | 第 6 章 J48 决策树分类、SimpleKMeans 聚类与 M5P 模型树标准 ARFF 文件 |
| `06_Weka配套设施关联事务表.arff` | 8,161 | Weka 3.8.6 | 第 6 章 FPGrowth 关联规则挖掘稀疏二值事务表（`{t}` / `?`） |
| `07_Orange3社区供需分析表.csv` | 60 | Orange 3.41 | 第 7 章社区关联规则、Ward 层次聚类与 PCA 降维输入表 |
| `08_Orange3房东规模分类表.csv` | 2,294 | Orange 3.41 | 第 7 章四分类器（CART/RF/LR/NB）交叉验证识别规模化房东输入表（已剔除房源数列防泄漏） |

## 三、关键研究口径声明

- 香港挂牌价单位为 **HKD**，新加坡为 **SGD**；跨城市建模统一分城训练或采用城市内价格百分位，严禁跨币种混算绝对价格。
- 评论数量仅作为**需求活跃度代理指标**，不等同于真实订单量或入住人次；未来日历 `available` 表示可订状态，不等同于真实入住率。
"""
    (DATA_SUBDIR / "数据说明.md").write_text(data_readme, encoding="utf-8")
    (DATA_SUBDIR / "数据说明.txt").write_text(data_readme, encoding="utf-8")

    # 2. 整理核心算法程序到“算法程序/”
    copy_code_pairs = [
        (ROOT / "src" / "data_cleaner.py", "01_数据清洗与字段转换_data_cleaner.py"),
        (ROOT / "src" / "data_integrator.py", "02_数据仓库构建_data_integrator.py"),
        (ROOT / "src" / "clustering.py", "03_KMeans经营画像聚类_clustering.py"),
        (ROOT / "src" / "price_model.py", "04_对数房价回归预测_price_model.py"),
        (ROOT / "src" / "spatial_analysis.py", "05_球面DBSCAN空间聚类_spatial_analysis.py"),
        (ROOT / "src" / "supply_demand.py", "06_社区供需匹配四象限_supply_demand.py"),
        (ROOT / "src" / "course_design_mining.py", "07_五成员多模型挖掘与大模型实证_course_design_mining.py"),
        (ROOT / "src" / "isolation_forest_mining.py", "08_第9章孤立森林异常检测算法_isolation_forest_mining.py"),
        (ROOT / "src" / "course_design_plots.py", "09_科研图表绘制模块_course_design_plots.py"),
        (ROOT / "outputs" / "orange3" / "community_host_mining.ows", "10_Orange3可视化挖掘工作流_community_host_mining.ows"),
    ]
    for src, dst_name in copy_code_pairs:
        if src.exists():
            shutil.copy2(src, CODE_SUBDIR / dst_name)

    code_readme = """# 算法程序说明文件

## 一、开发环境与工具版本

- **操作系统**：Windows 10 / Windows 11 (64-bit)
- **工具一（核心编程）**：Python 3.11（`scikit-learn`、`pandas`、`numpy`、`scipy`、`geopandas`、`matplotlib`、`streamlit`）
- **工具二（图形化挖掘平台）**：Weka 3.8.6（基于 OpenJDK 17 运行 `FPGrowth`、`J48`、`SimpleKMeans`、`CorrelationAttributeEval`、`M5P`）
- **工具三（可视化工作流平台）**：Orange Data Mining 3.41.0（含 `Orange3-Associate` 关联规则扩展，工作流文件 `.ows`）

## 二、程序文件功能说明

| 程序文件 | 对应报告章节 | 核心算法与功能 |
|---|---|---|
| `01_数据清洗与字段转换_data_cleaner.py` | 第 2.3 节 | 价格清洗、1%–99% 极值标记、卫浴解析、入住晚数校验、评论去重 |
| `02_数据仓库构建_data_integrator.py` | 第 2.3 节 | 星型维度表与 Parquet / SQLite 分析数据仓库构建 |
| `03_KMeans经营画像聚类_clustering.py` | 第 3.6 / 4.3 节 | 9 维特征标准化、Silhouette 轮廓系数选 K 与经营画像映射 |
| `04_对数房价回归预测_price_model.py` | 第 3.6 / 4.4 / 5.4 节 | 分城市线性回归与随机森林回归、留出集评估与特征重要性提取 |
| `05_球面DBSCAN空间聚类_spatial_analysis.py` | 第 3.6 / 5.3 节 | Haversine 球面距离矩阵（eps=0.5km, min_samples=20）空间热点聚类 |
| `06_社区供需匹配四象限_supply_demand.py` | 第 3.6 节 | 城市内百分位供给指数 S、需求代理指数 D、匹配指数 M 与四象限划分 |
| `07_五成员多模型挖掘与大模型实证_course_design_mining.py` | 第 4、5、6、7、8 章 | 配套设施 JSON 解析、FP-Growth/Apriori 关联规则、RF/GBDT/SVM/MLP 分类、GMM 软聚类、大模型零代码关联挖掘定量核验，以及 Weka/Orange3 数据集导出 |
| `08_第9章孤立森林异常检测算法_isolation_forest_mining.py` | **第 9 章（独立新算法）** | **全注释五模块孤立森林异常房源检测实现**：多维特征稳健缩放、300 棵 iTree 训练与论文标准异常得分还原、超参数敏感性实验、单变量分位数交叉对比与四类异常风险归因 |
| `09_科研图表绘制模块_course_design_plots.py` | 第 4、5、8 章 | Okabe-Ito 色盲安全科研图表（300 DPI 无透明通道 PNG）批量绘制 |
| `10_Orange3可视化挖掘工作流_community_host_mining.ows` | 第 7 章 | Orange 3.41 可直接双击打开的社区供需与房东分类可视化工作流工程 |

## 三、运行与复现步骤

在项目根目录下打开 PowerShell（已通过 `安装环境.bat` 建立 `.venv`）：

```powershell
# 1. 运行第 4、5、8 章多成员挖掘实验与跨工具数据导出
.\\.venv\\Scripts\\python.exe -m src.course_design_mining
.\\.venv\\Scripts\\python.exe -m src.course_design_plots

# 2. 运行第 9 章孤立森林异常检测算法与流程图/结果图导出
.\\.venv\\Scripts\\python.exe -m src.isolation_forest_mining

# 3. 运行全量自动化单元测试验证数据与结果自洽性
.\\.venv\\Scripts\\python.exe -m pytest -q

# 4. 启动 Streamlit 交互式经营决策支持系统
.\\.venv\\Scripts\\streamlit.exe run app.py
```
"""
    (CODE_SUBDIR / "程序说明.md").write_text(code_readme, encoding="utf-8")
    (CODE_SUBDIR / "程序说明.txt").write_text(code_readme, encoding="utf-8")

    return {
        "data_files": len(list(DATA_SUBDIR.glob("*"))),
        "code_files": len(list(CODE_SUBDIR.glob("*"))),
    }


if __name__ == "__main__":
    print(build())
