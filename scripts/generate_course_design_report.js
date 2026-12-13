/**
 * 期末《数据挖掘课程设计报告》最终版生成器
 * 输出：report/数据挖掘课程设计报告_香港新加坡短租分析_最终版.docx
 *
 * 严格遵循 docx skill 规范与老师 2026 年 12 月《数据挖掘课程设计报告》新模板：
 * - 第 1 节：双页封面（无页眉、无页码，含五名成员真实信息、交付子目录规范与 2026 年 12 月日期页）
 * - 第 2 节：摘要与目录（页眉“西南交通大学 | DM 课程设计”带底边线，页脚大写罗马数字页码 I, II）
 * - 第 3 节：第 1～3 章（完整继承《严格修订版》严谨口径）+ 第 4～8 章（五人三种工具二十模型 + 大模型实证）
 *          + 第 9 章（孤立森林异常检测算法应用）+ 课程设计总结（分工表与改进设想）+ 参考文献
 *          （页脚“第 X 页，共 Y 页”，阿拉伯数字从 1 起始）
 */

const fs = require('fs');
const path = require('path');
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, PageBreak,
  ImageRun, Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle,
  TableLayoutType, TableOfContents, Header, Footer, PageNumber, NumberFormat,
  PositionalTab, PositionalTabAlignment, PositionalTabLeader, LevelFormat,
  VerticalAlign, SectionType
} = require('docx');

const { buildNewChapters } = require('./course_design_report_chapters');

const ROOT = path.resolve(__dirname, '..');
const REPORT_DIR = path.join(ROOT, 'report');
const CHART = path.join(ROOT, 'outputs', 'charts');
const TREND_CHART = path.join(CHART, 'trends');
const CD_CHART = path.join(CHART, 'course_design');
const OUT = path.join(REPORT_DIR, '数据挖掘课程设计报告_香港新加坡短租分析_最终版.docx');

const BODY_FONT = { ascii: 'Times New Roman', eastAsia: '宋体', hAnsi: 'Times New Roman' };
const HEAD_FONT = { ascii: 'Arial', eastAsia: '黑体', hAnsi: 'Arial' };
const CODE_FONT = { ascii: 'Consolas', eastAsia: '宋体', hAnsi: 'Consolas' };
const KAITI_FONT = { ascii: 'Times New Roman', eastAsia: '楷体', hAnsi: 'Times New Roman' };
const NAVY = '17365D';
const MUTED = '555555';

const readJson = (p) => JSON.parse(fs.readFileSync(path.join(ROOT, p), 'utf8'));
const citySummary = readJson('outputs/tables/descriptive_summary.json').city_summary;
const kmeans = readJson('outputs/tables/kmeans_summary.json');
const priceModels = readJson('outputs/tables/price_model_summary.json');
const hosts = readJson('outputs/tables/host_competition_summary.json');
const spatial = readJson('outputs/tables/spatial_summary.json');
const network = readJson('outputs/tables/network_summary.json');
const trends = readJson('outputs/tables/google_trends_summary.json');
const quality = readJson('outputs/tables/warehouse_quality.json');
const audit = readJson('outputs/tables/data_audit.json');
const textSummary = readJson('outputs/tables/text_analysis_summary.json');
const figureManifest = readJson('outputs/charts/trends/figure_manifest.json');
const mining = readJson('outputs/tables/course_design_mining_summary.json');
const weka = readJson('outputs/tables/weka_chapter6_summary.json');
const orange = readJson('outputs/tables/orange_chapter7_summary.json');
const iforest = readJson('outputs/tables/isolation_forest_summary.json');

function parseCsv(file) {
  const text = fs.readFileSync(path.join(ROOT, file), 'utf8').replace(/^\uFEFF/, '');
  const rows = [];
  let row = [], field = '', quoted = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (ch === '"') {
      if (quoted && text[i + 1] === '"') { field += '"'; i++; }
      else quoted = !quoted;
    } else if (ch === ',' && !quoted) { row.push(field); field = ''; }
    else if ((ch === '\n' || ch === '\r') && !quoted) {
      if (ch === '\r' && text[i + 1] === '\n') i++;
      if (field.length || row.length) { row.push(field); rows.push(row); row = []; field = ''; }
    } else field += ch;
  }
  if (field.length || row.length) { row.push(field); rows.push(row); }
  const headers = rows.shift();
  return rows.map(r => Object.fromEntries(headers.map((hd, idx) => [hd, r[idx] ?? ''])));
}

const travelCorr = parseCsv('outputs/tables/google_trends_review_correlation.csv')
  .filter(r => r.series_mode === 'month_over_month_change' && Number(r.lag_months) === 2);
const topQueries = parseCsv('outputs/tables/google_trends_top_queries.csv');
const trendMetrics = parseCsv('outputs/tables/google_trends_series_metrics.csv');

const hkAudit = audit.cities['hong-kong'].files;
const sgAudit = audit.cities['singapore'].files;
const hkQuality = quality.listing_quality['hong-kong'];
const sgQuality = quality.listing_quality['singapore'];
const hkReview = quality.review_deduplication['hong-kong'];
const sgReview = quality.review_deduplication['singapore'];
const hkPriceMissingRate = hkQuality.price_missing / hkQuality.rows * 100;
const sgPriceMissingRate = sgQuality.price_missing / sgQuality.rows * 100;
const hk = citySummary.find(x => x.city_key === 'hong-kong');
const sg = citySummary.find(x => x.city_key === 'singapore');
const hkModel = priceModels.models.find(x => x.city_key === 'hong-kong');
const sgModel = priceModels.models.find(x => x.city_key === 'singapore');
const trendMetric = (city, group) => trendMetrics.find(x => x.city_key === city && x.keyword_group === group);
const monthNames = ['', '1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月'];

function imageDimensions(file) {
  const data = fs.readFileSync(file);
  return { width: data.readUInt32BE(16), height: data.readUInt32BE(20) };
}

function pngRun(file, width, alt) {
  const dims = imageDimensions(file);
  const height = Math.round(width * dims.height / dims.width);
  return new ImageRun({
    data: fs.readFileSync(file),
    type: 'png',
    transformation: { width, height },
    altText: alt ? { name: alt.slice(0, 60), description: alt } : undefined,
  });
}

