# 城市短租平台供需匹配与经营决策支持系统

研究对象：**中国香港**、**新加坡**（Inside Airbnb 2026-09 快照 + Google Trends 2021-11 至 2026-11 五年真实数据）。

> **在线体验地址（公网直达，无需安装）**：[https://hk-sg-short-rental.streamlit.app/](https://hk-sg-short-rental.streamlit.app/)

---

## 项目亮点与最新状态

- **真实数据与完整数仓**：Inside Airbnb 10 个原始快照文件 + Google Trends 8 个真实导出文件已随仓库校验；Parquet/SQLite 数仓、描述统计、空间分析、K-Means、随机森林、DBSCAN、房东集中度、评论词云、Gephi 网络、Excel、Power BI 数据源与 ECharts 看板全链路跑通。
- **期末课程设计多工具实证**：完整覆盖五人多工具挖掘（Python + Weka 3.8.6 + Orange 3.41.0）、大模型零代码关联挖掘定量核验、第 9 章**孤立森林（Isolation Forest）多维异常检测算法**，以及规范交付目录 `短租市场数据/` 与 `算法程序/`。
- **现代浅色商业 UI 与角色分层导航**：Streamlit 网页系统与离线 ECharts 看板已统一升级为清爽浅色商业风格，按**三类使用角色**组织 8 个页面，并全面补齐**香港 18 区 + 新加坡 42 个规划区的中英对照括号译名**：
  - **核心总览与决策**（房东 / 投资者）：`项目总览`、`经营决策中心`（可解释定价区间 + 孤立森林社区异常定价预警）
  - **市场供需洞察**（平台区域运营）：`市场供给分析`、`需求关注分析`、`供需匹配分析`（四象限注记 + CSV 导出）
  - **模型与后台管理**（数据分析师 / 答辩验收）：`数据挖掘实验室`（含聚类、中文化随机森林特征重要性、孤立森林异常检测、FP-Growth 与大模型实证、DBSCAN 空间聚类、HHI 集中度）、`研究报告中心`、`数据管理中心`
- **最终版报告同步**：`report/` 目录仅保留最新期末《数据挖掘课程设计报告》最终版 DOCX/PDF（已内置新版浅色 Streamlit 与 ECharts 高清截图、五名成员真实信息与更新目录）。
- **自动化验证**：`pytest` 共 **37 项**全部通过，`ruff check` 零告警。

---

## 小组成员使用与复现指南

### 方式一：直接在线访问（最快，免安装）
直接在浏览器打开 [https://hk-sg-short-rental.streamlit.app/](https://hk-sg-short-rental.streamlit.app/) 即可体验全部 8 个交互页面（如遇云端休眠，点击唤醒等待约 15 秒即可恢复）。

### 方式二：本地拉取快速启动网页（仓库已内置 4.56 MB 轻量分析表）
```powershell
# 1. 克隆仓库
git clone https://github.com/wangdefa-cyber/hk-sg-short-rental-decision-support.git
cd hk-sg-short-rental-decision-support

# 2. 双击 安装环境.bat（自动创建 .venv 并安装全部依赖）

# 3. 双击 启动系统.bat（或执行下方命令）打开 http://localhost:8501
.\.venv\Scripts\streamlit.exe run app.py
```

### 方式三：从原始数据一键全量复现（重跑清洗、全部模型、导出物与测试）
```powershell
# 重新清洗 358 万条日历 / 16 万条评论、训练全部模型、生成 Excel/ECharts/Gephi/图表并跑通 37 项测试
powershell -ExecutionPolicy Bypass -File .\run_pipeline.ps1
```

如需单独验证测试，直接双击 `运行测试.bat`（预期输出 `37 passed`）。

---

## 数据范围

| 城市 | 快照 | 房源 | 日历记录 | 原始评论 | 社区 |
|---|---:|---:|---:|---:|---:|
| 香港 | 2026-09-20 | 6,614 | 2,414,110 | 122,715 | 18 |
| 新加坡 | 2026-09-23 | 3,208 | 1,170,950 | 46,000 | 42（有效规划区） |

原始文件、来源、下载日期、大小和 SHA256 见 `data_manifest.json`。

## 项目目录

- `app.py` & `pages/`：Streamlit 八页面决策支持系统（按 3 类角色分组）
- `src/`：数据工程、统计、模型、孤立森林、供需匹配、决策引擎、ECharts/Excel/Power BI 导出脚本
- `scripts/`：期末报告生成（`generate_course_design_report.js`）、网页与 ECharts 自动高清截图（`capture_streamlit_screenshots.py`）等辅助脚本
- `data/raw/`：Inside Airbnb 原始数据（只读）
- `data/processed/`：网页运行所需的 7 个轻量 Parquet/GeoJSON 文件（完整 60 MB 事实表与 SQLite 由 `run_pipeline.ps1` 本地生成）
- `data/external/google_trends/`：Google Trends 8 个真实导出 CSV
- `outputs/tables/`：全部分析与模型汇总结果表（含 Weka/Orange3/孤立森林/大模型实证 JSON）
- `outputs/weka/` & `outputs/orange3/`：Weka 3.8.6 与 Orange 3.41.0 多工具静态实验产物
- `report/`：期末课程设计报告最终版 DOCX/PDF
- `短租市场数据/` & `算法程序/`：按课程提交规范整理的数据与算法程序目录
- `docs/`：数据字典、清洗说明、算法说明、实验说明和报告素材
- `tests/`：数据、模型、供需匹配、课程设计与系统页面自动化测试（37 项）

## 重要研究口径

- 香港价格为 HKD，新加坡价格为 SGD；跨城市不直接比较绝对价格。
- `calendar.available` 是可订状态，不是真实入住率。
- 评论数量是需求活动代理，不是订单量或入住人数。
- 房源 ID 跨城市不唯一，必须使用 `city_key + listing_id`。
- 供需匹配指数 `M = D/(S+ε)` 是研究性相对指标，不是投资回报率。
- 房价模型预测的是挂牌价格统计关联，不是成交价格或因果效应。
- HHI/Gini 只描述平台公开房源的房东集中度，不代表真实市场垄断。

## 主要交付物

- `report/数据挖掘课程设计报告_香港新加坡短租分析_最终版.docx`（期末 54 页完整报告）
- `report/数据挖掘课程设计报告_香港新加坡短租分析_最终版.pdf`
- `短租市场数据/`（期末规范数据子目录与数据说明）
- `算法程序/`（期末规范算法程序子目录与程序说明）
- `outputs/excel/香港新加坡短租多维分析.xlsx`（运行流水线生成）
- `outputs/charts/echarts/dashboard.html`（运行流水线生成）
- `outputs/gephi/host_listing_neighbourhood.gexf`（运行流水线生成）
- `outputs/weka/` & `outputs/orange3/community_host_mining.ows`
- `outputs/powerbi/PowerBI模型说明.md`
- `docs/数据字典.md`、`docs/数据审查报告.md`
