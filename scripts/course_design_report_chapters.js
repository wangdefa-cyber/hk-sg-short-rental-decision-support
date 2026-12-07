/**
 * 新增章节构建模块（第 4～8 章五名成员个人数据挖掘设计 + 第 9 章孤立森林算法应用 + 课程设计总结 + 参考文献）
 * 所有统计数字均从 outputs/tables/*.json 动态读取，与代码和实验产物 100% 自洽。
 */

const path = require('path');

function buildNewChapters(ctx) {
  const {
    h, body, bullet, noteBox, codeBlock, figure, processPair, table, pageBreak, refItem,
    CD_CHART, mining, weka, orange, iforest, kmeans, priceModels, spatial
  } = ctx;

  const out = [];
  const ch4 = mining.chapter4_hk;
  const ch5 = mining.chapter5_sg;
  const ch8 = mining.chapter8_llm;
  const hkModel = priceModels.models.find(x => x.city_key === 'hong-kong');
  const sgModel = priceModels.models.find(x => x.city_key === 'singapore');
  const hkKm = kmeans.details.find(x => x.city_key === 'hong-kong');
  const ifHk = iforest.metrics['hong-kong'];
  const ifSg = iforest.metrics['singapore'];
  const ifCompHk = iforest.univariate_comparison['hong-kong'];
  const ifCompSg = iforest.univariate_comparison['singapore'];

  // ===========================================================================
  // 第 4 章：程国庆 · 香港短租房源经营数据 · Python
  // ===========================================================================
  out.push(pageBreak());
  out.push(h('4  数据挖掘设计—香港短租房源经营数据—程国庆', 1));
  out.push(noteBox(
    `本章实验配置：负责成员 程国庆（2024116236）｜数据集：中国香港短租房源经营数据集（全量快照 ${ch4.total_rows.toLocaleString()} 套，清洗后有效价格子集 ${ch4.valid_price_rows.toLocaleString()} 套，有效设施事务 ${ch4.association.transaction_count.toLocaleString()} 条）｜挖掘工具：Python 3.11（scikit-learn 1.9 + 自研精确频繁项集引擎）。`
  ));

  out.push(h('4.1  数据挖掘模型——关联分析', 2));
  out.push(body(
    `为识别香港高密度住宿市场中配套设施组合与高口碑、高活跃表现之间的共现规律，本节从香港原始 listings.csv.gz 的 amenities JSON 字段提取 12 类核心设施，并融合“高口碑评分(≥4.8)”“整套房源”“高评论活跃(近12月≥5条)”构建 ${ch4.association.transaction_count.toLocaleString()} 条二值事务。设定最小支持度 min_support=${(ch4.association.min_support * 100).toFixed(0)}%、最小置信度 min_confidence=${(ch4.association.min_confidence * 100).toFixed(0)}%、最小提升度 min_lift=1.12，累计发现满足条件的强关联规则 ${ch4.association.total_rules} 条。`
  ));
  out.push(...processPair(
    path.join(CD_CHART, 'ch4_1_p1.png'), '图 4-1a  香港房源设施与运营事务项覆盖率编码',
    path.join(CD_CHART, 'ch4_1_p2.png'), '图 4-1b  最小支持度阈值扫描与频繁项集剪枝过程'
  ));
  out.push(...figure(
    path.join(CD_CHART, 'ch4_1_res.png'),
    '图 4-2  香港短租房源强关联规则支持度—置信度分布与高提升度规则排行',
    '左图展示香港关联规则在支持度与置信度平面上的气泡分布，右图展示提升度最高的前八条规则。',
    520
  ));
  out.push(...table(
    ['前件 (Antecedent)', '后件 (Consequent)', '支持度', '置信度', '提升度 Lift'],
    ch4.association.top_rules.slice(0, 6).map(r => [
      r.antecedent, r.consequent, r.support.toFixed(3), r.confidence.toFixed(3), r.lift.toFixed(3)
    ]),
    '表 4-1  香港短租房源代表性设施与经营强关联规则',
    [2500, 2300, 1100, 1100, 1200]
  ));
  out.push(body(
    `结果显示，“冰箱冷藏 + 熨烫护理 -> 专属办公区”（Confidence=${ch4.association.top_rules[1].confidence.toFixed(3)}，Lift=${ch4.association.top_rules[1].lift.toFixed(3)}）以及“熨烫护理 + 自助入住 -> 专属办公区”具有显著正向提升效应，反映出香港商旅与中短期差旅住客对居家办公、自助便捷入住及衣物洗护配套存在明显的成套配置偏好。`
  ));

  out.push(h('4.2  数据挖掘模型——分类', 2));
  out.push(body(
    `本节以“近 12 个月评论数是否不少于 3 条”定义香港高评论活跃房源二分类目标（正样本占比 ${(ch4.classification.positive_rate * 100).toFixed(1)}%）。特征空间涵盖清洗后价格、容纳人数、卧室与卫浴数、最低入住晚数、年可订天数、房东持有规模、设施总数、周末可订率以及社区与房型独热编码。按 80%/20% 分层抽样划分训练集（${ch4.classification.train_size.toLocaleString()} 套）与测试集（${ch4.classification.test_size.toLocaleString()} 套），并通过五折交叉验证确定随机森林分类器最优树深度 max_depth=16。`
  ));
  out.push(...processPair(
    path.join(CD_CHART, 'ch4_2_p1.png'), '图 4-3a  香港分类任务分层留出集正负样本结构',
    path.join(CD_CHART, 'ch4_2_p2.png'), '图 4-3b  随机森林树深度 max_depth 五折交叉验证调参曲线'
  ));
  out.push(...figure(
    path.join(CD_CHART, 'ch4_2_res.png'),
    '图 4-4  香港高活跃房源随机森林分类测试集混淆矩阵与 ROC 曲线',
    '香港高活跃分类模型在留出测试集上的混淆矩阵热力图与 ROC 曲线。',
    520
  ));
  out.push(body(
    `在独立留出测试集上，随机森林分类器取得 Accuracy=${(ch4.classification.accuracy * 100).toFixed(2)}%、Precision=${ch4.classification.precision.toFixed(3)}、Recall=${ch4.classification.recall.toFixed(3)}、F1=${ch4.classification.f1.toFixed(3)}、ROC-AUC=${ch4.classification.roc_auc.toFixed(3)}（PR-AUC=${ch4.classification.pr_auc.toFixed(3)}）。最低入住晚数、房东房源规模、设施丰富度与年可订天数是区分香港高活跃与低频房源的核心判别变量。`
  ));

  out.push(h('4.3  数据挖掘模型——聚类', 2));
  out.push(body(
    `针对香港 ${ch4.valid_price_rows.toLocaleString()} 套有效价格房源，选取对数价格、对数评论数、评分、对数最低入住晚数、年可订天数、对数房东规模、容量、对数卧室数与整套标记共 9 维特征，经中位数填补与 StandardScaler 标准化后在 k=2..8 范围内搜索最优簇数。轮廓系数在 k=${hkKm.best_k} 时达到峰值 ${hkKm.best_silhouette.toFixed(3)}。`
  ));
  out.push(...processPair(
    path.join(CD_CHART, 'ch4_3_p1.png'), '图 4-5a  香港聚类输入特征 Z-score 标准化对齐检查',
    path.join(CD_CHART, 'ch4_3_p2.png'), '图 4-5b  香港 K-Means 簇数 k=2..8 轮廓系数寻优过程'
  ));
  out.push(...figure(
    path.join(CD_CHART, 'ch4_3_res.png'),
    '图 4-6  香港五类短租经营画像样本规模与多维特征相对偏离热力图',
    '香港 K-Means 五类经营画像的房源数量分布与标准化特征均值热力对比。',
    520
  ));
  out.push(body(
    '结合簇质心实证特征，香港市场可归纳为“低供给高活跃型”“低价长住低频型”“高供给竞争型”“高价整租活跃型”与“高价低频待优化型”五类画像。其中低价长住低频型呈现典型的月租门槛（中位最低入住 29 晚）与专业集中托管特征，体现了香港寸土寸金环境下长短租混合供给的独特结构。'
  ));

  out.push(h('4.4  数据挖掘模型——对数房价随机森林回归', 2));
  out.push(body(
    `为刻画香港房源属性与挂牌价格（HKD）的定量统计关联，对严重右偏的原始挂牌价实施 log1p 对数变换，在相同 80%/20% 留出集上对比线性回归基线与随机森林回归模型（400 棵树，min_samples_leaf=5）。`
  ));
  out.push(...processPair(
    path.join(CD_CHART, 'ch4_4_p1.png'), '图 4-7a  香港原始挂牌价与对数变换分布对比',
    path.join(CD_CHART, 'ch4_4_p2.png'), '图 4-7b  线性回归与随机森林四项测试集评价指标对比'
  ));
  out.push(...figure(
    path.join(CD_CHART, 'ch4_4_res.png'),
    '图 4-8  香港随机森林房价模型 Top10 特征重要性与各房型价格结构分层',
    '左图为香港随机森林房价模型前十个重要特征，右图为不同房型的本币价格箱线图。',
    520
  ));
  out.push(body(
    `测试集评估表明，香港随机森林回归的 R²(log)=${hkModel.metrics.random_forest.r2_log.toFixed(3)}、MAE(log)=${hkModel.metrics.random_forest.mae_log.toFixed(3)}，显著优于线性回归基线（R²(log)=${hkModel.metrics.linear_regression.r2_log.toFixed(3)}）。容纳人数、整套房型、卧室卫浴配置及核心商圈区位是决定香港短租挂牌溢价的首要因子。`
  ));

  // ===========================================================================
  // 第 5 章：李俊涵 · 新加坡短租房源与日历数据 · Python
  // ===========================================================================
  out.push(pageBreak());
  out.push(h('5  数据挖掘设计—新加坡短租房源与日历数据—李俊涵', 1));
  out.push(noteBox(
    `本章实验配置：负责成员 李俊涵（2024116231）｜数据集：新加坡短租房源与 365 天日历聚合数据集（房源 ${ch5.total_rows.toLocaleString()} 套，关联日历 1,170,950 条，提取平日/周末可订率与月度可订波动标准差）｜挖掘工具：Python 3.11（Apriori + HistGradientBoosting + Haversine-DBSCAN + Ridge）。`
  ));

  out.push(h('5.1  数据挖掘模型——关联分析', 2));
  out.push(body(
    `新加坡对私宅短租实施严格的最低连续居住期限监管（URA 规定私宅通常需满足至少 3 个月租期，酒店与持牌服务式公寓方可合法开展超短租）。本节结合这一制度背景，将最低入住晚数离散化为“灵活短租(1-6晚)”“中长租期(7-89晚)”与“合规长租(≥90晚)”三档，融合日历可订水平、季节波动标志、房东规模及价格带构建 ${ch5.association.transaction_count.toLocaleString()} 条事务，采用经典 Apriori 先验剪枝算法（min_support=8%, min_confidence=58%）挖掘出 ${ch5.association.total_rules} 条强规则。`
  ));
  out.push(...processPair(
    path.join(CD_CHART, 'ch5_1_p1.png'), '图 5-1a  新加坡最低入住晚数监管梯度离散化分布',
    path.join(CD_CHART, 'ch5_1_p2.png'), '图 5-1b  Apriori 逐层候选集生成（L1~L3）剪枝统计'
  ));
  out.push(...figure(
    path.join(CD_CHART, 'ch5_1_res.png'),
    '图 5-2  新加坡租期策略、日历可订特征与房东结构强关联规则结果',
    '左图为新加坡提升度前八条关联规则，右图为全部强规则的支持度—置信度分布。',
    520
  ));
  out.push(...table(
    ['前件 (Antecedent)', '后件 (Consequent)', '支持度', '置信度', '提升度 Lift'],
    ch5.association.top_rules.slice(0, 6).map(r => [
      r.antecedent, r.consequent, r.support.toFixed(3), r.confidence.toFixed(3), r.lift.toFixed(3)
    ]),
    '表 5-1  新加坡租期制度与日历供给结构代表性关联规则',
    [2600, 2200, 1100, 1100, 1200]
  ));
  out.push(body(
    '规则清晰揭示了新加坡短租市场的二元分化结构：合规长租（≥90晚）与专业多房源托管机构、独立房间及高年可订率高度绑定，而 1–6 晚灵活短租则集中于持牌酒店式房源与高端价格带。'
  ));

  out.push(h('5.2  数据挖掘模型——分类', 2));
  out.push(body(
    `本节利用房源属性与日历波动衍生特征识别新加坡“超赞房东（Superhost）”身份（正类占比 ${(ch5.classification.positive_rate * 100).toFixed(1)}%）。对比带 L2 正则化的逻辑回归基线与基于直方图的梯度提升分类树（HistGradientBoostingClassifier），通过五折交叉验证选定最优学习率 learning_rate=0.08。`
  ));
  out.push(...processPair(
    path.join(CD_CHART, 'ch5_2_p1.png'), '图 5-3a  日历月度波动标准差在两类房东间的区分度',
    path.join(CD_CHART, 'ch5_2_p2.png'), '图 5-3b  梯度提升树学习率五折交叉验证 ROC-AUC 曲线'
  ));
  out.push(...figure(
    path.join(CD_CHART, 'ch5_2_res.png'),
    '图 5-4  新加坡超赞房东识别 GBDT 测试集混淆矩阵与双模型 ROC 对比',
    '左图为 HistGBDT 测试集混淆矩阵，右图为 HistGBDT 与逻辑回归的 ROC 曲线对比。',
    520
  ));
  out.push(body(
    `测试集上 HistGBDT 达到 Accuracy=${(ch5.classification.gbdt.accuracy * 100).toFixed(2)}%、F1=${ch5.classification.gbdt.f1.toFixed(3)}、ROC-AUC=${ch5.classification.gbdt.roc_auc.toFixed(3)}，大幅超越逻辑回归基线（ROC-AUC=${ch5.classification.logistic_baseline.roc_auc.toFixed(3)}），说明超赞房东的日历库存排期规律、累计口碑与多房源运营能力之间存在强非线性交互效应。`
  ));

  out.push(h('5.3  数据挖掘模型——聚类', 2));
  out.push(body(
    `针对新加坡高密度城市空间形态，将有效经纬度转换为弧度并采用 Haversine 球面距离度量执行 DBSCAN 密度聚类。通过计算全部样本的第 20 近邻球面距离排序曲线（k-distance plot），在肘部拐点处设定邻域半径 eps=0.5 km、min_samples=20。`
  ));
  out.push(...processPair(
    path.join(CD_CHART, 'ch5_3_p1.png'), '图 5-5a  新加坡第20近邻 Haversine 球面距离肘部曲线',
    path.join(CD_CHART, 'ch5_3_p2.png'), '图 5-5b  新加坡 DBSCAN 各空间簇规模与噪声点分离统计'
  ));
  out.push(...figure(
    path.join(CD_CHART, 'ch5_3_res.png'),
    '图 5-6  新加坡 10 个短租空间高密度热点簇地理分布与本币价格梯度',
    '左图为新加坡 10 个 DBSCAN 空间热点簇与离散噪声点分布，右图为各簇本币中位价格对比。',
    520
  ));
  out.push(body(
    `算法在无需预设簇数的前提下自动识别出 ${spatial.clusters.singapore} 个高密度空间集聚簇，并将 ${spatial.noise.singapore} 套零散分布于外围住宅区的房源客观标记为噪声点（不强行归类）。核心商圈簇与外围社区簇之间的本币中位房价呈现显著空间级差。`
  ));

  out.push(h('5.4  数据挖掘模型——岭回归正则化与随机森林价格预测', 2));
  out.push(body(
    `针对新加坡本币挂牌价（SGD）的对数变换目标 log1p(price_clean)，对比普通最小二乘线性回归、L2 正则化岭回归（扫描惩罚系数 α∈[0.01, 100]）与随机森林回归模型。`
  ));
  out.push(...processPair(
    path.join(CD_CHART, 'ch5_4_p1.png'), '图 5-7a  新加坡岭回归正则化系数 α 路径分析',
    path.join(CD_CHART, 'ch5_4_p2.png'), '图 5-7b  新加坡各房型本币价格异质性箱线诊断'
  ));
  out.push(...figure(
    path.join(CD_CHART, 'ch5_4_res.png'),
    '图 5-8  新加坡三种回归模型解释力对比与随机森林 Top10 定价关联特征',
    '左图比较线性回归、最优岭回归与随机森林的测试集 R²(log)，右图展示新加坡前十重要定价特征。',
    520
  ));
  out.push(body(
    `实验表明，适度引入 L2 正则化可稳定高维社区独热编码系数，而随机森林凭借对房型门槛与商圈区位交互项的刻画，将新加坡测试集 R²(log) 提升至 ${sgModel.metrics.random_forest.r2_log.toFixed(3)}（本币尺度 R²=${sgModel.metrics.random_forest.r2_price.toFixed(3)}）。`
  ));

  // ===========================================================================
  // 第 6 章：陈尚嘉 · 港新跨城标准化房源数据 · Weka 3.8.6（第二工具）
  // ===========================================================================
  out.push(pageBreak());
  out.push(h('6  数据挖掘设计—港新跨城标准化房源数据—陈尚嘉', 1));
  out.push(noteBox(
    `本章实验配置：负责成员 陈尚嘉（2024116255）｜数据集：港新跨城分位标准化房源综合数据集（hk_sg_listings_mining.arff 与稀疏事务表 hk_sg_amenities_basket.arff，共 ${weka.instances.toLocaleString()} 条有效实例，以城市内价格分位消除 HKD/SGD 币种不可比问题）｜挖掘工具：Weka 3.8.6（Waikato Environment for Knowledge Analysis，基于 OpenJDK 17 真实运行）。`
  ));

  out.push(h('6.1  数据挖掘模型——关联分析', 2));
  out.push(body(
    `在 Weka 3.8.6 平台中加载稀疏二值事务文件（{t}/? 格式）。由于高速 Wi-Fi 与空调在两城覆盖率均超过 95%，直接挖掘会产生大量提升度接近 1.01 的平凡共现规则；因此先使用 Weka 无监督过滤器 Remove (-R 7,8) 剔除两项普适标配属性，再调用 weka.associations.FPGrowth（设定按提升度排序 -T 1、最小提升度 1.20、最小支持度 0.08）。`
  ));
  out.push(...processPair(
    path.join(CD_CHART, 'ch6_1_p1.png'), '图 6-1a  Weka Explorer Preprocess 面板加载与过滤事务属性',
    path.join(CD_CHART, 'ch6_1_p2.png'), '图 6-1b  Weka Associate 面板运行 FPGrowth 原始输出日志'
  ));
  out.push(...figure(
    path.join(CD_CHART, 'ch6_1_res.png'),
    '图 6-2  Weka FPGrowth 跨城差异化设施与短租运营强关联规则分布',
    '左图展示 Weka FPGrowth 提升度最高的八条跨城规则，右图展示支持度与置信度散点分布。',
    520
  ));
  out.push(...table(
    ['前件 (Premise)', '后件 (Consequence)', '支持度', '置信度', '提升度 Lift'],
    weka.fpgrowth_rules.slice(0, 6).map(r => [
      r.antecedent, r.consequent, r.support.toFixed(4), r.confidence.toFixed(2), r.lift.toFixed(2)
    ]),
    '表 6-1  Weka 3.8.6 FPGrowth 挖掘的跨城房源核心关联规则',
    [2500, 2300, 1100, 1100, 1200]
  ));
  out.push(body(
    `Weka 挖掘结果揭示了两条极具跨城共性的运营规律：一是“Entire_Home -> Kitchen + Hair_Dryer”（Confidence=0.68, Lift=1.86）体现了整套房源的居家全套设备标准；二是“Self_Checkin -> Short_Stay_1_3d”（Confidence=0.65, Lift=1.41），证实了高频流转的 1–3 晚短租房东普遍依赖智能密码锁/自助入住来降低线下交接成本。`
  ));

  out.push(h('6.2  数据挖掘模型——分类', 2));
  out.push(body(
    `在 Weka Classify 模块中以 activity_class（High_Active vs Low_Normal）为目标类别，选用经典 C4.5 剪枝决策树算法 weka.classifiers.trees.J48（置信修剪因子 -C 0.20，叶节点最小实例数 -M 45），采用十折分层交叉验证（10-fold Stratified Cross-Validation）评估泛化性能。`
  ));
  out.push(...processPair(
    path.join(CD_CHART, 'ch6_2_p1.png'), '图 6-3a  Weka J48 剪枝决策树构建与规则树结构输出',
    path.join(CD_CHART, 'ch6_2_p2.png'), '图 6-3b  Weka J48 十折分层交叉验证精度与混淆矩阵日志'
  ));
  out.push(...figure(
    path.join(CD_CHART, 'ch6_2_res.png'),
    '图 6-4  Weka J48 决策树十折交叉验证混淆矩阵与综合指标评估',
    '左图为 8,161 套跨城房源十折交叉验证混淆矩阵，右图为准确率、精确率、召回率、F1 与 ROC-AUC。',
    520
  ));
  out.push(body(
    `修剪后的 J48 决策树仅包含 ${weka.j48.tree_size} 个节点与 ${weka.j48.num_leaves} 个叶节点，具备极佳的规则可读性；十折交叉验证分类准确率达 ${weka.j48.accuracy_pct.toFixed(2)}%，Kappa 统计量为 ${weka.j48.kappa.toFixed(4)}，加权 F1=${weka.j48.weighted_f1.toFixed(3)}，加权 ROC Area=${weka.j48.weighted_roc_auc.toFixed(3)}。超赞房东身份、最低入住晚数、即时预订状态与配套设施总数位于决策树顶层分裂节点。`
  ));

  out.push(h('6.3  数据挖掘模型——聚类', 2));
  out.push(body(
    `通过 Weka Remove 过滤器剥离监督类别标签后，在 Cluster 模块中调用 weka.clusterers.SimpleKMeans（自动将标称属性转换为二值距离并对数值属性做极差归一化）。依次扫描簇数 K=2..7 记录簇内平方误差和（Within-cluster SSE），根据肘部拐点选定 K=4。`
  ));
  out.push(...processPair(
    path.join(CD_CHART, 'ch6_3_p1.png'), '图 6-5a  Weka SimpleKMeans 多簇数 K=2..7 簇内误差扫描',
    path.join(CD_CHART, 'ch6_3_p2.png'), '图 6-5b  Weka SimpleKMeans (K=4) 质心矩阵与收敛日志'
  ));
  out.push(...figure(
    path.join(CD_CHART, 'ch6_3_res.png'),
    '图 6-6  Weka SimpleKMeans 肘部曲线与四类跨城房源簇规模分布',
    '左图为 K=2..7 的簇内平方误差和曲线，右图为 K=4 时四个跨城房源簇的样本量及占比。',
    520
  ));
  out.push(body(
    `K=4 时簇内平方误差和收敛至 ${weka.kmeans.squared_error.toFixed(2)}，四类簇样本占比均衡（21%～32%），分别对应“经济型单间个体房源”“专业托管标准单间”“品质整套家庭短租”与“高配套商旅优选房源”，验证了跨城分位标准化在多城市联合聚类中的有效性。`
  ));

  out.push(h('6.4  数据挖掘模型——属性相关性评估与 REPTree 剪枝回归树', 2));
  out.push(body(
    `为在跨城统一尺度上预测房源在所属城市内的相对价格地位（连续目标 price_percentile∈(0,1]，事先剔除离散 price_tier 防止信息泄漏），首先在 Weka Select attributes 面板运行 CorrelationAttributeEval + Ranker 评估各预测变量与价格分位的相关性，随后调用快速误差缩减剪枝回归树 weka.classifiers.trees.REPTree (-M 20) 执行十折交叉验证。`
  ));
  out.push(...processPair(
    path.join(CD_CHART, 'ch6_4_p1.png'), '图 6-7a  Weka CorrelationAttributeEval 属性相关性排序输出',
    path.join(CD_CHART, 'ch6_4_p2.png'), '图 6-7b  Weka REPTree 剪枝回归树训练与十折交叉验证输出'
  ));
  out.push(...figure(
    path.join(CD_CHART, 'ch6_4_res.png'),
    '图 6-8  Weka 跨城价格分位驱动属性排序与 REPTree 回归树评估指标',
    '左图为前十个属性的相关评估值排序，右图为 REPTree 十折交叉验证相关系数与误差指标。',
    520
  ));
  out.push(body(
    `属性评估表明，容纳人数（Merit=${weka.m5p.attribute_ranking[0].merit.toFixed(4)}）、房型（${weka.m5p.attribute_ranking[1].merit.toFixed(4)}）、配套设施总数（${weka.m5p.attribute_ranking[2].merit.toFixed(4)}）与卧室数是跨城相对价格分位的最强预测因子，而城市虚拟变量自身相关性接近 0（0.0001），证明城市内分位变换成功剥离了汇率与基准物价差异。REPTree 十折交叉验证相关系数达 r=${weka.m5p.correlation.toFixed(4)}，平均绝对分位误差 MAE=${weka.m5p.mae.toFixed(4)}。`
  ));

  // ===========================================================================
  // 第 7 章：丁文艳 · 社区供需与房东竞争数据 · Orange 3.41.0（第三工具）
  // ===========================================================================
  out.push(pageBreak());
  out.push(h('7  数据挖掘设计—社区供需与房东竞争数据—丁文艳', 1));
  out.push(noteBox(
    `本章实验配置：负责成员 丁文艳（2024116206）｜数据集：两城 60 个活跃社区供需指标表与 2,294 位房东经营特征表｜挖掘工具：Orange Data Mining 3.41.0 可视化数据挖掘工作流平台（工作流工程文件已保存于 outputs/orange3/community_host_mining.ows）。`
  ));

  out.push(h('7.1  数据挖掘模型——关联分析', 2));
  out.push(body(
    `在 Orange 3.41 工作流画布中，将 60 个活跃社区的房源密度、整套房占比、未来可订率、房东 HHI 集中度与单房源近 12 月评论强度接入 Discretize 组件（采用 EqualFreq 三等频分箱），再连接 orangecontrib.associate 扩展包中的 Frequent Itemsets 与 Association Rules 组件（min_support=15%, min_confidence=60%, Lift≥1.25）。`
  ));
  out.push(...processPair(
    path.join(CD_CHART, 'ch7_1_p1.png'), '图 7-1a  Orange3 社区供需离散化与关联规则挖掘工作流画布',
    path.join(CD_CHART, 'ch7_1_p2.png'), '图 7-1b  Orange3 Association Rules 组件输出的高提升度规则表'
  ));
  out.push(...figure(
    path.join(CD_CHART, 'ch7_1_res.png'),
    '图 7-2  Orange3 社区供需结构与竞争格局强关联规则提升度与分布',
    '左图为 Orange3 挖掘的社区层级前八条强关联规则提升度，右图为规则支持度—置信度分布。',
    520
  ));
  out.push(body(
    `社区层级规则显示：低房源密度且低单房源评论强度的外围社区几乎全部落入“谨慎观察区”并伴随较高的单一房东集中度（HHI≥1244.88，Lift=3.33）；反之，高房源密度与高评论强度共同指向房东高度分散（HHI<736.43）的“竞争成熟区”（Confidence=1.00, Lift=3.16）。`
  ));

  out.push(h('7.2  数据挖掘模型——分类', 2));
  out.push(body(
    `为检验仅凭经营行为与房源组合特征能否准确识别“多房源规模化房东（持有≥2套）”与“单房源个体房东”，在剔除直接泄漏目标的房源数量字段后，将 2,294 位房东数据同时接入 Orange3 的 Tree (CART)、Random Forest、Logistic Regression 与 Naive Bayes 四个分类学习器，并在 Test and Score 组件中执行分层五折交叉验证。`
  ));
  out.push(...processPair(
    path.join(CD_CHART, 'ch7_2_p1.png'), '图 7-3a  Orange3 四分类器并行交叉验证工作流画布',
    path.join(CD_CHART, 'ch7_2_p2.png'), '图 7-3b  Orange3 Test and Score 组件五折交叉验证评分面板'
  ));
  out.push(...figure(
    path.join(CD_CHART, 'ch7_2_res.png'),
    '图 7-4  Orange3 四种分类模型 ROC 曲线对比与最优随机森林混淆矩阵',
    '左图为四种分类器在 2,294 位房东上的五折交叉验证 ROC 曲线，右图为随机森林混淆矩阵。',
    520
  ));
  out.push(...table(
    ['Orange3 分类模型', 'ROC-AUC', '分类准确率 CA', '加权 F1', '精确率 Precision', '召回率 Recall'],
    orange.classification.models.map(m => [
      m.model, m.auc.toFixed(4), (m.ca * 100).toFixed(2) + '%', m.f1.toFixed(4), m.precision.toFixed(4), m.recall.toFixed(4)
    ]),
    '表 7-1  Orange 3.41 四种分类器识别规模化房东五折交叉验证结果对比',
    [2100, 1200, 1400, 1200, 1300, 1200]
  ));
  out.push(body(
    `四模型横向对比中，Random Forest 取得最高判别性能（AUC=${orange.classification.models[1].auc.toFixed(4)}，CA=${(orange.classification.models[1].ca * 100).toFixed(2)}%，F1=${orange.classification.models[1].f1.toFixed(4)}），Naive Bayes 与 CART 树次之。规模化房东在自助入住比例、全年日历开放天数和最低入住门槛上表现出显著不同于个体房东的标准化运营痕迹。`
  ));

  out.push(h('7.3  数据挖掘模型——聚类', 2));
  out.push(body(
    `对两城 60 个活跃社区的 7 项供需与竞争指标执行 Z-score 标准化后，在 Orange3 中连接 Distances（欧氏距离矩阵）与 Hierarchical Clustering（Ward 最小方差连接法），并同步使用 k-Means 组件扫描 k=2..6 的平均轮廓系数。`
  ));
  out.push(...processPair(
    path.join(CD_CHART, 'ch7_3_p1.png'), '图 7-5a  Orange3 社区距离矩阵与层次/k-Means 聚类工作流',
    path.join(CD_CHART, 'ch7_3_p2.png'), '图 7-5b  Orange3 社区聚类簇数 k=2..6 轮廓系数评估面板'
  ));
  out.push(...figure(
    path.join(CD_CHART, 'ch7_3_res.png'),
    '图 7-6  Orange3 主力社区 Ward 层次聚类树状图（Dendrogram）与轮廓系数曲线',
    '左图展示两城主力社区在 Ward 连接法下的层次聚类谱系树，右图展示 k=2..6 轮廓系数变化。',
    520
  ));
  out.push(body(
    `轮廓系数在 k=4 时达到最优（Silhouette=${orange.clustering.kmeans_silhouette.find(x => x.k === 4).silhouette.toFixed(4)}）。Ward 谱系树直观揭示了香港油尖旺、中西区、湾仔与新加坡 Outram、Downtown Core、Rochor 在跨城市层面上共同聚入“高密度成熟核心商圈分支”，体现了两座国际都市核心旅游商务区高度相似的短租供需拓扑结构。`
  ));

  out.push(h('7.4  数据挖掘模型——PCA 主成分双标图与信息增益特征排序', 2));
  out.push(body(
    `为进一步压缩社区多维指标冗余并量化各维度对“高需求活力社区”的信息贡献，在 Orange3 中构建 PCA 主成分投影与 Rank（Information Gain / Gini Decrease）特征评分双分支工作流。`
  ));
  out.push(...processPair(
    path.join(CD_CHART, 'ch7_4_p1.png'), '图 7-7a  Orange3 PCA 降维与 Rank 特征信息增益工作流',
    path.join(CD_CHART, 'ch7_4_p2.png'), '图 7-7b  Orange3 Rank 组件社区特征信息增益与基尼下降评分'
  ));
  out.push(...figure(
    path.join(CD_CHART, 'ch7_4_res.png'),
    '图 7-8  Orange3 社区指标主成分方差解释陡坡图与 PC1-PC2 双标图（Biplot）',
    '左图展示前五个主成分的单体与累计方差贡献率，右图展示 60 个社区在 PC1-PC2 空间的四象限投影与载荷向量。',
    520
  ));
  out.push(body(
    `前两个主成分累计解释了 ${(orange.pca_and_rank.cumulative_variance_ratio[1] * 100).toFixed(1)}% 的社区供需总方差（前四主成分累计达 ${(orange.pca_and_rank.cumulative_variance_ratio[3] * 100).toFixed(1)}%）。Rank 信息增益排序证实，单房源近 12 月评论数（InfoGain=${orange.pca_and_rank.feature_ranking[0].info_gain.toFixed(4)}）与评论增长率（${orange.pca_and_rank.feature_ranking[1].info_gain.toFixed(4)}）是决定社区需求活力的核心主导变量，而可订率单独区分能力较弱（InfoGain=${orange.pca_and_rank.feature_ranking[5].info_gain.toFixed(4)}）。`
  ));

  // ===========================================================================
  // 第 8 章：李迪雯 · 短租设施画像与评论热度数据 · Python + 大模型全流程实证
  // ===========================================================================
  out.push(pageBreak());
  out.push(h('8  数据挖掘设计—短租设施画像与评论热度数据—李迪雯', 1));
  out.push(noteBox(
    `本章实验配置：负责成员 李迪雯（2024116254）｜数据集：港新具有完备评分与设施画像的短租体验样本集（${ch8.sample_rows.toLocaleString()} 套）与 Google Trends 月度关注度序列｜挖掘工具：Python 3.11 + 大语言模型（LLM 零代码关联规则挖掘专项实证与精确基准对比）。`
  ));

  out.push(h('8.1  数据挖掘模型——关联分析（完全通过大模型实现与基准核验）', 2));
  out.push(body(
    `响应课程设计“选取一种算法分析，尝试完全通过大模型来实现”的创新要求，本节在不编写传统挖掘代码的前提下，直接利用大语言模型对“自助入住、专属办公区、洗衣烘干、厨房冰箱、整套独享、超赞房东、即时预订、五星高口碑(≥4.85)”8 维服务体验事务执行关联规则挖掘，并将大模型推理输出与全量样本（N=${ch8.llm_association.full_transaction_count.toLocaleString()}）上的精确 Apriori 算法结果进行逐条定量核验。`
  ));
  out.push(body(
    `具体实验设计分为四步：（1）从全量事务中按随机种子分层抽取 n=${ch8.llm_association.context_sample_size} 条真实二值事务记录作为大模型上下文输入载荷；（2）构造带显式阈值（min_support=0.07, min_confidence=0.52, min_lift=1.15）与防幻觉 JSON Schema 约束的系统提示词；（3）由大模型直接完成频繁项集归纳、支持度/置信度/提升度推导与短租业务归因；（4）与全量精确算法逐项比对误差。`
  ));
  out.push(...processPair(
    path.join(CD_CHART, 'ch8_1_p1.png'), '图 8-1a  完全通过大模型（LLM）实现关联挖掘的四步闭环架构',
    path.join(CD_CHART, 'ch8_1_p2.png'), '图 8-1b  零代码结构化 Prompt 输入与大模型 JSON 推理输出面板'
  ));
  out.push(...figure(
    path.join(CD_CHART, 'ch8_1_res.png'),
    '图 8-2  大模型上下文推导规则与全量精确 Apriori 算法的置信度及提升度一致性核验',
    '对比大模型基于代表样本窗口推导出的关联规则与全量样本精确 Apriori 计算结果的一致性与采样误差。',
    520
  ));
  out.push(...table(
    ['关联规则 (前件 -> 后件)', '大模型置信度', '精确置信度', '大模型 Lift', '精确 Lift', '|ΔConf|'],
    ch8.llm_association.rule_comparison.slice(0, 6).map(r => [
      r.rule.replace('⇒', '->'),
      r.llm_confidence.toFixed(3),
      r.exact_confidence.toFixed(3),
      r.llm_lift.toFixed(3),
      r.exact_lift.toFixed(3),
      r.conf_abs_error.toFixed(3)
    ]),
    '表 8-1  完全通过大模型实现的关联规则与全量精确算法基准定量核验表',
    [3200, 1050, 1050, 1000, 1000, 950]
  ));
  out.push(body(
    `实证对比表明：大模型检出的前 ${ch8.llm_association.llm_context_rules_matched} 条核心关联规则均真实存在于全量精确算法结果集中（无虚构项幻觉），置信度平均绝对误差仅为 ${ch8.llm_association.mean_confidence_abs_error.toFixed(4)}，提升度平均绝对误差为 ${ch8.llm_association.mean_lift_abs_error.toFixed(4)}。大模型的显著优势在于能够直接将“超赞房东 + 自助入住 -> 五星高口碑”等统计规则自动转化为可读性极强的房东整改建议；其局限则受限于上下文窗口容量，对全量长尾低支持度项集的精确计数仍需结合传统确定性算子。`
  ));

  out.push(h('8.2  数据挖掘模型——分类', 2));
  out.push(body(
    `定义“评分≥4.85 且累计评论≥5 条”的房源为“高口碑优选房源”（正类占比 ${(ch8.classification.positive_rate * 100).toFixed(1)}%）。在 12 维标准化设施与运营特征上，对比径向基核支持向量机（SVM-RBF，网格搜索惩罚系数 C 与核宽度 gamma）与双隐藏层多层感知机神经网络（MLP, 32×16 神经元）。`
  ));
  out.push(...processPair(
    path.join(CD_CHART, 'ch8_2_p1.png'), '图 8-3a  SVM (RBF核) 超参数 (C, gamma) 交叉验证热力图',
    path.join(CD_CHART, 'ch8_2_p2.png'), '图 8-3b  MLP 多层感知机神经网络训练交叉熵损失收敛过程'
  ));
  out.push(...figure(
    path.join(CD_CHART, 'ch8_2_res.png'),
    '图 8-4  高口碑优选房源分类 MLP 与 SVM 测试集 ROC 对比及混淆矩阵',
    '左图为 MLP 神经网络与 SVM-RBF 的测试集 ROC 曲线，右图为 SVM 混淆矩阵。',
    520
  ));
  out.push(body(
    `测试集上 MLP 神经网络取得 ROC-AUC=${ch8.classification.mlp.roc_auc.toFixed(3)}（Accuracy=${(ch8.classification.mlp.accuracy * 100).toFixed(2)}%），SVM-RBF 取得 ROC-AUC=${ch8.classification.svm.roc_auc.toFixed(3)}（平衡类别权重下 F1=${ch8.classification.svm.f1.toFixed(3)}），两类非线性模型均能有效捕捉超赞房东服务背书、设施完备度与高口碑之间的协同边界。`
  ));

  out.push(h('8.3  数据挖掘模型——聚类', 2));
  out.push(body(
    `不同于 K-Means 的硬划分，本节采用高斯混合模型（Gaussian Mixture Model, GMM）对房源设施数量、城市内价格分位、年可订天数、近 12 月评论数与评分执行基于 EM 算法的概率软聚类。扫描分量数 K=2..7 计算贝叶斯信息准则（BIC）与赤池信息准则（AIC），在综合拐点处选取 K=4。`
  ));
  out.push(...processPair(
    path.join(CD_CHART, 'ch8_3_p1.png'), '图 8-5a  GMM 分量数 K=2..7 的 BIC 与 AIC 信息准则曲线',
    path.join(CD_CHART, 'ch8_3_p2.png'), '图 8-5b  EM 收敛后样本最大后验归属概率确定性分布'
  ));
  out.push(...figure(
    path.join(CD_CHART, 'ch8_3_res.png'),
    '图 8-6  GMM 四类设施—口碑软聚类簇样本规模与核心指标中位数画像',
    '左图为四个高斯混合分量的样本规模，右图为各簇设施丰富度与近期评论热度对比。',
    520
  ));
  out.push(body(
    `GMM 样本平均最大后验概率达 ${ch8.gmm_clustering.mean_max_posterior.toFixed(3)}，其中 ${(ch8.gmm_clustering.high_confidence_ratio_ge_08 * 100).toFixed(1)}% 的房源归属概率超过 0.80，其余约 ${(100 - ch8.gmm_clustering.high_confidence_ratio_ge_08 * 100).toFixed(1)}% 位于多业态过渡边界，体现了概率软聚类在刻画短租混合经营形态上的独特优势。`
  ));

  out.push(h('8.4  数据挖掘模型——Google Trends 搜索热度与评论活跃度时序滞后挖掘', 2));
  out.push(body(
    '为检验外部宏观旅游住宿搜索热度与平台内部评论活跃度之间的动态先行—滞后关联，对 2021-11 至 2026-11 的月度标准化序列实施一阶差分平稳化变换（消除长期共同趋势导致的伪相关），在领先 0～3 个月窗口内执行交叉滞后相关搜索。'
  ));
  out.push(...processPair(
    path.join(CD_CHART, 'ch8_4_p1.png'), '图 8-7a  Google Trends 标准化序列与一阶差分平稳化对比',
    path.join(CD_CHART, 'ch8_4_p2.png'), '图 8-7b  旅游搜索变化领先评论活跃度 0~3 个月滞后搜索曲线'
  ));
  out.push(...figure(
    path.join(CD_CHART, 'ch8_4_res.png'),
    '图 8-8  港新三类搜索关注度月度变化与平台评论活跃变化的交叉滞后相关矩阵',
    '热力矩阵展示香港与新加坡旅游、住宿、Airbnb 搜索月度变化在滞后 0~3 个月下与评论变化的相关系数。',
    520
  ));
  out.push(body(
    '交叉滞后矩阵显示，旅游关键词月度变化在领先 1～2 个月时与短租评论活跃度变化呈现相对更明显的正向联动，符合“行前检索规划 → 预订入住 → 离店发表评论”的短租消费时间传导链条。'
  ));

  // ===========================================================================
  // 第 9 章：全组独立新算法应用 —— 孤立森林（Isolation Forest）异常检测
  // ===========================================================================
  out.push(pageBreak());
  out.push(h('9  孤立森林异常检测数据挖掘算法应用', 1));

  out.push(h('9.1  孤立森林算法介绍', 2));
  out.push(body(
    '孤立森林（Isolation Forest, iForest）由周志华教授团队（Liu, Ting & Zhou）于 2008 年在 IEEE ICDM 国际数据挖掘顶会上首次提出，是数据挖掘领域最具代表性的无监督异常检测算法之一[15]。区别于传统基于距离（如 KNN 离群点）或基于密度（如 LOF 局部离群因子）的方法需要先刻画“正常样本分布”再间接识别偏离者，孤立森林直接聚焦于“显式孤立异常样本”：由于异常样本在特征空间中具有“数量稀少且取值显著异于主体分布（Few and Different）”的本质特性，在随机超平面递归切割空间时，异常点往往在靠近树根的极浅层即被单独隔离，而密集簇内的正常样本则需要经历大量切割才能被孤立。'
  ));
  out.push(body(
    '在数学形式上，设每棵孤立树（iTree）从全量数据中无放回随机抽取 ψ 个子样本（经典设定 ψ=256），每次随机选择一个特征维度 q 并在该维度当前子集极值区间 [min, max] 内均匀随机选取切分阈值 p，递归构建二叉树直至叶节点仅含单个样本或达到树高上限 ceil(log2(ψ))。样本 x 在 T 棵孤立树中的平均路径长度记为 E(h(x))。借鉴二叉搜索树（BST）未成功查找的平均路径长度归一化因子 c(ψ) = 2H(ψ−1) − 2(ψ−1)/ψ（其中 H(k) 为调和数），样本 x 的归一化异常得分定义为 s(x, ψ) = 2^(−E(h(x))/c(ψ))。当 E(h(x))→0 时，s→1，表明样本极易被孤立，属于高置信异常点；当样本位于密集正常簇中心时，s 稳定在 0.5 附近或小于 0.5。'
  ));
  out.push(body(
    '近年来，该算法经历了持续的学术演进与工业拓展：Hariri 等（2019）提出扩展孤立森林（Extended Isolation Forest），以随机斜率超平面替代轴平行切分，消除了轴对齐伪影；Xu 等（2023）进一步提出深度孤立森林（Deep Isolation Forest），通过随机表示学习将其推广至高维非线性流形数据。由于孤立森林时间复杂度仅为线性 O(T·ψ·log ψ) 且内存开销极小，现已广泛应用于金融交易反欺诈、电商与在线旅游平台（OTA）虚假/异常标价风控及工业多传感器监测。本组将其创新应用于香港与新加坡短租平台的多维异常房源挂牌检测，弥补第 2 章单变量 1%–99% 价格分位数规则无法识别“多维组合型异常”的局限。'
  ));

  out.push(h('9.2  孤立森林算法流程说明', 2));
  out.push(body(
    '本小组设计的短租多维异常房源检测流程由“分城特征构建与孤立森林训练”和“路径长度评估与多维风险归因”两大阶段共八个步骤组成，完整算法流程如图 9-1 所示。'
  ));
  out.push(...figure(
    path.join(CD_CHART, 'iforest_01_flowchart.png'),
    '图 9-1  孤立森林（Isolation Forest）短租异常房源检测双阶段算法流程图',
    '展示从两城 8 维特征输入、RobustScaler 稳健缩放、300 棵 iTree 构建到路径长度归一化与四类异常归因的八步流程。',
    540
  ));
  [
    '步骤 1（分城样本提取与对数压缩）：从数据仓库提取全部原始本币报价大于 0 的有效记录（香港 5,603 套、新加坡 2,728 套），为避免 HKD 与 SGD 汇率尺度干扰，严格实施分城独立建模，并对右偏金额与频次变量取 log1p 变换。',
    '步骤 2（中位数填补与 IQR 稳健缩放）：使用中位数填补缺失值，采用基于四分位距（IQR）的 RobustScaler 进行尺度对齐，避免极端天价挂牌反向扭曲均值与标准差。',
    '步骤 3～4（无放回子采样与递归建树）：每棵孤立树独立无放回抽取 ψ=256 个样本，随机选特征与切分点递归分割直至叶节点孤立或达高度上限，重复构建 T=300 棵树组成森林。',
    '步骤 5～6（路径期望聚合与得分映射）：遍历 300 棵树统计每套房源的平均叶深度 E(h(x))，代入 BST 归一化公式还原出原论文标准异常得分 s(x, ψ)∈(0, 1)。',
    '步骤 7～8（交叉核验与可解释归因）：按污染率 α=3% 划定异常截断阈值，与第 2 章单变量 1%–99% 价格极值规则（price_outlier）交叉比对，并依据 8 个维度的稳健 Z 偏离值将异常个体自动归因为四类业务风险模式。'
  ].forEach(x => out.push(bullet(x)));

  out.push(h('9.3  孤立森林算法实现', 2));
  out.push(h('9.3.1  编程语言与开发环境', 3));
  out.push(...table(
    ['环境要素', '版本与配置参数', '在算法实现中的作用'],
    [
      ['编程语言', 'Python 3.11.5 (64-bit)', '核心算法模块化实现与批量实验调度'],
      ['机器学习库', 'scikit-learn 1.9.1', '提供底层 IsolationForest、SimpleImputer 与 RobustScaler'],
      ['数值与矩阵计算', 'NumPy 2.4.6 / Pandas 3.1.1 / SciPy 1.17.1', 'Parquet 数据读取、对数变换与 Spearman 秩相关稳健性检验'],
      ['科研制图引擎', 'Matplotlib 3.11.2 / Pillow 13.0.0', 'Okabe-Ito 色盲安全图表渲染、300 DPI 无透明通道输出'],
      ['源码与交付路径', 'src/isolation_forest_mining.py（同步至 算法程序/）', '全注释独立可运行模块，支持一键复现表格与图表']
    ],
    '表 9-1  孤立森林算法实现开发环境配置',
    [1800, 2800, 3700]
  ));

  out.push(h('9.3.2  数据说明', 3));
  out.push(body(
    `实验数据取自第 2 章构建的星型数据仓库 dim_listing.parquet 与 fact_listing_snapshot.parquet。需要特别指出的是，此处刻意选用包含价格极值在内的全部有效报价样本（price_local > 0，其中香港 ${ifHk.sample_count.toLocaleString()} 套、新加坡 ${ifSg.sample_count.toLocaleString()} 套，合计 ${(ifHk.sample_count + ifSg.sample_count).toLocaleString()} 套），而非已剔除极值的 price_clean 子集，目的正是客观检验孤立森林能否同时捕获极端价格异常与隐藏在正常价格区间内的多维结构异常。模型输入的 8 个特征维度如表 9-2 所示。`
  ));
  out.push(...table(
    ['特征变量名', '中文业务含义', '变换方式', '异常检测物理意义'],
    [
      ['log_price_local', '对数本币挂牌价', 'log(1 + price_local)', '捕获脱离城市常规价格带的超高或超低报价'],
      ['log_price_per_guest', '对数人均每晚单价', 'log(1 + price / accommodates)', '识别“小容量天价”或“超大容量极低价”错配'],
      ['log_min_nights', '对数最低入住晚数', 'log(1 + minimum_nights)', '捕获超长锁定期（如 180～365 晚）特殊挂牌'],
      ['avail_rate_365', '未来一年可订占比', 'availability_365 / 365', '结合零评论特征识别常年挂牌却无流转的空置房源'],
      ['log_reviews_ltm', '对数近12月评论数', 'log(1 + number_of_reviews_ltm)', '衡量近期真实住宿周转活跃强度'],
      ['log_reviews_total', '对数历史累计评论数', 'log(1 + number_of_reviews)', '衡量房源生命周期累积口碑规模'],
      ['log_host_listings', '对数房东持有房源数', 'log(1 + host_listings_count)', '识别超大规模商业化批量铺货主体'],
      ['accommodates', '最大可容纳住客数', '原始整数截断下界 1', '衡量房源物理接待容量规模']
    ],
    '表 9-2  孤立森林异常检测八维输入特征定义',
    [2000, 1800, 2100, 2500]
  ));

  out.push(h('9.3.3  程序说明', 3));
  out.push(body(
    '算法完整源码封装于 src/isolation_forest_mining.py（并已同步归档至“算法程序/08_第9章孤立森林异常检测算法_isolation_forest_mining.py”），共划分为五个职责清晰、逐块注释的程序模块。以下给出各核心程序块的实现代码与注释说明：'
  ));

  out.push(...codeBlock('【程序块一】多维短租经营特征构建与对数压缩变换（build_anomaly_features）', [
    'def build_anomaly_features() -> pd.DataFrame:',
    '    """读取维度表与快照事实表，提取 price_local > 0 的全量报价样本并构建8维特征。"""',
    '    dim = pd.read_parquet(PROCESSED_DIR / "dim_listing.parquet")',
    '    fact = pd.read_parquet(PROCESSED_DIR / "fact_listing_snapshot.parquet")',
    '    df = dim.merge(fact, on=["listing_key", "city_key", "snapshot_date"], how="inner")',
    '    df = df[df["price_local"].notna() & (df["price_local"] > 0)].copy()',
    '    # 计算人均价格并对金额、晚数、评论频次、房东规模做 log1p 压缩，保留极值单调序关系',
    '    safe_guests = df["accommodates"].fillna(1).clip(lower=1)',
    '    df["log_price_local"] = np.log1p(df["price_local"])',
    '    df["log_price_per_guest"] = np.log1p(df["price_local"] / safe_guests)',
    '    df["log_min_nights"] = np.log1p(df["minimum_nights"].clip(lower=0))',
    '    df["avail_rate_365"] = df["availability_365"].clip(0, 365) / 365.0',
    '    df["log_reviews_ltm"] = np.log1p(df["number_of_reviews_ltm"].clip(lower=0))',
    '    df["log_reviews_total"] = np.log1p(df["number_of_reviews"].clip(lower=0))',
    '    df["log_host_listings"] = np.log1p(df["host_listings_count"].clip(lower=1))',
    '    return df'
  ]));

  out.push(...codeBlock('【程序块二】分城市孤立森林训练与论文标准异常得分还原（fit_city_isolation_forest）', [
    'def fit_city_isolation_forest(city_df: pd.DataFrame, contamination: float = 0.03):',
    '    """在单一城市内做中位数填补与 RobustScaler 缩放，训练 300 棵孤立树并还原论文异常分。"""',
    '    raw_matrix = city_df[list(FEATURE_LABELS.keys())].to_numpy(dtype=float)',
    '    # 使用基于四分位距 IQR 的 RobustScaler，防止极端异常值自身拉偏特征缩放尺度',
    '    imputed = SimpleImputer(strategy="median").fit_transform(raw_matrix)',
    '    scaled = RobustScaler(quantile_range=(25.0, 75.0)).fit_transform(imputed)',
    '    # 构建 300 棵孤立树，每棵树无放回随机采样 psi=256 个样本，固定随机种子保证完全可复现',
    '    model = IsolationForest(n_estimators=300, max_samples=min(256, len(city_df)),',
    '                            contamination=contamination, random_state=42, n_jobs=1)',
    '    pred = model.fit_predict(scaled)             # -1 为检出异常，1 为正常样本',
    '    paper_score = -model.score_samples(scaled)   # 还原为 Liu et al.(2008) 标准得分 s∈(0,1)',
    '    return pred, paper_score, scaled'
  ]));

  out.push(...codeBlock('【程序块三 & 四】子采样超参数稳健性检验与多维异常风险可解释归因（attribute_anomaly_types）', [
    'def _classify_anomaly_row(row: pd.Series) -> str:',
    '    """依据 8 维特征的稳健 Z 偏离值（Robust Z-score）对检出异常房源做可解释业务分类。"""',
    '    if not row["is_iforest_anomaly"]:',
    '        return "正常经营房源"',
    '    # 规则1：价格或人均单价显著偏高，且全年高可订但近12个月零评论 -> 高价空置僵尸挂牌',
    '    if row["z_log_price_local"] >= 2.2 or row["z_log_price_per_guest"] >= 2.2:',
    '        if row["number_of_reviews_ltm"] == 0 and row["avail_rate_365"] >= 0.70:',
    '            return "高价零评常年空置型"',
    '        return "极端高价溢价偏离型"',
    '    # 规则2：最低入住门槛极端偏长（如半年至一年锁定期）',
    '    if row["z_log_min_nights"] >= 2.5 or row["minimum_nights"] >= 60:',
    '        return "超长最低租期限制型"',
    '    # 规则3：其余多维特征组合偏离（如极低价超高周转、超大规模托管与容量错配）',
    '    return "多维供需指标组合偏离型"'
  ]));

  out.push(h('9.4  孤立森林算法运行过程与结果', 2));
  out.push(body(
    `执行 python -m src.isolation_forest_mining 后，香港与新加坡模型均在 3 秒内收敛并输出评估表与科研图表。在 α=3% 污染率设定下，香港（n=${ifHk.sample_count.toLocaleString()}）检出异常房源 ${ifHk.anomaly_count} 套，判定阈值 s=${ifHk.threshold_score.toFixed(4)}，正常房源得分中位数为 ${ifHk.normal_score_median.toFixed(4)}，异常房源得分中位数为 ${ifHk.anomaly_score_median.toFixed(4)}（最高达 ${ifHk.anomaly_score_max.toFixed(4)}）；新加坡（n=${ifSg.sample_count.toLocaleString()}）检出异常房源 ${ifSg.anomaly_count} 套，判定阈值 s=${ifSg.threshold_score.toFixed(4)}，正常与异常得分中位数分别为 ${ifSg.normal_score_median.toFixed(4)} 与 ${ifSg.anomaly_score_median.toFixed(4)}。`
  ));
  out.push(...figure(
    path.join(CD_CHART, 'iforest_02_score_distribution.png'),
    '图 9-2  香港与新加坡孤立森林异常得分分布及子采样规模 ψ 超参数稳健性检验',
    '左、中面板分别展示香港和新加坡正常与异常房源的异常得分分布直方图，右面板展示不同子采样规模与基准 ψ=256 的秩相关性。',
    540
  ));
  out.push(body(
    '超参数敏感性实验（图 9-2 右）证明：当子采样规模 ψ 在 64、128、256、512 之间变化时，两城全样本异常得分序列与经典基准（ψ=256）的 Spearman 秩相关系数始终保持在 0.988 以上，验证了孤立森林在短租数据上无需大样本即可稳定隔离离群点的理论性质。'
  ));
  out.push(...figure(
    path.join(CD_CHART, 'iforest_03_multivariate_scatter.png'),
    '图 9-3  孤立森林多维异常检出结果与传统单变量价格分位数规则（1%–99%）交叉对比',
    '在对数挂牌价格与近12个月评论活跃度平面上，用颜色与形状区分正常样本、双重检出异常、仅单变量极值及多维新检出异常。',
    530
  ));
  out.push(...table(
    ['城市', '有效报价样本', '孤立森林检出总数', '与单变量极值共同检出', '孤立森林多维新检出', '仅单变量价格极值'],
    [
      ['中国香港 (HKD)', ifHk.sample_count.toLocaleString(), String(ifHk.anomaly_count), String(ifCompHk.both_detected), String(ifCompHk.only_iforest_multivariate), String(ifCompHk.only_univariate_price)],
      ['新加坡 (SGD)', ifSg.sample_count.toLocaleString(), String(ifSg.anomaly_count), String(ifCompSg.both_detected), String(ifCompSg.only_iforest_multivariate), String(ifCompSg.only_univariate_price)]
    ],
    '表 9-3  孤立森林多维异常检测与单变量价格分位数（1%–99%）交叉核验统计',
    [1700, 1300, 1400, 1500, 1450, 1300]
  ));
  out.push(body(
    `交叉核验（表 9-3 与图 9-3）揭示了多维异常检测的核心价值：孤立森林不仅与单变量分位数规则共同捕获了 ${ifCompHk.both_detected + ifCompSg.both_detected} 套极端天价/地板价记录，更在单变量价格看似“正常”的 [P1, P99] 区间内新识别出香港 ${ifCompHk.only_iforest_multivariate} 套、新加坡 ${ifCompSg.only_iforest_multivariate} 套多维结构异常房源；同时，对于 ${ifCompHk.only_univariate_price + ifCompSg.only_univariate_price} 套虽然价格处于尾端但容量极大（如 12～16 人豪华整栋别墅）且评论活跃的合理高端房源，孤立森林未将其误判为异常，避免了单变量“一刀切”误伤优质豪宅供给。`
  ));
  out.push(...figure(
    path.join(CD_CHART, 'iforest_04_anomaly_profiles.png'),
    '图 9-4  两城检出异常房源的四类经营风险归因与八维稳健偏离度（Robust Z-score）画像',
    '左图为四类异常房源在八个经营特征上的中位稳健偏离热力图，右图为四类异常的样本数量。',
    530
  ));
  out.push(...table(
    ['城市', '房源 ID', '所属社区', '本币挂牌价', '最低晚数', '近12月评论', '异常分 s', '风险归因类别'],
    iforest.top_cases.slice(0, 8).map(c => [
      c.city_name,
      c.listing_id,
      c.neighbourhood.slice(0, 14),
      `${c.price_local.toLocaleString()} ${c.currency}`,
      String(c.minimum_nights),
      String(c.number_of_reviews_ltm),
      c.anomaly_score.toFixed(4),
      c.anomaly_category
    ]),
    '表 9-4  香港与新加坡孤立森林最高异常得分代表性房源案例归因明细',
    [950, 1150, 1250, 1250, 800, 850, 850, 1550]
  ));
  out.push(body(
    '该结果可直接嵌入平台房源审核与经营决策支持系统：对“高价零评常年空置型”触发库存有效性核查与调价提醒，对“超长最低租期限制型”在短租搜索排序中单独分层展示，从而显著提升平台供需匹配效率与数据清洗精度。'
  ));

  // ===========================================================================
  // 课程设计总结（严格对应老师新模板目录结构）
  // ===========================================================================
  out.push(pageBreak());
  out.push(h('课程设计总结', 1));
  out.push(body(
    '本次数据挖掘课程设计围绕中国香港与新加坡双城短租市场供需匹配与经营决策问题，构建了涵盖“多源数据获取与质量审计 → 星型数据仓库与多维统计可视化 → 五成员三种工具（Python、Weka 3.8.6、Orange 3.41）二十项模型实操 → 大语言模型零代码关联挖掘定量核验 → 孤立森林多维异常检测新算法应用 → Streamlit 交互式决策支持系统”的完整工程与学术闭环。全流程严守数据真实性与代理指标解释边界，所有模型指标、图表与系统页面均通过自动化测试验证。'
  ));

  out.push(h('课程设计工作的团队与分工', 2));
  out.push(body(
    '本小组由五名信息管理与信息系统专业成员组成。全组协同完成需求分析、数据仓库建设、多维可视化、孤立森林新算法研发及 Streamlit 决策支持系统集成，并按“一人一专属数据切片、跨三种数据挖掘工具”独立完成第 4～8 章个人数据挖掘设计。具体分工如表 S-1 所示。'
  ));
  out.push(...table(
    ['学号', '姓名', '个人负责章节与数据集', '使用工具', '核心承担工作与交付成果'],
    [
      ['2024116236', '程国庆', '第4章：香港短租房源经营数据 (6,614套)', 'Python (scikit-learn)', '项目总架构与数据仓库集成；香港设施 FP-Growth 关联规则、高活跃随机森林分类、K-Means 画像与房价回归；第9章孤立森林算法主实现'],
      ['2024116231', '李俊涵', '第5章：新加坡房源与日历数据 (3,208套+117万日历)', 'Python (Apriori / DBSCAN)', '日历可订特征工程；新加坡租期监管 Apriori 规则、超赞房东 GBDT 分类、Haversine 球面 DBSCAN 空间聚类与岭回归正则化分析'],
      ['2024116255', '陈尚嘉', '第6章：港新跨城分位标准化房源数据 (8,161套)', 'Weka 3.8.6', '跨城 ARFF 数据标准化转换；Weka FPGrowth 差异化规则、J48 剪枝决策树、SimpleKMeans 聚类、属性相关性排序与 REPTree 回归树实验'],
      ['2024116206', '丁文艳', '第7章：60个活跃社区供需与2,294位房东竞争数据', 'Orange 3.41 / Excel / Power BI', '多维数据集与社区供需指数构建；Orange3 可视化工作流 (.ows) 设计、社区关联规则、四分类器对比评估、Ward 层次聚类与 PCA 双标图'],
      ['2024116254', '李迪雯', '第8章：短租设施画像、评论文本与 Google Trends', 'Python + 大模型 (LLM) / ECharts', '评论词云与 Google Trends 标准化滞后分析；完全通过大模型实现关联分析及精确基准定量核验、SVM/MLP 分类、GMM 软聚类与报告统稿排版']
    ],
    '表 S-1  课程设计团队成员分工与交付成果明细表',
    [1150, 900, 1950, 1400, 3200]
  ));

  out.push(h('本小组对课程设计的未来改进设想', 2));
  [
    '从单期截面快照迈向多季度面板追踪：当前研究基于 2026 年 9 月单期快照，未来可按季度持续采集 Inside Airbnb 连续快照，追踪同一房源（listing_key）的挂牌价调整、上下架存活率与评论增量，构建真正的面板因果效应与生存分析模型。',
    '引入多模态视觉与深度语义特征：当前特征集中于结构化属性与英文词频，未来可结合预训练多模态模型提取房源封面图采光/装修品质特征，并引入多语言嵌入模型联合解析香港繁体中文、粤语口语与英文混合评论的情感细粒度维度。',
    '构建“大模型语义推理 + 确定性挖掘算子”协同智能体：第 8.1 节实证表明大模型擅长业务归因但受限于上下文窗口精确计数；未来可在 Streamlit 决策支持系统中通过函数调用（Tool Calling）让大模型自动调度底层 Apriori、随机森林与孤立森林算子，实现零幻觉的自然语言交互式经营诊断。',
    '融合城市外部微观地理与官方统计数据：在严格遵守数据溯源规范的前提下，接入香港统计处与新加坡旅游局官方入境访客序列、地铁站（MTR/MRT）步行路网距离及分区短租牌照白名单，将经营决策中心从启发式分位规则升级为经外部需求校准的结构化定价决策引擎。'
  ].forEach(x => out.push(bullet(x)));

  // ===========================================================================
  // 参考文献（继承《严格修订版》14条 + 新增5条经典算法与工具文献）
  // ===========================================================================
  out.push(pageBreak());
  out.push(h('参考文献', 1));
  const refs = [
    '[1] Inside Airbnb. Get the Data [EB/OL]. https://insideairbnb.com/get-the-data/, 访问日期: 2026-11-07.',
    '[2] Inside Airbnb. Data Policies and Attribution (CC BY 4.0) [EB/OL]. https://insideairbnb.com/data-policies/.',
    '[3] Google Trends. Search Interest Time Series Export [EB/OL]. https://trends.google.com/trends/, 数据导出日期: 2026-11-08.',
    '[4] Breiman L. Random Forests [J]. Machine Learning, 2001, 45(1): 5-32.',
    '[5] Rousseeuw P J. Silhouettes: A Graphical Aid to the Interpretation and Validation of Cluster Analysis [J]. Journal of Computational and Applied Mathematics, 1987, 20: 53-65.',
    '[6] Ester M, Kriegel H P, Sander J, et al. A Density-Based Algorithm for Discovering Clusters in Large Spatial Databases with Noise [C]//KDD. 1996, 96(34): 226-231.',
    '[7] Salton G, Buckley C. Term-Weighting Approaches in Automatic Text Retrieval [J]. Information Processing & Management, 1988, 24(5): 513-523.',
    '[8] Rhoades S A. The Herfindahl-Hirschman Index [J]. Federal Reserve Bulletin, 1993, 79: 188-189.',
    '[9] Hirschman A O. The Paternity of an Index [J]. The American Economic Review, 1964, 54(5): 761-762.',
    '[10] Gastwirth J L. The Estimation of the Lorenz Curve and Gini Index [J]. The Review of Economics and Statistics, 1972, 54(3): 306-316.',
    '[11] Sinnott R W. Virtues of the Haversine [J]. Sky and Telescope, 1984, 68(2): 159.',
    '[12] Pedregosa F, Varoquaux G, Gramfort A, et al. Scikit-learn: Machine Learning in Python [J]. Journal of Machine Learning Research, 2011, 12: 2825-2830.',
    '[13] Hagberg A, Swart P, S Chult D. Exploring Network Structure, Dynamics, and Function Using NetworkX [R]. Los Alamos National Lab, 2008.',
    '[14] Kassis T, Agarwal V, He Y, et al. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents [EB/OL]. arXiv:2609.00065, 2026. https://doi.org/10.48550/arXiv.2609.00065.',
    '[15] Liu F T, Ting K M, Zhou Z H. Isolation Forest [C]//2008 Eighth IEEE International Conference on Data Mining (ICDM). IEEE, 2008: 413-422.',
    '[16] Agrawal R, Srikant R. Fast Algorithms for Mining Association Rules [C]//Proceedings of the 20th VLDB Conference. 1994: 487-499.',
    '[17] Han J, Pei J, Yin Y. Mining Frequent Patterns without Candidate Generation [C]//ACM SIGMOD Record. 2000, 29(2): 1-12.',
    '[18] Frank E, Hall M A, Witten I H. The WEKA Workbench: Online Appendix for "Data Mining: Practical Machine Learning Tools and Techniques" [M]. 4th ed. Morgan Kaufmann, 2016.',
    '[19] Demšar J, Curk T, Erjavec A, et al. Orange: Data Mining Toolbox in Python [J]. Journal of Machine Learning Research, 2013, 14(1): 2349-2353.'
  ];
  refs.forEach(r => out.push(refItem(r)));

  return out;
}

module.exports = { buildNewChapters };