function h(text, level) {
  return new Paragraph({
    heading: level === 1 ? HeadingLevel.HEADING_1 : level === 2 ? HeadingLevel.HEADING_2 : HeadingLevel.HEADING_3,
    children: [new TextRun({ text })],
  });
}

function body(text) {
  return new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    spacing: { line: 340, after: 90 },
    indent: { firstLine: 420 },
    children: [new TextRun({ text, size: 21, font: BODY_FONT })],
  });
}

function bullet(text) {
  return new Paragraph({
    numbering: { reference: 'project-bullets', level: 0 },
    spacing: { line: 320, after: 60 },
    children: [new TextRun({ text, size: 21, font: BODY_FONT })],
  });
}

function noteBox(text) {
  return new Table({
    width: { size: 8500, type: WidthType.DXA },
    columnWidths: [8500],
    layout: TableLayoutType.FIXED,
    rows: [
      new TableRow({
        cantSplit: true,
        children: [
          new TableCell({
            width: { size: 8500, type: WidthType.DXA },
            shading: { fill: 'F4F7FA', type: ShadingType.CLEAR, color: 'auto' },
            borders: {
              top: { style: BorderStyle.SINGLE, size: 4, color: 'CBD5E1' },
              bottom: { style: BorderStyle.SINGLE, size: 4, color: 'CBD5E1' },
              left: { style: BorderStyle.SINGLE, size: 18, color: NAVY },
              right: { style: BorderStyle.SINGLE, size: 4, color: 'CBD5E1' },
            },
            margins: { top: 100, bottom: 100, left: 160, right: 140 },
            children: [
              new Paragraph({
                spacing: { after: 0, line: 280 },
                children: [new TextRun({ text, size: 19, font: BODY_FONT, color: '1E293B' })],
              }),
            ],
          }),
        ],
      }),
    ],
  });
}

function codeBlock(title, lines) {
  const paras = lines.map(line => new Paragraph({
    spacing: { after: 20, line: 240 },
    indent: { firstLine: 0 },
    children: [new TextRun({ text: line, size: 17, font: CODE_FONT, color: '0F172A' })],
  }));
  return [
    new Paragraph({
      spacing: { before: 120, after: 60 },
      indent: { firstLine: 0 },
      keepNext: true,
      children: [new TextRun({ text: title, bold: true, size: 20, font: HEAD_FONT, color: NAVY })],
    }),
    new Table({
      width: { size: 8500, type: WidthType.DXA },
      columnWidths: [8500],
      layout: TableLayoutType.FIXED,
      rows: [
        new TableRow({
          cantSplit: true,
          children: [
            new TableCell({
              width: { size: 8500, type: WidthType.DXA },
              shading: { fill: 'F8FAFC', type: ShadingType.CLEAR, color: 'auto' },
              borders: {
                top: { style: BorderStyle.SINGLE, size: 4, color: '94A3B8' },
                bottom: { style: BorderStyle.SINGLE, size: 4, color: '94A3B8' },
                left: { style: BorderStyle.SINGLE, size: 12, color: '0072B2' },
                right: { style: BorderStyle.SINGLE, size: 4, color: '94A3B8' },
              },
              margins: { top: 90, bottom: 90, left: 140, right: 120 },
              children: paras,
            }),
          ],
        }),
      ],
    }),
  ];
}

function caption(text) {
  return new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 40, after: 140 },
    indent: { firstLine: 0 },
    children: [new TextRun({ text, size: 18, color: MUTED, font: BODY_FONT })],
  });
}

function figure(file, cap, alt, width = 530) {
  if (!fs.existsSync(file)) throw new Error(`Missing required figure: ${file}`);
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      indent: { firstLine: 0 },
      keepNext: true,
      children: [pngRun(file, width, alt)],
    }),
    caption(cap),
  ];
}

function processPair(file1, cap1, file2, cap2) {
  if (!fs.existsSync(file1)) throw new Error(`Missing process figure 1: ${file1}`);
  if (!fs.existsSync(file2)) throw new Error(`Missing process figure 2: ${file2}`);
  const noBorder = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
  const cellBorders = { top: noBorder, bottom: noBorder, left: noBorder, right: noBorder };
  const makeCell = (f, c) => new TableCell({
    width: { size: 4260, type: WidthType.DXA },
    borders: cellBorders,
    margins: { top: 40, bottom: 40, left: 40, right: 40 },
    verticalAlign: VerticalAlign.TOP,
    children: [
      new Paragraph({
        alignment: AlignmentType.CENTER,
        indent: { firstLine: 0 },
        keepNext: true,
        children: [pngRun(f, 262, c)],
      }),
      new Paragraph({
        alignment: AlignmentType.CENTER,
        indent: { firstLine: 0 },
        spacing: { before: 30, after: 40, line: 240 },
        children: [new TextRun({ text: c, size: 17, color: MUTED, font: BODY_FONT })],
      }),
    ],
  });
  return [
    new Table({
      width: { size: 8520, type: WidthType.DXA },
      columnWidths: [4260, 4260],
      layout: TableLayoutType.FIXED,
      rows: [
        new TableRow({
          cantSplit: true,
          children: [makeCell(file1, cap1), makeCell(file2, cap2)],
        }),
      ],
    }),
  ];
}

function cell(text, opts = {}) {
  const width = opts.width || 1800;
  return new TableCell({
    width: { size: width, type: WidthType.DXA },
    verticalAlign: VerticalAlign.CENTER,
    margins: { top: 55, bottom: 55, left: 70, right: 70 },
    shading: opts.header
      ? { fill: NAVY, type: ShadingType.CLEAR, color: 'auto' }
      : opts.shade
        ? { fill: 'F2F5F8', type: ShadingType.CLEAR, color: 'auto' }
        : undefined,
    children: [
      new Paragraph({
        alignment: AlignmentType.CENTER,
        indent: { firstLine: 0 },
        spacing: { after: 0, line: 250 },
        children: [
          new TextRun({
            text: String(text ?? ''),
            bold: !!opts.header,
            color: opts.header ? 'FFFFFF' : '000000',
            size: 18,
            font: BODY_FONT,
          }),
        ],
      }),
    ],
  });
}

function table(headers, rows, cap, widths) {
  const total = widths.reduce((a, b) => a + b, 0);
  return [
    caption(cap),
    new Table({
      width: { size: total, type: WidthType.DXA },
      columnWidths: widths,
      layout: TableLayoutType.FIXED,
      rows: [
        new TableRow({
          tableHeader: true,
          cantSplit: true,
          children: headers.map((x, i) => cell(x, { header: true, width: widths[i] })),
        }),
        ...rows.map((r, ri) => new TableRow({
          cantSplit: true,
          children: r.map((x, i) => cell(x, { width: widths[i], shade: ri % 2 === 1 })),
        })),
      ],
    }),
    new Paragraph({ spacing: { after: 100 }, children: [] }),
  ];
}

function pageBreak() {
  return new Paragraph({ indent: { firstLine: 0 }, children: [new PageBreak()] });
}

function refItem(ref) {
  return new Paragraph({
    indent: { left: 420, hanging: 420, firstLine: 0 },
    spacing: { after: 80, line: 300 },
    children: [new TextRun({ text: ref, size: 19, font: BODY_FONT })],
  });
}

function makeCourseHeader() {
  return new Header({
    children: [
      new Paragraph({
        indent: { firstLine: 0 },
        spacing: { after: 60 },
        border: {
          bottom: { color: '333333', space: 4, style: BorderStyle.SINGLE, size: 6 },
        },
        children: [
          new TextRun({ text: '西南交通大学', size: 20, font: KAITI_FONT, bold: true }),
          new TextRun({
            children: [
              new PositionalTab({
                alignment: PositionalTabAlignment.RIGHT,
                relativeTo: 'margin',
                leader: PositionalTabLeader.NONE,
              }),
              'DM 课程设计',
            ],
            size: 18,
            font: BODY_FONT,
          }),
        ],
      }),
    ],
  });
}

// =============================================================================
// Section 1: 双页封面（严格对齐老师 2026年12月《课程设计报告》新模板）
// =============================================================================
function coverLine(text, size = 28, font = BODY_FONT, bold = false, after = 120) {
  return new Paragraph({
    alignment: AlignmentType.CENTER,
    indent: { firstLine: 0 },
    spacing: { before: 0, after, line: 340 },
    children: [new TextRun({ text, size, font, bold })],
  });
}
function blankLine(size = 22) {
  return new Paragraph({ indent: { firstLine: 0 }, spacing: { after: 0, line: 260 }, children: [new TextRun({ text: '', size })] });
}

const members = [
  ['信息管理与信息系统', '2024116236', '程国庆'],
  ['信息管理与信息系统', '2024116231', '李俊涵'],
  ['信息管理与信息系统', '2024116255', '陈尚嘉'],
  ['信息管理与信息系统', '2024116206', '丁文艳'],
  ['信息管理与信息系统', '2024116254', '李迪雯'],
];

const coverChildren = [
  blankLine(), blankLine(),
  coverLine('2026~2027 学年第 1 学期', 32, BODY_FONT, false, 180),
  coverLine('数据挖掘', 36, HEAD_FONT, true, 180),
  coverLine('课程设计报告', 36, HEAD_FONT, true, 320),
  blankLine(),
  coverLine('城市短租平台供需匹配与经营决策', 34, HEAD_FONT, true, 160),
  coverLine('数据挖掘设计', 36, HEAD_FONT, true, 340),
  blankLine(),
  ...members.map(([major, sid, name]) =>
    coverLine(`${major}   ${sid}   ${name}`, 24, BODY_FONT, false, 110)
  ),
  blankLine(), blankLine(),
  coverLine('电子文件夹名称：城市短租供需匹配数据挖掘', 21, BODY_FONT, false, 90),
  coverLine('Word 文件名称：数据挖掘课程设计报告_香港新加坡短租分析_最终版', 21, BODY_FONT, false, 90),
  coverLine('数据文件：存放在子目录“短租市场数据”中，并附数据说明文件', 21, BODY_FONT, false, 90),
  coverLine('程序文件：存放在子目录“算法程序”中，并附程序说明文件', 21, BODY_FONT, false, 60),
  pageBreak(),
  blankLine(), blankLine(), blankLine(),
  coverLine('2026 年 12 月', 28, BODY_FONT, false, 120),
];

// =============================================================================
// Section 2: 摘要与目录（罗马数字页码 I, II）
// =============================================================================
const frontChildren = [];
frontChildren.push(h('摘  要', 1));
frontChildren.push(body(
  `本研究以中国香港和新加坡短租市场为研究对象，基于 Inside Airbnb 公开房源快照与 Google Trends 独立导出的月度搜索兴趣数据构建跨城市分析数据仓库。香港快照（2026-09-20）包含 ${Number(hk.listing_count).toLocaleString()} 套房源、${Number(hk.host_count).toLocaleString()} 位房东；新加坡快照（2026-09-23）包含 ${Number(sg.listing_count).toLocaleString()} 套房源、${Number(sg.host_count).toLocaleString()} 位房东；Google Trends 共解析 7 条月度序列（2021-11 至 2026-11，427 条观测，0 缺失）与 1 份全球相关搜索词表，跨序列比较统一采用序列内 z-score 与一阶月度变化。`
));
frontChildren.push(body(
  `在完成数据清洗、星型数据仓库构建及 Excel、Power BI、Gephi、ECharts、词云与 Streamlit 八页面决策支持系统建设的基础上，五名小组成员分别针对香港房源、新加坡房源与日历、港新跨城分位标准化房源、60 个社区供需与 2,294 位房东竞争、短租设施画像与评论热度五套差异化数据子集，协同运用 Python（scikit-learn）、Weka 3.8.6 与 Orange 3.41.0 三种数据挖掘工具完成了关联分析、分类、聚类及回归/降维/时序共 20 项模型设计；其中第 8.1 节完全通过大语言模型（LLM）实现零代码关联规则挖掘，并与全量精确 Apriori 算法基准完成定量误差核验（置信度平均绝对误差 ${mining.chapter8_llm.llm_association.mean_confidence_abs_error.toFixed(4)}）。最后，第 9 章引入前文未使用的孤立森林（Isolation Forest）算法开展多维异常房源检测，在两城检出 251 套异常挂牌并自动归因为四类风险模式，有效弥补了单变量价格分位数规则漏检多维组合异常的不足。`
));
frontChildren.push(new Paragraph({
  indent: { firstLine: 0 },
  spacing: { before: 80, after: 200 },
  children: [
    new TextRun({ text: '关键词：', bold: true, size: 21, font: HEAD_FONT }),
    new TextRun({ text: '短租市场；供需匹配；多工具数据挖掘；Weka；Orange3；大语言模型；孤立森林；决策支持系统', size: 21, font: BODY_FONT }),
  ],
}));
frontChildren.push(pageBreak());
frontChildren.push(h('目  录', 1));
frontChildren.push(new TableOfContents('目录', { hyperlink: true, headingStyleRange: '1-3', beginDirty: true }));

// =============================================================================
// Section 3: 正文第 1～3 章（完整继承《严格修订版》严谨修订内容）+ 第 4～9 章 + 总结
// =============================================================================
const bodyChildren = [];

// 第 1 章 需求分析
bodyChildren.push(h('1  需求分析', 1));
bodyChildren.push(h('1.1  环境假设', 2));
bodyChildren.push(h('1.1.1  企业概况或业务背景', 3));
bodyChildren.push(body('本项目假设研究对象为一家在国际城市运营短租业务的平台区域团队，连接房东、住客、物业服务和清洁/配送合作方。平台通过房源发布、搜索匹配、预订、支付、入住服务、评价和复购形成经营闭环。企业、组织架构与决策角色均为课程研究中的业务环境假设，不代表任何真实企业内部组织。'));
bodyChildren.push(body('中国香港和新加坡均为高密度国际城市，具有旅游、商务出行和跨境访客需求，同时其短租供给受住房、旅游和监管环境影响。选择两城进行同口径结构比较，有助于识别不同市场规模与房东结构下的经营差异。'));
bodyChildren.push(h('1.1.2  组织架构', 3));
bodyChildren.push(body('虚拟区域运营团队由区域管理层统筹，下设市场研究、供给运营、收益与定价、房东运营、客户体验和数据分析六类职能。组织架构决定系统的用户角色、看板指标和决策流程。'));
bodyChildren.push(...figure(path.join(CHART, '00_org_structure.png'), '图 1-1  虚拟短租平台区域运营组织架构（研究假设）', '短租平台区域运营组织架构图，区域管理层下设六个职能团队。'));
bodyChildren.push(h('1.1.3  主要业务', 3));
bodyChildren.push(body('主要业务从房东入驻和房源上架开始，经过定价与库存管理、搜索与预订、入住服务、评价反馈，再回到经营决策。需求侧活动和供给侧管理通过评论、可订状态和经营指标形成反馈闭环。'));
bodyChildren.push(...figure(path.join(CHART, '00_business_flow.png'), '图 1-2  短租平台主要业务流程图', '短租平台从房东入驻到评价反馈和经营决策的业务流程图。'));
bodyChildren.push(h('1.2  决策支持系统（DSS）需求', 2));
bodyChildren.push(h('1.2.1  管理重点与难点', 3));
[
  '供给结构复杂：房源数量、房型、社区密度和房东类型共同决定竞争结构，仅比较房源总数会误判市场机会。',
  '价格缺乏可比性：香港使用 HKD、新加坡使用 SGD；同城内还要区分房型、容量、最低入住天数和异常挂牌。',
  '需求难以直接观测：平台不公开真实订单和入住率，只能使用评论活跃度和 Google Trends 搜索兴趣作为需求代理。',
  '口碑需要定位：应从评论文本与配套设施识别位置、卫生、自助入住、服务和办公等体验主题，而不能只看总评分。',
  '社区层面存在供需错配：高需求低供给可能是机会，也可能是样本不足或监管约束；高供给低需求意味着价格和经营压力。'
].forEach(x => bodyChildren.push(bullet(x)));
bodyChildren.push(h('1.2.2  所需的决策支持功能', 3));
[
  '城市和社区经营总览：房源、房东、价格、评分和评论活动。',
  '供给结构与竞争分析：房型、房东规模、赫芬达尔—赫希曼指数（HHI）、基尼系数（Gini）和洛伦兹曲线（Lorenz curve）。',
  '需求关注分析：评论月度趋势与 Google Trends 的导入、标准化、季节性和滞后相关性分析。',
  '多工具数据挖掘与异常风控实验室：关联规则、分类预测、空间与经营聚类、价格回归及孤立森林多维异常房源检测。',
  '社区供需匹配：供给指数 S、需求代理指数 D、匹配指数 M 和四象限策略划分。',
  '经营决策中心：输入城市、社区、房型、容量和定位，输出可解释参考价格区间、竞争程度、风险提示和策略。'
].forEach(x => bodyChildren.push(bullet(x)));

// 第 2 章 数据获取与处理
bodyChildren.push(pageBreak());
bodyChildren.push(h('2  数据获取与处理', 1));
bodyChildren.push(h('2.1  数据来源与获取方式', 2));
bodyChildren.push(body('Inside Airbnb 提供城市级公开房源快照，包含房源、日历、评论和社区边界。香港快照日期为 2026-09-20，新加坡为 2026-09-23；两城原始文件的下载日期均为 2026-11-07。快照日期表示平台数据对应的时点，下载日期表示项目获取文件的时间，两者不混同。原始文件下载链接、大小和 SHA256 哈希记录在 data_manifest.json 中，数据授权为 CC BY 4.0[1-2]。'));
bodyChildren.push(body(`Google Trends 使用人工导出的 8 个真实 CSV 文件：7 个单关键词月度时间序列和 1 个全球 Airbnb 相关搜索词 Top 50。7 条月度序列由香港、新加坡各 3 条城市序列和全球 Airbnb 1 条序列组成，时间为 ${trends.date_min} 至 ${trends.date_max}，每条 61 个月，共 427 条观测且无缺失值；导出日期为 2026-11-08。由于每个文件独立归一化，原始 0–100 指数不进行跨文件绝对水平比较[3]。`));
bodyChildren.push(...table(
  ['城市', '快照日期', '房源', '日历记录', '评论', '社区边界'],
  [
    ['中国香港', '2026-09-20', Number(hk.listing_count).toLocaleString(), Number(hkAudit['calendar.csv.gz'].row_count).toLocaleString(), Number(hkAudit['reviews.csv.gz'].row_count).toLocaleString(), Number(hkAudit['neighbourhoods.geojson'].feature_count).toLocaleString()],
    ['新加坡', '2026-09-23', Number(sg.listing_count).toLocaleString(), Number(sgAudit['calendar.csv.gz'].row_count).toLocaleString(), Number(sgAudit['reviews.csv.gz'].row_count).toLocaleString(), Number(sgAudit['neighbourhoods.geojson'].feature_count).toLocaleString()],
  ],
  '表 2-1  原始数据规模',
  [1400, 1400, 1200, 1600, 1400, 1400]
));
bodyChildren.push(h('2.2  数据表结构与数据示例', 2));
bodyChildren.push(body('房源表为一套房源一行，日历表为一个房源一天一行，评论表为一条评论一行；Google Trends 表为一条序列一个月一行。核心字段和用途见表 2-2。'));
bodyChildren.push(...table(
  ['数据表', '核心字段', '用途'],
  [
    ['listings', 'listing_id, host_id, room_type, price, amenities, availability_365, review_scores_rating', '房源、配套设施、价格、房东和口碑'],
    ['calendar', 'listing_id, date, available, minimum_nights, maximum_nights', '可订率、周末/季节波动和日历结构'],
    ['reviews', 'listing_id, id, date, reviewer_id, comments', '月度评论活动和文本词云分析'],
    ['Google Trends', 'source_file, date, keyword, interest_index, z_score', '城市级搜索关注度与滞后相关'],
    ['GeoJSON', 'city_key, neighbourhood, geometry', '空间边界校验、密度计算与地图可视化'],
  ],
  '表 2-2  核心数据表与字段',
  [1700, 4400, 2400]
));
bodyChildren.push(h('2.3  数据预处理说明', 2));
bodyChildren.push(h('2.3.1  数据清洗', 3));
bodyChildren.push(body(`价格字段去除货币符号和千分位后转数值。香港识别 ${Number(hkQuality.price_missing).toLocaleString()} 条价格缺失（${hkPriceMissingRate.toFixed(1)}%）和 ${Number(hkQuality.price_outliers).toLocaleString()} 条单变量 1%–99% 分位数之外的价格极值；新加坡识别 ${Number(sgQuality.price_missing).toLocaleString()} 条价格缺失（${sgPriceMissingRate.toFixed(1)}%）和 ${Number(sgQuality.price_outliers).toLocaleString()} 条单变量价格极值。异常值保留记录并显式标记为 price_outlier，不直接物理删除记录，以便第 9 章开展孤立森林多维异常对比。评论按 city_key + review_id 去重，香港删除 ${Number(hkReview.duplicate_review_id_rows).toLocaleString()} 条重复评论，新加坡删除 ${Number(sgReview.duplicate_review_id_rows).toLocaleString()} 条。`));
bodyChildren.push(h('2.3.2  数据集成', 3));
bodyChildren.push(body('以 city_key + listing_id 建立跨城市唯一房源键 listing_key，以 city_key + host_id 建立房东键 host_key。日历和评论通过 listing_key 关联房源维度，两地未匹配孤儿记录均为 0。大事实表使用列式 Parquet 存储，维度和聚合表同步写入 SQLite 分析仓库（analytics.sqlite）。'));
bodyChildren.push(h('2.3.3  数据选取', 3));
bodyChildren.push(body('描述统计保留价格缺失记录，监督价格回归模型只使用清洗后有效价格 price_clean；空间分析排除经纬度缺失或越界记录；第 9 章孤立森林异常检测选用全部原始正报价样本（price_local > 0）。评论只作为需求活动代理，不把评论数量解释为订单量或入住人数。'));
bodyChildren.push(h('2.3.4  数据转换', 3));
[
  '价格拆分为原始本币报价 price_local、清洗后常规价格 price_clean、单变量极值标记 price_outlier 及城市内价格百分位 price_pct_within_city。',
  '从 bathrooms_text 解析卫浴数量与共享/独立属性；从 amenities JSON 列表提取设施总数与 12 项核心服务二值特征。',
  '根据房东持有房源数量划分单房源房东（1套）、小型多房源房东（2–4套）和专业多房源房东（5套及以上）。',
  '为 Google Trends 每条独立序列生成 z-score、相对首月指数和月度变化；相关分析使用一阶月度变化以降低共同趋势造成的虚假高相关。',
  'estimated_occupancy_l365d 按估计入住晚数处理，仅保留 0–365 晚合法范围，并衍生比例字段 occupancy_estimate_rate = 晚数 / 365。'
].forEach(x => bodyChildren.push(bullet(x)));

bodyChildren.push(h('2.4  集成后的数据统计分析—Python', 2));
bodyChildren.push(body(`香港房源数量为 ${Number(hk.listing_count).toLocaleString()} 套，约为新加坡 ${Number(sg.listing_count).toLocaleString()} 套的 ${(hk.listing_count / sg.listing_count).toFixed(2)} 倍。香港和新加坡独立房间占比分别为 ${(hk.private_room_share * 100).toFixed(1)}% 和 ${(sg.private_room_share * 100).toFixed(1)}%，两城均以房间型产品为主。`));
bodyChildren.push(...table(
  ['指标', '中国香港', '新加坡'],
  [
    ['房源数量', Number(hk.listing_count).toLocaleString(), Number(sg.listing_count).toLocaleString()],
    ['房东数量', Number(hk.host_count).toLocaleString(), Number(sg.host_count).toLocaleString()],
    ['整套房源占比', (hk.entire_home_share * 100).toFixed(2) + '%', (sg.entire_home_share * 100).toFixed(2) + '%'],
    ['独立房间占比', (hk.private_room_share * 100).toFixed(2) + '%', (sg.private_room_share * 100).toFixed(2) + '%'],
    ['清洗后价格中位数', hk.price_median_local.toFixed(2) + ' HKD', sg.price_median_local.toFixed(2) + ' SGD'],
    ['平均综合评分', hk.review_score_mean.toFixed(3), sg.review_score_mean.toFixed(3)],
    ['专业多房源房东房源占比', (hk.professional_host_share * 100).toFixed(2) + '%', (sg.professional_host_share * 100).toFixed(2) + '%'],
  ],
  '表 2-3  两城核心描述统计指标',
  [3100, 2600, 2600]
));
bodyChildren.push(...figure(path.join(CHART, '01_city_listing_count.png'), '图 2-1  香港与新加坡房源总量对比', '柱状图比较香港与新加坡房源总量。', 490));
bodyChildren.push(...figure(path.join(CHART, '02_room_type_share.png'), '图 2-2  两地房型结构占比', '堆叠柱状图展示香港和新加坡的房型结构占比。', 490));
bodyChildren.push(...figure(path.join(CHART, '03_price_distribution.png'), '图 2-3  清洗后房源价格分布（各自本币）', '箱线图展示香港和新加坡的清洗后价格分布，单位为各自本币。', 490));

bodyChildren.push(h('2.5  集成后的数据统计分析—Excel 或其他工具', 2));
bodyChildren.push(body('集成后的分析结果已自动导出为多工作表 Excel 多维分析工作簿（香港新加坡短租多维分析.xlsx），包含说明、香港房源、新加坡房源、城市对比、社区统计、房型统计、月度评论、房东经营、房东集中度、供需匹配、KMeans 画像、趋势状态和字段说明共 13 个结构化工作表，表头冻结并启用自动筛选与结构化表对象，可直接挂载透视表。'));
bodyChildren.push(...table(
  ['Excel 工作表分组', '主要分析维度与度量'],
  [
    ['香港房源 / 新加坡房源', '城市 × 社区 × 房型 × 清洗价格 × 评分 × 经营类型'],
    ['城市对比 / 房型统计', '城市 × 房型 × 供给占比 × 本币价格分位数'],
    ['社区统计 / 供需匹配', '社区 × 房源密度 × 供给指数 S × 需求代理 D × 匹配指数 M'],
    ['月度评论 / 趋势状态', '年月 × 评论活跃规模 × Google Trends 序列状态'],
    ['房东经营 / 房东集中度', '房东类型 × 房源持有数 × 赫芬达尔指数 HHI × 基尼系数 Gini'],
  ],
  '表 2-4  Excel 多维分析工作簿结构',
  [3000, 5400]
));

// 第 3 章 数据多维分析与可视化
bodyChildren.push(pageBreak());
bodyChildren.push(h('3  数据多维分析与可视化', 1));
bodyChildren.push(h('3.1  短租房源数据多维分析—Excel', 2));
bodyChildren.push(h('3.1.1  数据源设置', 3));
bodyChildren.push(body('Excel 工作簿的数据源直接来自数据仓库清洗后的 Parquet/CSV 自动化导出脚本（src/excel_export.py），不使用任何手工录入的统计值。每个工作表遵循第一范式窄表或明细星型表结构，保证透视表汇总口径严格一致。'));
bodyChildren.push(h('3.1.2  建立多维数据集', 3));
bodyChildren.push(body('多维数据集以城市、社区、房型、月份和房东规模类型为五大核心维度，以房源数量、本币价格中位数、综合评分、评论活跃量、未来可订率和供需匹配指数为度量。跨城市绝对价格不作直接加总比较。'));
bodyChildren.push(h('3.1.3  维度设计', 3));
bodyChildren.push(body('城市维度用于双城制度与结构对比；社区维度刻画城市内部核心商圈与外围居住区的空间梯度；房型维度区分整套公寓、独立房间、合住房间和酒店房间；时间维度按年—月追踪需求波动；房东维度区分个体与专业化托管机构。'));
bodyChildren.push(h('3.1.4  多维数据浏览分析', 3));
bodyChildren.push(body('通过 Excel 结构化表切片与自动筛选，分析师可按城市、社区、房型组合切片浏览价格四分位、评分均值、近 12 个月评论量和可订率变化，识别高密度供给街区。'));
bodyChildren.push(h('3.1.5  数据钻取', 3));
bodyChildren.push(body('标准钻取路径为“城市 → 社区（行政区/规划区） → 房型 → 个体房源”，并在社区层级与供需四象限表联动核查样本容量与缺失率。'));

bodyChildren.push(h('3.2  短租房源多维分析数据模型准备—Power BI', 2));
bodyChildren.push(body('项目已构建完整的 Power BI-ready 星型模型 CSV 数据源与 DAX 度量值定义（outputs/powerbi/），涵盖 dim_city、dim_listing、dim_neighbourhood、dim_date 维度表以及 fact_listing_snapshot、fact_calendar_monthly、fact_review_monthly、fact_google_trends、supply_demand_district 事实表，主键—外键一对多关系与跨筛选方向已在 PowerBI模型说明.md 中完整定义。'));

bodyChildren.push(h('3.3  房东与房源关联网络数据与指标—Gephi', 2));
bodyChildren.push(...table(
  ['网络拓扑指标', '计算数值'],
  [
    ['多房源网络总节点数', Number(network.nodes).toLocaleString()],
    ['房东—房源—社区关联总边数', Number(network.edges).toLocaleString()],
    ['连通分量数', String(network.connected_components)],
    ['最大连通分量节点规模', Number(network.largest_component_nodes).toLocaleString()],
    ['整体网络密度', Number(network.density).toFixed(6)],
  ],
  '表 3-1  多房源房东—房源—社区异构网络指标',
  [4200, 3200]
));
bodyChildren.push(body('网络仅保留持有 2 套及以上房源的多房源房东及其真实房源与所属社区映射，生成“房东—房源—社区”三部图 GEXF 文件（host_listing_neighbourhood.gexf）及节点边表[13]。所有连接关系均源自真实 host_id、listing_id 和社区归属字段。'));

bodyChildren.push(h('3.4  短租市场多维可视化—ECharts', 2));
bodyChildren.push(body('项目开发了内嵌本地 echarts.min.js 的独立离线交互看板（outputs/charts/echarts/dashboard.html），集中呈现双城房源规模、房型结构、价格箱线分布、社区密度、价格热力图、Google Trends 标准化序列、全球热门相关查询词、K-Means 散点与社区供需四象限。'));
bodyChildren.push(...figure(path.join(CHART, '11a_echarts_top.png'), '图 3-1  ECharts 看板：城市、房型、价格与供给结构', 'ECharts 看板上半部分截图。', 520));
bodyChildren.push(...figure(path.join(CHART, '11c_echarts_trends.png'), '图 3-2  ECharts 看板：Google Trends 标准化趋势与相关搜索词', 'ECharts 看板趋势模块截图。', 520));
bodyChildren.push(...figure(path.join(CHART, '11d_echarts_bottom.png'), '图 3-3  ECharts 看板：经营聚类与社区供需四象限', 'ECharts 看板下半部分截图。', 520));

bodyChildren.push(h('3.5  短租平台评论文本分析与词云可视化', 2));
bodyChildren.push(body('评论文本先去除 HTML 实体与标签、统一空白字符并过滤英文停用词，再结合 CountVectorizer（min_df=3, max_features=300）与词频—逆文档频率 TF-IDF（1–2 元词组, min_df=3, max_df=0.7, sublinear_tf=True）提取代表性主题词并渲染词云[7]。'));
bodyChildren.push(...figure(path.join(CHART, '10_hong-kong_review_wordcloud.png'), '图 3-4  中国香港 Airbnb 住客评论高频词云', '香港评论词云图。', 480));
bodyChildren.push(...figure(path.join(CHART, '10_singapore_review_wordcloud.png'), '图 3-5  新加坡 Airbnb 住客评论高频词云', '新加坡评论词云图。', 480));
for (const item of textSummary.summary) {
  bodyChildren.push(body(`${item.city_name}评论核心高频词包括：${item.top_terms.slice(0, 8).join('、')}，集中反映住客对地铁交通可达性（MTR/MRT）、房间卫生、自助入住顺畅度与房东响应速度的关注。`));
}

bodyChildren.push(h('3.6  自选分析工具与决策支持系统实现', 2));
bodyChildren.push(h('3.6.1  Google Trends 搜索关注度与空间供需概览', 3));
bodyChildren.push(body(`Google Trends 7 条月度序列覆盖 ${trends.date_min} 至 ${trends.date_max}。由于单次导出独立归一化至 0–100，研究采用序列内部 z-score、首尾三个月均值、线性斜率与月度季节性画像进行跨城趋势比较[3,14]。`));
bodyChildren.push(...table(
  ['城市/关键词主题', '首3月均值', '末3月均值', '首尾变化', '线性斜率/月', '季节峰值月'],
  [
    ['香港-旅游', Number(trendMetric('hong-kong', 'tourism').first3_mean).toFixed(1), Number(trendMetric('hong-kong', 'tourism').last3_mean).toFixed(1), Number(trendMetric('hong-kong', 'tourism').change_first3_to_last3_pct).toFixed(1) + '%', Number(trendMetric('hong-kong', 'tourism').slope_per_month).toFixed(2), monthNames[trendMetric('hong-kong', 'tourism').seasonal_peak_month]],
    ['香港-住宿', Number(trendMetric('hong-kong', 'accommodation').first3_mean).toFixed(1), Number(trendMetric('hong-kong', 'accommodation').last3_mean).toFixed(1), Number(trendMetric('hong-kong', 'accommodation').change_first3_to_last3_pct).toFixed(1) + '%', Number(trendMetric('hong-kong', 'accommodation').slope_per_month).toFixed(2), monthNames[trendMetric('hong-kong', 'accommodation').seasonal_peak_month]],
    ['香港-Airbnb', Number(trendMetric('hong-kong', 'airbnb').first3_mean).toFixed(1), Number(trendMetric('hong-kong', 'airbnb').last3_mean).toFixed(1), Number(trendMetric('hong-kong', 'airbnb').change_first3_to_last3_pct).toFixed(1) + '%', Number(trendMetric('hong-kong', 'airbnb').slope_per_month).toFixed(2), monthNames[trendMetric('hong-kong', 'airbnb').seasonal_peak_month]],
    ['新加坡-旅游', Number(trendMetric('singapore', 'tourism').first3_mean).toFixed(1), Number(trendMetric('singapore', 'tourism').last3_mean).toFixed(1), Number(trendMetric('singapore', 'tourism').change_first3_to_last3_pct).toFixed(1) + '%', Number(trendMetric('singapore', 'tourism').slope_per_month).toFixed(2), monthNames[trendMetric('singapore', 'tourism').seasonal_peak_month]],
    ['新加坡-住宿', Number(trendMetric('singapore', 'accommodation').first3_mean).toFixed(1), Number(trendMetric('singapore', 'accommodation').last3_mean).toFixed(1), Number(trendMetric('singapore', 'accommodation').change_first3_to_last3_pct).toFixed(1) + '%', Number(trendMetric('singapore', 'accommodation').slope_per_month).toFixed(2), monthNames[trendMetric('singapore', 'accommodation').seasonal_peak_month]],
    ['新加坡-Airbnb', Number(trendMetric('singapore', 'airbnb').first3_mean).toFixed(1), Number(trendMetric('singapore', 'airbnb').last3_mean).toFixed(1), Number(trendMetric('singapore', 'airbnb').change_first3_to_last3_pct).toFixed(1) + '%', Number(trendMetric('singapore', 'airbnb').slope_per_month).toFixed(2), monthNames[trendMetric('singapore', 'airbnb').seasonal_peak_month]],
  ],
  '表 3-2  Google Trends 独立导出序列五年趋势摘要',
  [1700, 1250, 1250, 1300, 1400, 1400]
));
bodyChildren.push(...figure(path.join(TREND_CHART, '15_trends_standardized_lines.png'), '图 3-6  香港与新加坡 Google Trends 标准化搜索兴趣趋势', figureManifest.figures[0].long_description, 530));
bodyChildren.push(...figure(path.join(TREND_CHART, '16_trends_seasonality.png'), '图 3-7  完整年份月度季节性画像', figureManifest.figures[1].long_description, 530));
bodyChildren.push(...figure(path.join(CHART, '04_hong-kong_district_price_map.png'), '图 3-8  香港十八区短租房源价格中位数空间分布（HKD）', '香港各行政区中位房价分级统计地图。', 490));
bodyChildren.push(...figure(path.join(CHART, '04_singapore_district_price_map.png'), '图 3-9  新加坡规划区短租房源价格中位数空间分布（SGD）', '新加坡各规划区中位房价分级统计地图。', 490));
bodyChildren.push(...figure(path.join(CHART, '08_host_lorenz_curve.png'), '图 3-10  两城房东房源持有量 Lorenz 集中度曲线', '香港 Gini=0.702，新加坡 Gini=0.648。', 480));
bodyChildren.push(...figure(path.join(CHART, '09_hong-kong_supply_demand.png'), '图 3-11  香港社区供需匹配四象限分布', '香港各社区供给指数 S 与需求代理指数 D 四象限图。', 490));
bodyChildren.push(...figure(path.join(CHART, '09_singapore_supply_demand.png'), '图 3-12  新加坡社区供需匹配四象限分布', '新加坡各社区供给指数 S 与需求代理指数 D 四象限图。', 490));

bodyChildren.push(h('3.6.2  Streamlit 交互式经营决策支持系统', 3));
bodyChildren.push(body('基于上述数据仓库与挖掘模型，本组采用 Streamlit 构建了面向房东决策、平台运营洞察与模型验收三类角色的交互式决策支持系统（app.py），涵盖“核心总览与决策、市场供需洞察、模型与后台管理”三大分组共八个功能页面。系统采用现代浅色商业看板设计，全面提供香港 18 区与新加坡 42 个规划区的中英对照标注、本地 GeoJSON 社区边界空间地图、孤立森林异常定价预警与可解释经营建议生成，全部八个页面均通过 AppTest 自动化回归测试。'));
bodyChildren.push(...processPair(
  path.join(CHART, '12_streamlit_dashboard.png'), '图 3-13a  Streamlit 决策系统：项目总览页面',
  path.join(CHART, '13_streamlit_supply.png'), '图 3-13b  Streamlit 决策系统：市场供给分析页面'
));
bodyChildren.push(...processPair(
  path.join(CHART, '19_streamlit_demand.png'), '图 3-14a  Streamlit 决策系统：需求关注分析页面',
  path.join(CHART, '14_streamlit_decision_result.png'), '图 3-14b  Streamlit 决策系统：经营决策中心结果'
));

// 拼接第 4～9 章 + 课程设计总结 + 参考文献
bodyChildren.push(...buildNewChapters({
  h, body, bullet, noteBox, codeBlock, figure, processPair, table, pageBreak, refItem,
  CD_CHART, mining, weka, orange, iforest, kmeans, priceModels, spatial,
}));

// =============================================================================
// 组装三节 Word 文档并写出
// =============================================================================
const pageGeom = {
  size: { width: 11906, height: 16838 },
  margin: { top: 1417, right: 1587, bottom: 1417, left: 1701 },
};

const doc = new Document({
  creator: '西南交通大学数据挖掘课程设计小组',
  title: '城市短租平台供需匹配与经营决策数据挖掘设计',
  description: '2026~2027学年第1学期数据挖掘课程设计报告',
  styles: {
    default: {
      document: {
        run: { font: BODY_FONT, size: 21, color: '000000' },
        paragraph: { spacing: { line: 340, after: 80 }, indent: { firstLine: 420 } },
      },
    },
    paragraphStyles: [
      { id: 'Normal', name: 'Normal', run: { font: BODY_FONT, size: 21 }, paragraph: { spacing: { line: 340, after: 80 } } },
      { id: 'Heading1', name: 'Heading 1', next: 'Normal', run: { font: HEAD_FONT, size: 36, bold: true, color: '000000' }, paragraph: { alignment: AlignmentType.LEFT, indent: { firstLine: 0 }, outlineLevel: 0, keepNext: true, keepLines: true, spacing: { before: 300, after: 240, line: 480 } } },
      { id: 'Heading2', name: 'Heading 2', next: 'Normal', run: { font: HEAD_FONT, size: 28, bold: true, color: '000000' }, paragraph: { alignment: AlignmentType.LEFT, indent: { firstLine: 0 }, outlineLevel: 1, keepNext: true, keepLines: true, spacing: { before: 240, after: 180, line: 400 } } },
      { id: 'Heading3', name: 'Heading 3', next: 'Normal', run: { font: HEAD_FONT, size: 24, bold: true, color: '000000' }, paragraph: { alignment: AlignmentType.LEFT, indent: { firstLine: 0 }, outlineLevel: 2, keepNext: true, keepLines: true, spacing: { before: 180, after: 140, line: 360 } } },
    ],
  },
  numbering: {
    config: [{
      reference: 'project-bullets',
      levels: [{
        level: 0,
        format: LevelFormat.BULLET,
        text: '\u2022',
        alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 680, hanging: 320, firstLine: 0 }, spacing: { line: 320, after: 60 } } },
      }],
    }],
  },
  sections: [
    // Section 1: 封面（2页，无页眉页脚）
    {
      properties: { page: pageGeom },
      children: coverChildren,
    },
    // Section 2: 摘要与目录（罗马数字页码 I, II）
    {
      properties: {
        type: SectionType.NEXT_PAGE,
        page: {
          ...pageGeom,
          pageNumbers: { start: 1, formatType: NumberFormat.UPPER_ROMAN },
        },
      },
      headers: { default: makeCourseHeader() },
      footers: {
        default: new Footer({
          children: [
            new Paragraph({
              alignment: AlignmentType.CENTER,
              indent: { firstLine: 0 },
              children: [new TextRun({ children: [PageNumber.CURRENT], size: 18, font: BODY_FONT })],
            }),
          ],
        }),
      },
      children: frontChildren,
    },
    // Section 3: 正文（阿拉伯数字页码：第 X 页，共 Y 页）
    {
      properties: {
        type: SectionType.NEXT_PAGE,
        page: {
          ...pageGeom,
          pageNumbers: { start: 1, formatType: NumberFormat.DECIMAL },
        },
      },
      headers: { default: makeCourseHeader() },
      footers: {
        default: new Footer({
          children: [
            new Paragraph({
              alignment: AlignmentType.CENTER,
              indent: { firstLine: 0 },
              children: [
                new TextRun({ text: '第 ', size: 18, font: BODY_FONT }),
                new TextRun({ children: [PageNumber.CURRENT], size: 18, font: BODY_FONT }),
                new TextRun({ text: ' 页，共 ', size: 18, font: BODY_FONT }),
                new TextRun({ children: [PageNumber.TOTAL_PAGES_IN_SECTION], size: 18, font: BODY_FONT }),
                new TextRun({ text: ' 页', size: 18, font: BODY_FONT }),
              ],
            }),
          ],
        }),
      },
      children: bodyChildren,
    },
  ],
});

Packer.toBuffer(doc).then(buf => {
  fs.mkdirSync(REPORT_DIR, { recursive: true });
  fs.writeFileSync(OUT, buf);
  console.log(`Generated final Course Design Report: ${OUT} (${(buf.length / 1024 / 1024).toFixed(2)} MB)`);
});
