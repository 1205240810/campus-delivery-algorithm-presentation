import fs from "fs";
import path from "path";

const ROOT = process.cwd();
const OUT = path.join(ROOT, "outputs", "huashu_detailed_presentation");
const COVER_SOURCE = path.join(ROOT, "ppt封面.png");
const COVER_ASSET = "ppt-cover.png";
const TAIL_SOURCE = path.join(ROOT, "ppt尾部.png");
const TAIL_ASSET = "ppt-tail.png";

const reportFiles = [
  "outputs/visual_reports/npu_npu-monday_report.json",
  "outputs/visual_reports/npu_npu-tuesday_report.json",
  "outputs/visual_reports/npu_npu-Wednesday_report.json",
  "outputs/visual_reports/cdut_cdut-monday_report.json",
  "outputs/visual_reports/cdut_cdut-tuesday_report.json",
  "outputs/visual_reports/cdut_cdut-Wednesday_report.json",
];

const comparisonFiles = [
  "outputs/comparison_reports/npu_npu-monday_compare_report.json",
  "outputs/comparison_reports/npu_npu-tuesday_compare_report.json",
  "outputs/comparison_reports/npu_npu-Wednesday_compare_report.json",
  "outputs/comparison_reports/cdut_cdut-monday_compare_report.json",
  "outputs/comparison_reports/cdut_cdut-tuesday_compare_report.json",
  "outputs/comparison_reports/cdut_cdut-Wednesday_compare_report.json",
];

function readJson(file) {
  return JSON.parse(fs.readFileSync(path.join(ROOT, file), "utf8"));
}

function label(file) {
  return file
    .replace(".txt", "")
    .replace("npu-", "NPU ")
    .replace("cdut-", "CDUT ")
    .replace("monday", "Mon")
    .replace("tuesday", "Tue")
    .replace("Wednesday", "Wed");
}

function fmt(value, digits = 0) {
  return Number(value).toFixed(digits);
}

const reports = reportFiles.map((file) => {
  const data = readJson(file);
  const s = data.summary;
  return {
    campus: s.campus,
    file: s.orders_file,
    name: label(s.orders_file),
    orders: s.order_count,
    offline: s.minimum_couriers,
    assignments: s.assignment_count,
    avgBatch: s.order_count / s.assignment_count,
    peakWindow: `${data.peak_window.start_hhmm}-${data.peak_window.end_hhmm}`,
    peakOrders: data.peak_window.order_count,
    fullIntervals: s.full_utilization_interval_count,
    maxBatch: s.max_batch_size,
    pool: s.candidate_pool_size,
    seed: s.seed_limit,
  };
});

const comparisons = comparisonFiles.map((file) => {
  const s = readJson(file).summary;
  return {
    campus: s.campus,
    file: s.orders_file,
    name: label(s.orders_file),
    orders: s.order_count,
    offline: s.offline_couriers,
    online: s.online_couriers,
    delta: s.delta,
  };
});

const totalOrders = reports.reduce((acc, row) => acc + row.orders, 0);
const totalAssignments = reports.reduce((acc, row) => acc + row.assignments, 0);
const maxOffline = Math.max(...reports.map((row) => row.offline));
const maxPeak = Math.max(...reports.map((row) => row.peakOrders));
const maxOnline = Math.max(...comparisons.map((row) => row.online));
const maxDelta = Math.max(...comparisons.map((row) => row.delta));
const avgDelta = comparisons.reduce((acc, row) => acc + row.delta, 0) / comparisons.length;
const maxDeltaRow = comparisons.reduce((best, row) => (row.delta > best.delta ? row : best), comparisons[0]);

const npuMonday = readJson("outputs/visual_reports/npu_npu-monday_report.json");
const exampleAssignment = npuMonday.assignments
  .filter((item) => item.order_ids.length >= 3)
  .sort((a, b) => a.slack_minute - b.slack_minute)[0];

function resultTable() {
  return reports
    .map((r) => {
      const cls = r.campus === "npu" ? "metric-blue" : "metric-green";
      const slug = `${r.campus}_${r.file.replace(".txt", "")}_report.html`;
      return `
        <tr>
          <td><strong>${r.name}</strong></td>
          <td>${r.orders}</td>
          <td>${r.assignments}</td>
          <td>${fmt(r.avgBatch, 2)}</td>
          <td class="${cls}">${r.offline}</td>
          <td>${r.peakOrders}</td>
          <td><a class="inline-link" href="frontends/offline/${slug}" target="_blank">打开</a></td>
        </tr>`;
    })
    .join("");
}

function compareTable() {
  return comparisons
    .map((r) => {
      const slug = `${r.campus}_${r.file.replace(".txt", "")}_compare_report.html`;
      return `
        <tr>
          <td><strong>${r.name}</strong></td>
          <td>${r.offline}</td>
          <td>${r.online}</td>
          <td class="${r.delta === 0 ? "metric-green" : "metric-orange"}">+${r.delta}</td>
          <td><a class="inline-link" href="frontends/compare/${slug}" target="_blank">对比页</a></td>
        </tr>`;
    })
    .join("");
}

function bars(rows, key, max, unit = "") {
  return rows
    .map((r) => {
      const cls = r.campus === "npu" ? "blue" : "green";
      const width = Math.max(8, Math.round((r[key] / max) * 100));
      return `
        <div class="bar-row">
          <span>${r.name}</span>
          <div class="bar-track"><i class="${cls}" style="width:${width}%"></i></div>
          <b>${r[key]}${unit}</b>
        </div>`;
    })
    .join("");
}

function cardGrid(items, cls = "") {
  return `<div class="card-grid ${cls}">${items
    .map(
      ([title, body, mark = ""]) => `
        <div class="info-card">
          ${mark ? `<span class="card-mark">${mark}</span>` : ""}
          <h3>${title}</h3>
          <p>${body}</p>
        </div>`
    )
    .join("")}</div>`;
}

function bullets(items) {
  return `<ul class="clean-list">${items.map((item) => `<li>${item}</li>`).join("")}</ul>`;
}

const notes = [];
const slides = [];

function slide(section, title, body, note, attrs = "") {
  const id = slides.length + 1;
  slides.push(`
    <section class="slide" data-section="${section}" ${attrs}>
      <div class="chrome">
        <span>${section}</span>
        <b>校园外卖配送系统最小配送人员问题</b>
      </div>
      <div class="slide-body">
        <h1>${title}</h1>
        ${body}
      </div>
      <div class="page-no">${String(id).padStart(2, "0")} / __TOTAL__</div>
    </section>`);
  notes.push(note);
}

function divider(section, title, subtitle, note) {
  slide(
    section,
    title,
    `<p class="divider-subtitle">${subtitle}</p><div class="divider-line"></div>`,
    note,
    `data-divider="true"`
  );
}

slide(
  "Final Deck",
  "",
  `
    <img class="cover-image" src="${COVER_ASSET}" alt="算法设计与分析报告封面">
  `,
  "首页使用已生成的 PPT 封面图，作为正式汇报的视觉开场。",
  `data-cover-image="true"`
);

slide(
  "目录",
  "汇报目录",
  `
    <div class="toc-grid">
      ${[
        ["01", "问题与数据", "原问题、约束、前期准备", "01 · 问题与数据"],
        ["02", "建图与建模", "校园图、最短路、时间窗", "02 · 建图与建模"],
        ["03", "离线算法", "给定人数验证、seed 池、发车门槛", "03 · 离线算法"],
        ["04", "在线策略", "实时可见订单与滚动等待", "04 · 在线策略"],
        ["05", "复杂度分析", "符号定义、局部枚举、总复杂度", "05 · 复杂度分析"],
        ["06", "结果与展示", "人数结果、前端跳转、高峰案例", "06 · 结果与展示"],
      ]
        .map(
          ([idx, name, desc, sectionName]) => `
            <button class="toc-card" data-section-go="${sectionName}">
              <span>${idx}</span>
              <b>${name}</b>
              <em>${desc}</em>
            </button>`
        )
        .join("")}
    </div>
  `,
  "这一页是目录。HTML 版里目录卡片可点击跳转，现场讲解也能清楚看出内容结构。"
);

divider("01 · 问题与数据", "从业务问题到可计算输入", "先说明题目真正困难在哪里，再交代数据和预处理链路。", "进入第一部分：问题、约束和数据准备。");

slide(
  "01 · 问题与数据",
  "原问题不是送餐路径，而是带时间窗的资源调度",
  `
    ${cardGrid(
      [
        ["业务背景", "校外骑手不能进校，外卖集中到校门，由校内配送员送到宿舍楼。", "A"],
        ["硬性时限", "每单从到达校门开始，必须在 10 分钟内送达。", "B"],
        ["资源限制", "配送员单次最多携带 5kg，送完后必须回校门才能继续。", "C"],
        ["优化目标", "在所有订单准时送达的前提下，求全天最少配送员人数。", "D"],
      ],
      "four"
    )}
    <div class="claim-band">核心矛盾：等待可能带来拼单收益，但也会压缩时间窗并推迟回场。</div>
  `,
  "这一页把题目从生活语言翻译为调度问题。重点说清楚：最难的不是算距离，而是决定什么时候等、什么时候发车、带哪些单。"
);

slide(
  "01 · 问题与数据",
  "固定参数统一成算法约束",
  `
    <div class="param-board">
      <div><b>250 m/min</b><span>配送速度</span><p>由 15 km/h 转换，用于距离到时间的换算。</p></div>
      <div><b>10 min</b><span>送达时限</span><p>deadline = arrival + 10。</p></div>
      <div><b>5 kg</b><span>载重上限</span><p>限制单批订单数量，使小规模枚举可行。</p></div>
      <div><b>1 min</b><span>服务时间</span><p>每送达一单加上下楼固定耗时。</p></div>
    </div>
    <p class="support-copy">所有订单时间被转换为分钟数，所有路径距离统一为米，后续批次评估直接计算送达时刻和回场时刻。</p>
  `,
  "这一页交代参数。把所有业务规则转成固定数值后，才能进入建模和算法。"
);

slide(
  "01 · 问题与数据",
  "前期准备：从原始订单到展示数据",
  `
    <div class="pipeline">
      <div><span>1</span><b>读取订单文件</b><p>解析订单编号、到达时间、重量、目标宿舍楼。</p></div>
      <div><span>2</span><b>统一数据结构</b><p>转换为 Order 对象，并生成 deadline_minute。</p></div>
      <div><span>3</span><b>建立校园图</b><p>校门、宿舍、路口作为节点，道路距离作为边权。</p></div>
      <div><span>4</span><b>运行离线/在线求解</b><p>输出 assignment、decision、utilization 等结构化 JSON。</p></div>
      <div><span>5</span><b>生成前端展示</b><p>离线、在线、对比三类可视化页面均可点击查看。</p></div>
    </div>
  `,
  "这页回应前期准备要求。强调我们有完整数据流水线，最终前端展示不是手工拼出来的，而是由求解结果 JSON 驱动。"
);

slide(
  "01 · 问题与数据",
  "实验数据规模与高峰特征",
  `
    <div class="two-panel">
      <div class="panel">
        <h2>订单规模</h2>
        <table class="compact-table">
          <thead><tr><th>数据集</th><th>订单数</th><th>峰值压力</th><th>最少人数</th></tr></thead>
          <tbody>${reports
            .map(
              (r) => `<tr><td>${r.name}</td><td>${r.orders}</td><td>${r.peakOrders} 单 / 10 分钟</td><td>${r.offline}</td></tr>`
            )
            .join("")}</tbody>
        </table>
      </div>
      <div class="panel">
        <h2>峰值压力</h2>
        <div class="bar-stack">${bars(reports, "peakOrders", maxPeak, " 单")}</div>
      </div>
    </div>
  `,
  "这一页只保留订单规模和峰值压力，不逐日展示唯一高峰时段，避免把高峰位置误读成三天完全相同的调度过程。"
);

divider("02 · 建图与建模", "让路径、订单和批次都可计算", "把校园地图和订单时限转化为图论模型与时间窗模型。", "进入第二部分：建图和数学建模。");

slide(
  "02 · 建图与建模",
  "校园地图抽象为带权无向图",
  `
    <div class="two-panel">
      <div class="map-card">
        <h2>道路网络建模</h2>
        ${bullets([
          "节点表示校门、宿舍楼、道路转折点和必要连接点。",
          "边表示校园内可通行道路。",
          "边权表示两点之间的道路长度，单位为米。",
          "右侧只是局部示意，不按完整地图节点数量绘制。",
          "完整路径计算以后端建图数据为准。",
        ])}
      </div>
      <div class="network-figure">
        <svg viewBox="0 0 620 520">
          <line x1="96" y1="260" x2="260" y2="160" />
          <line x1="96" y1="260" x2="260" y2="360" />
          <line x1="260" y1="160" x2="470" y2="120" />
          <line x1="260" y1="160" x2="470" y2="250" />
          <line x1="260" y1="360" x2="470" y2="420" />
          <line x1="260" y1="360" x2="470" y2="250" />
          <circle cx="96" cy="260" r="48" class="gate-node" />
          <circle cx="260" cy="160" r="34" />
          <circle cx="260" cy="360" r="34" />
          <circle cx="470" cy="120" r="38" />
          <circle cx="470" cy="250" r="38" />
          <circle cx="470" cy="420" r="38" />
          <text x="96" y="268">校门</text>
          <text x="260" y="168">路口</text>
          <text x="260" y="368">路口</text>
          <text x="470" y="128">宿舍</text>
          <text x="470" y="258">宿舍</text>
          <text x="470" y="428">宿舍</text>
        </svg>
      </div>
    </div>
  `,
  "这里说明建图不是装饰，而是后续所有路径耗时计算的基础。右图只作为局部示意，避免和完整地图节点数混淆。"
);

slide(
  "02 · 建图与建模",
  "Dijkstra 预处理最短路",
  `
    <div class="formula-card">Dijkstra(source): O((V + E) log V)</div>
    <div class="two-panel">
      ${cardGrid([
        ["距离表", "校门到宿舍、宿舍到宿舍的最短距离被预处理保存。"],
        ["路径表", "最短路径的节点序列会用于前端绘制实际路线。"],
        ["时间换算", "travel_time = shortest_distance / 250。"],
        ["复用优势", "批次评估阶段只需查表，不再重复考虑路径怎么走。"],
      ])}
      <div class="callout">
        <h2>为什么重要</h2>
        <p>路径层做准确之后，调度层才能专心处理“哪些订单一起送、什么时候发车、人员何时回场”。</p>
      </div>
    </div>
  `,
  "这页强调分层思想：路径问题交给图算法，批次和调度问题在最短路结果上继续计算。"
);

slide(
  "02 · 建图与建模",
  "订单对象与时间窗",
  `
    <div class="math-layout">
      <div class="formula-card">oᵢ = (idᵢ, rᵢ, wᵢ, vᵢ)<br>dᵢ = rᵢ + 10</div>
      <div class="math-note">
        ${cardGrid([
          ["rᵢ", "订单到达校门的分钟数。"],
          ["wᵢ", "订单重量，用于载重约束。"],
          ["vᵢ", "目标宿舍楼，用于路径计算。"],
          ["dᵢ", "最晚送达时间，形成时间窗约束。"],
        ])}
      </div>
    </div>
  `,
  "这一页定义订单。后面批次可行性公式都基于 r、d、w、v 这几个变量。"
);

slide(
  "02 · 建图与建模",
  "批次可行性：从经验判断到安全出发区间",
  `
    <div class="formula-card">max(rᵢ) ≤ t ≤ min(dᵢ - cᵢ)</div>
    <div class="timeline">
      <i style="left:12%"><b>r₁</b><span>订单陆续到达</span></i>
      <i style="left:31%"><b>max(rᵢ)</b><span>最早可出发</span></i>
      <i style="left:70%"><b>min(dᵢ-cᵢ)</b><span>最晚安全出发</span></i>
      <i style="left:88%"><b>dᵢ</b><span>送达截止</span></i>
    </div>
    ${bullets([
      "给定一个订单组合和访问顺序，计算第 i 单从出发到送达的累计耗时 cᵢ。",
      "所有订单出发前必须已经到达，因此 t ≥ max(rᵢ)。",
      "每单都必须在截止时间前送达，因此 t + cᵢ ≤ dᵢ。",
      "若这个区间非空，则该顺序可执行；否则该顺序不可执行。",
    ])}
  `,
  "这一页是建模关键。要讲清楚最晚安全出发时刻是后面等待策略和紧急程度判断的基础。"
);

divider("03 · 离线算法", "已知全天订单时，求最少可行人数", "主模型：先精确判断单趟配送，再在全天时间轴上验证给定人数是否足够。", "进入第三部分：离线算法，这是最终结果的主要来源。");

slide(
  "03 · 离线算法",
  "离线方案的四步结构",
  `
    <div class="architecture">
      <div><span>1</span><b>地图预处理</b><p>把校园道路转成可查表的最短路距离和路径。</p></div>
      <div><span>2</span><b>单趟判断</b><p>判断一组订单是否满足载重、送达顺序、准时送达和回场约束。</p></div>
      <div><span>3</span><b>全天模拟</b><p>给定配送员人数，在订单到达、人员回场等关键事件点重新决策。</p></div>
      <div><span>4</span><b>人数搜索</b><p>不断试更少或更多的人，找到能完成全天订单的最少人数。</p></div>
    </div>
    <div class="claim-band">小问题精确，大问题用事件驱动启发式搜索高质量可行解。</div>
  `,
  "这页是离线算法总览，尽量用中文表达，不把代码类名直接放进汇报正文。"
);

slide(
  "03 · 离线算法",
  "先把“一趟配送”算准",
  `
    <div class="flow-grid">
      <div><b>选一小组订单</b><p>一趟最多考虑 4 单，因为 5kg 载重和 10 分钟时限会自然限制批次大小。</p></div>
      <div><b>先查重量</b><p>总重量超过 5kg 的组合直接排除，不进入路径计算。</p></div>
      <div><b>试送达顺序</b><p>对剩余组合尝试不同宿舍访问顺序，找出能准时送达的路线。</p></div>
      <div><b>算安全出发段</b><p>得到“最早能出发”和“最晚必须出发”的时间段。</p></div>
      <div><b>保留好路线</b><p>既保留更早回场的路线，也保留时间余量更大的路线，供调度层选择。</p></div>
    </div>
    <p class="support-copy">这一层只回答一个问题：这几单能不能由同一个配送员一次送完；至于什么时候派、派谁去，由后面的全天模拟负责。</p>
  `,
  "先解释批次层。这里尽量用中文说明，不强调 Pareto 术语，重点是每个候选批次都先经过严格可行性检查。"
);

slide(
  "03 · 离线算法",
  "人数验证：给定人数，模拟一整天",
  `
    <table class="wide-table plain">
      <thead><tr><th>系统里维护什么</th><th>直观含义</th><th>为什么需要</th></tr></thead>
      <tbody>
        <tr><td>当前时间</td><td>模拟已经推进到几点</td><td>判断订单是否到达、是否还能继续等。</td></tr>
        <tr><td>还没到的订单</td><td>后面才会出现在校门的订单</td><td>离线算法可以用它做短前瞻。</td></tr>
        <tr><td>已到但未送订单</td><td>此刻堆在校门、等待安排的订单</td><td>候选批次只从这里和短前瞻可见订单中生成。</td></tr>
        <tr><td>空闲配送员</td><td>已经在校门、能立刻出发的人</td><td>决定当前能不能发车。</td></tr>
        <tr><td>在路上的配送员</td><td>每个人预计几点回到校门</td><td>若最早回场也赶不上急单，说明当前人数不够。</td></tr>
        <tr><td>已派出批次</td><td>每次出发、回场、送哪些单</td><td>最终用于结果表和前端可视化。</td></tr>
      </tbody>
    </table>
  `,
  "这页保留人数验证的状态设计，但换成直观中文。核心是说明它不是黑盒，而是在模拟系统里的订单和人员。"
);

slide(
  "03 · 离线算法",
  "人数验证只在关键事件点做决策",
  `
    <div class="two-panel">
      <div class="panel">
        <h2>为什么不逐分钟模拟</h2>
        ${bullets([
          "两个订单到达之间，如果没有配送员回场，系统状态其实没有变化。",
          "固定每分钟扫一遍会产生大量无意义判断。",
          "真正需要重新计算的时刻，是订单池或可用配送员发生变化的时候。"
        ])}
      </div>
      <div class="panel">
        <h2>三个关键事件</h2>
        ${bullets([
          "新订单到达：校门等待池变大，可能出现更好的拼单。",
          "配送员回场：可用人手增加，可以重新派车。",
          "订单快到最晚出发时刻：不能再为了拼单继续拖延。"
        ])}
      </div>
    </div>
    <div class="claim-band">全天模拟的节奏是“有变化才重算”，这样既贴近调度逻辑，也让运行更快。</div>
  `,
  "这页说明事件驱动，避免变量名堆砌。"
);

slide(
  "03 · 离线算法",
  "核心机制：seed 池 + 标准池如何组批",
  `
    <div class="pool-merge">
      <div><b>给定候选订单池</b><span>每次决策先确定当前可用于组批的一批订单，后续只在这个小池子里搜索。</span></div>
      <div><b>先选 seed 池</b><span>按单独配送的最晚安全出发时间排序，默认取 4 个最高风险订单。</span></div>
      <div><b>再选标准池</b><span>从 seed 之外取 8 个次紧急订单，作为本轮所有 seed 共用的基础伙伴。</span></div>
      <div><b>围绕 seed 组批</b><span>每次固定一个 seed，从标准池和扩展伙伴里选 0-3 单，枚举可行送达顺序。</span></div>
    </div>
    <div class="claim-band">这是整套方案的核心组批器：离线前瞻、发车判断、人数验证，都是反复调用它来产生候选批次。</div>
  `,
  "这一页先介绍核心机制 seed 池 + 标准池：后面的前瞻和发车判断都只是围绕它调用。"
);

slide(
  "03 · 离线算法",
  "哪些订单会成为 seed",
  `
    <div class="two-panel">
      <div class="panel">
        <h2>seed 的判定逻辑</h2>
        ${bullets([
          "先计算每个订单“如果单独送，最晚几点必须从校门出发”。",
          "最晚出发时间越早，说明这个订单越不能继续拖。",
          "若最晚出发时间相同，再看订单截止时间、到达时间和订单编号，保证排序稳定。",
          "默认每轮取前 4 个高风险订单作为 seed；兜底重试时才扩到更多。"
        ])}
      </div>
      <div class="panel">
        <h2>为什么不是只看一个最急单</h2>
        ${bullets([
          "高峰期可能同时有多单接近最晚出发时刻。",
          "只围绕一个最急单，会让第二、第三急的订单被普通拼单带偏。",
          "多个 seed 并行扩展，可以同时保护多个风险点。",
          "每个批次都包含 seed，保证局部搜索始终围绕准时风险展开。"
        ])}
      </div>
    </div>
  `,
  "这一页解释 seed 的进入标准：不是人为指定，而是由单独配送的最晚安全出发时间决定。"
);

slide(
  "03 · 离线算法",
  "标准池订单如何匹配当前 seed",
  `
    <div class="two-panel">
      <div class="panel">
        <h2>伙伴池从哪里来</h2>
        ${bullets([
          "标准池里的 8 个次紧急订单是第一来源。",
          "在离线前瞻里，未来真实到达的新单会先进入待送池，再参与 seed 和标准池重选。",
          "如果局面困难，再补一部分同样紧急的订单，用来保护多个风险点。",
          "再补离 seed 目的地更近的订单，提高顺路拼单机会。",
          "最后按匹配得分补充最契合 seed 的订单。"
        ])}
      </div>
      <div class="panel">
        <h2>匹配得分看什么</h2>
        <div class="weight-list">
          <div><b>45%</b><span>空间顺路</span><p>两单一起送能比各自单独送少走多少路。</p></div>
          <div><b>25%</b><span>时间窗接近</span><p>两单允许出发的安全区间是否重叠。</p></div>
          <div><b>20%</b><span>自身紧急</span><p>普通订单本身是不是也快到最晚出发点。</p></div>
          <div><b>10%</b><span>重量合适</span><p>和 seed 合起来是否接近但不超过 5kg。</p></div>
        </div>
      </div>
    </div>
    <div class="claim-band">匹配权重里空间顺路占比最高，其次是时间窗；载重只做辅助，因为超过 5kg 会在枚举前直接淘汰。</div>
  `,
  "这一页把标准池订单如何契合 seed 讲清楚，并补充未来订单进入候选池的入口。"
);

slide(
  "03 · 离线算法",
  "什么时候扩池：本轮组批与失败重试",
  `
    <div class="two-panel">
      <div class="panel">
        <h2>第一层：每个 seed 的伙伴池</h2>
        ${bullets([
          "先取 8 个次紧急订单，作为所有 seed 共用的标准池。",
          "如果待送订单超过标准池，就围绕当前 seed 补充三类伙伴：同样紧急、目的地近、匹配分高。",
          "补充后会重新排序，只留下最契合当前 seed 的订单。",
          "常规组批最多从 8 个看到 12 个，避免漏掉标准池外更顺路的订单。"
        ])}
      </div>
      <div class="panel">
        <h2>第二层：验证失败后的扩大搜索</h2>
        ${bullets([
          "如果默认参数验证失败，不能立刻认为这个人数不可行。",
          "系统会再放宽一次：标准池从 8 扩到 12，seed 数量从 4 扩到 6。",
          "无论哪一层扩池，每个 seed 最多只保留 14 个伙伴，防止变成全量暴力枚举。",
          "因此扩池分两种：本轮组批为了找更合适的伙伴，失败重试为了降低误判不可行的风险。"
        ])}
      </div>
    </div>
    <div class="claim-band">一句话：订单多时会先给当前 seed 扩伙伴池；整个人数验证失败时，才扩大 seed 数量和标准池规模。</div>
  `,
  "这一页解释扩池触发条件：本轮 seed 组批会常规扩伙伴池，人数验证失败后才扩大整体搜索。"
);

slide(
  "03 · 离线算法",
  "如何枚举候选批次",
  `
    <div class="process-ladder">
      <div><b>固定一个 seed</b><p>本轮先选择一个高风险订单，后续组合都必须包含它。</p></div>
      <div><b>从伙伴池补单</b><p>从 seed 的伙伴池里再选 0、1、2、3 个普通订单。</p></div>
      <div><b>先查重量</b><p>总重量超过 5kg 的组合立即丢弃，不再试路线。</p></div>
      <div><b>枚举送达顺序</b><p>对剩下组合尝试不同宿舍访问顺序，检查每单能否准时。</p></div>
      <div><b>合并候选</b><p>多个 seed 生成的可行批次去重后，交给发车评分统一选择。</p></div>
    </div>
    <div class="claim-band">枚举不是“所有订单随便拼”，而是“每个 seed 带着自己的伙伴池做小范围精确搜索”。</div>
  `,
  "这一页说明具体枚举流程，给后面的复杂度公式做铺垫。"
);

slide(
  "03 · 离线算法",
  "离线前瞻如何调用核心机制",
  `
    <div class="two-panel">
      <div class="panel">
        <h2>不是全量搜索</h2>
        ${bullets([
          "先用当前已到订单跑一次核心组批器，得到“现在发车”的具体批次。",
          "离线只看未来 3 分钟内真实会到达的新单时刻。",
          "每个未来时刻只重跑一次受限的 seed + 标准池，不展开全天等待决策树。",
          "因此复杂度增加的是少量试算次数，不是指数级全局搜索。"
        ])}
      </div>
      <div class="panel">
        <h2>前瞻在哪里生效</h2>
        ${bullets([
          "未来新单不是给当前批次额外加分，而是先进入新的候选订单池。",
          "候选池变了，seed 池、标准池、伙伴池都会重新选择。",
          "未来新单可能成为 seed，也可能成为某个 seed 的标准池伙伴。",
          "最后比较的是“现在发车批次”和“未来重组批次”两个具体方案。"
        ])}
      </div>
    </div>
    <div class="claim-band">一句话：离线前瞻不是主算法，它只是利用已知订单表，在少量真实未来时刻再次调用核心组批器。</div>
  `,
  "这一页把离线前瞻放回核心机制之后：前瞻只是少量真实未来时刻上的重复调用。"
);

slide(
  "03 · 离线算法",
  "当前批次和未来批次如何比较",
  `
    <div class="two-panel">
      <div class="panel">
        <h2>先过资格线</h2>
        ${bullets([
          "比较对象都是具体批次，不是单个订单，也不是抽象的分数奖励。",
          "未来批次必须仍然满足不超过 5kg、10 分钟送达和回场可行性。",
          "未来批次覆盖的当前已到订单不能更少，不能为了新单牺牲老单。",
          "通过资格线后，才比较当前批次分和未来批次分；提升至少 0.18 才允许等。"
        ])}
      </div>
      <div class="panel">
        <h2>发车倾向来自哪里</h2>
        <div class="weight-list">
          <div><b>42%</b><span>急单压力</span><p>最急订单离最晚出发点越近，越倾向发车。</p></div>
          <div><b>24%</b><span>批次饱满</span><p>能多带一单会加分，但不是必须凑满。</p></div>
          <div><b>22%</b><span>校门积压</span><p>等待订单相对空闲人手越多，越倾向发车。</p></div>
          <div><b>12%</b><span>试算无改进</span><p>未来重组批次没有明显更好时，越倾向发车。</p></div>
        </div>
      </div>
    </div>
    <div class="thresholds">
      <span>安全余量 ≤ 1.5 分钟：直接发车</span>
      <span>压力评分 ≥ 0.62：直接发车</span>
      <span>未来改进 ≥ 0.18：才考虑等待</span>
    </div>
  `,
  "这一页解释当前批次和未来批次如何量化比较，并保留发车权重和关键阈值。"
);

slide(
  "03 · 离线算法",
  "人数搜索：用全天模拟做二分验证",
  `
    <div class="two-panel">
      <div class="formula-card">当前人数能完成 → 试更少的人<br>当前人数不能完成 → 增加人数</div>
      <div class="panel">
        <h2>为什么可以二分</h2>
        <p class="support-copy narrow">如果 k 个配送员能完成任务，那么多一个配送员也一定不会更差。因此最少人数可以通过“不断试中间值”的方式搜索。</p>
      </div>
    </div>
    <div class="strategy-strip">
      <div><b>主策略</b><span>seed 池 + 标准池 + 3 分钟前瞻。</span></div>
      <div><b>扩大搜索</b><span>如果失败，就扩大候选池和 seed 数量再试。</span></div>
      <div><b>紧急保护</b><span>对快触线订单启用救援批次，避免局部选择失误。</span></div>
      <div><b>结果兜底</b><span>用备用调度策略验证，降低误判“不可行”的风险。</span></div>
    </div>
  `,
  "人数搜索页保留，但去掉专业变量名。"
);

divider("04 · 在线策略", "未来订单未知时的实时调度", "在线策略不偷看未来订单，只能在当前可见信息下做滚动决策。", "进入第四部分：在线策略。");

slide(
  "04 · 在线策略",
  "在线调度的核心差异：看不见未来",
  `
    <div class="two-panel">
      ${cardGrid([
        ["当前能看到什么", "已经到达校门、正在等待配送的订单，以及哪些配送员在校门空闲。"],
        ["不可见信息", "未来几分钟是否会来新单、来几单、去哪里，都未知。"],
        ["主要矛盾", "立即出发更安全；等待可能拼单，但会推迟回场。"],
        ["策略定位", "不是替代离线结果，而是模拟真实系统执行成本。"],
      ])}
      <div class="callout">
        <h2>在线意义</h2>
        <p>离线结果回答“已知历史数据时能做到多好”；在线结果回答“真实执行中未知未来会多用多少人”。</p>
      </div>
    </div>
  `,
  "这页把在线和离线的区别先讲清楚。在线策略不能用未来订单，所以更保守。"
);

slide(
  "04 · 在线策略",
  "在线策略：先保证不超时，再考虑等一等",
  `
    <div class="decision-board">
      <div><b>急单优先</b><p>有订单已经接近最晚出发时间时，不再等待，直接派出当前可行批次。</p></div>
      <div><b>积压优先</b><p>校门等待订单明显多于空闲配送员时，先发一批，避免后面越来越堵。</p></div>
      <div><b>满批优先</b><p>当前批次已经凑到 4 单时，继续等的收益很低，直接出发。</p></div>
      <div><b>适当等待</b><p>如果订单还安全、批次还不满，就短暂等待新单，提高拼单率。</p></div>
      <div><b>复核再判</b><p>等待不是无限等；到达复核时刻、新订单到达或配送员回场，都重新判断。</p></div>
    </div>
    <div class="claim-band">在线版没有未来订单信息，所以等待更保守：安全余量的一半，且单次最多等 3 分钟。</div>
  `,
  "在线策略改成中文策略描述，少放参数名。"
);

slide(
  "04 · 在线策略",
  "在线：哪些情况直接走",
  `
    <div class="process-ladder">
      <div><b>快超时</b><p>有订单只剩约 1 分钟安全余量，直接走。</p></div>
      <div><b>已经排队</b><p>等待订单数比空闲配送员明显更多，直接走。</p></div>
      <div><b>已经够满</b><p>一趟已经 4 单，直接走。</p></div>
      <div><b>等也危险</b><p>继续等会把安全余量压得太低，直接走。</p></div>
      <div><b>到点复核</b><p>如果之前选择等待，到了复核时刻就按当前最优批次发车。</p></div>
    </div>
    <div class="claim-band">一句话：在线调度宁可少拼一点，也不能把订单拖到时间窗边缘。</div>
  `,
  "在线直接走的条件用中文说清楚。"
);

slide(
  "04 · 在线策略",
  "在线：哪些情况可以等",
  `
    <div class="two-panel">
      <div class="panel">
        <h2>可以等的情况</h2>
        ${bullets([
          "当前没有急单逼近最晚出发时间。",
          "当前批次还没凑满，等待有机会提升拼单率。",
          "校门订单没有明显积压。",
          "即使等一小段时间，所有可见订单仍然保有安全余量。"
        ])}
      </div>
      <div class="panel">
        <h2>等多久</h2>
        ${bullets([
          "最多只等安全余量的一半，避免把时间窗用满。",
          "单次等待不超过 3 分钟。",
          "新订单到达、配送员回场、或到达复核时间，就立即重新判断。",
          "如果复核后仍然不适合等，就直接派出当前最好批次。"
        ])}
      </div>
    </div>
  `,
  "在线等待页减少变量名，明确说明什么情况下适当等。"
);

slide(
  "04 · 在线策略",
  "离线与在线策略对照",
  `
    <table class="wide-table compare">
      <thead><tr><th>维度</th><th>离线策略</th><th>在线策略</th></tr></thead>
      <tbody>
        <tr><td>能看到的信息</td><td>知道全天订单，可以判断未来几分钟是否值得等。</td><td>只知道当前已经到达校门的订单。</td></tr>
        <tr><td>等待方式</td><td>已知未来订单表，所以只在短前瞻试算明确改进时等待。</td><td>不知道未来订单，只做很短的保守等待，并且随时复核。</td></tr>
        <tr><td>发车原则</td><td>急单、满批、压力大、离线试算无改进时直接发。</td><td>急单、积压、满批、安全余量过小时直接发。</td></tr>
        <tr><td>结果用途</td><td>作为本题最终最少人数结果。</td><td>衡量真实执行时因为看不见未来会多用多少人。</td></tr>
      </tbody>
    </table>
  `,
  "这页是答辩时的口径页。不要把在线和离线混成一个算法，两者回答的问题不同。"
);

divider("05 · 复杂度分析", "为什么这个算法能跑得动", "关键不是全量搜索，而是用候选池限制组合爆炸。", "进入第五部分：复杂度。");

slide(
  "05 · 复杂度分析",
  "复杂度里每个符号是什么意思",
  `
    <table class="wide-table symbol-table">
      <thead><tr><th>符号</th><th>含义</th><th>在复杂度里起什么作用</th></tr></thead>
      <tbody>
        <tr><td>V、E</td><td>校园图的节点数和道路边数。</td><td>决定一次最短路计算的开销。</td></tr>
        <tr><td>R</td><td>需要预处理最短路的关键地点数量，如校门和宿舍楼。</td><td>需要跑多少次最短路。</td></tr>
        <tr><td>N</td><td>全天订单数。</td><td>决定外层人数搜索上界。</td></tr>
        <tr><td>M</td><td>一天中需要重新决策的事件数量。</td><td>决定全天模拟要循环多少轮。</td></tr>
        <tr><td>p</td><td>标准池大小，默认看 8 个次紧急订单。</td><td>控制每个 seed 周围先从多大的订单池里找伙伴。</td></tr>
        <tr><td>s</td><td>seed 池大小，默认 4 个高风险订单。</td><td>决定每轮围绕多少个急单分别扩展。</td></tr>
        <tr><td>p′</td><td>读作 p-prime，表示每个 seed 的伙伴池大小；默认最多 12，兜底最多 14。</td><td>决定单个 seed 周围要枚举多少候选组合。</td></tr>
        <tr><td>b</td><td>一趟最多带几单，默认 4。</td><td>组合和排列的阶数，影响最大。</td></tr>
      </tbody>
    </table>
  `,
  "复杂度第一步先解释符号，尤其是 p、s、p'、b 分别控制什么。"
);

slide(
  "05 · 复杂度分析",
  "复杂度来源一：地图最短路",
  `
    <div class="formula-layout">
      <div class="formula-card pretty">
        <span>单次 Dijkstra</span>
        <b>O((V + E) log V)</b>
      </div>
      <div class="formula-card pretty">
        <span>预处理所有关键点</span>
        <b>O(R · (V + E) log V)</b>
      </div>
      <div class="panel">
        <h2>这部分为什么存在</h2>
        ${bullets([
          "每次判断一个批次是否可行，都要知道校门到宿舍、宿舍到宿舍、宿舍回校门的最短路。",
          "如果每次派单时临时算，会重复很多次。",
          "所以先把关键点之间的最短路算好，后面直接查表。"
        ])}
      </div>
    </div>
  `,
  "复杂度来源第一部分：地图预处理。"
);

slide(
  "05 · 复杂度分析",
  "一次决策的局部枚举复杂度",
  `
    <div class="formula-layout">
      <div class="formula-card pretty wide math-pretty">
        <span>单次事件决策的主要枚举量</span>
        <b>s × ∑<sub>i=0</sub><sup>b−1</sup> C(p′−1, i) × (i+1)!</b>
      </div>
      <div class="formula-explain">
        <div><b>s</b><span>一轮看多少个 seed。默认 4 个，兜底最多 6 个。</span></div>
        <div><b>p′−1</b><span>伙伴池里除 seed 以外的普通订单数量。</span></div>
        <div><b>C(p′−1, i)</b><span>从普通订单里挑 i 个和 seed 拼在一起，只表示“挑哪些”，不考虑顺序。</span></div>
        <div><b>(i+1)!</b><span>挑完后这一趟共有 i+1 单，需要尝试这些订单的不同送达顺序。</span></div>
      </div>
    </div>
    <div class="claim-band">直观理解：先围绕每个 seed 选伙伴，再试配送顺序；真正容易爆炸的是单趟订单数 b，所以 b=4 是最关键的规模控制。</div>
  `,
  "这一页把组合数 C 和阶乘的意义讲清楚：C 是选哪些普通订单，阶乘是试这些订单的送达顺序。"
);

slide(
  "05 · 复杂度分析",
  "从一次人数验证到总复杂度",
  `
    <div class="formula-layout">
      <div class="formula-card pretty">
        <span>一次事件点</span>
        <b>O(s × ∑ C(p′−1,i) × (i+1)!)</b>
      </div>
      <div class="formula-card pretty">
        <span>一次人数验证</span>
        <b>O(M × 事件点开销)</b>
      </div>
      <div class="formula-card pretty wide">
        <span>搜索最少人数</span>
        <b>O(log N × 人数验证)</b>
      </div>
    </div>
    <div class="complexity-notes">
      <div><b>M 从哪里来</b><span>订单到达、配送员回场、订单接近最晚出发点，都会触发一次重新决策。</span></div>
      <div><b>log N 从哪里来</b><span>最外层用二分搜索人数；最多从 1 到 N 人里不断折半试。</span></div>
      <div><b>常数重试</b><span>扩大候选池、seed 数和兜底策略只是少数几次重试，只放大常数倍。</span></div>
    </div>
  `,
  "这一页把一次人数验证和二分搜索连起来。"
);

slide(
  "05 · 复杂度分析",
  "为什么实际运行可控",
  `
    ${cardGrid(
      [
        ["图规模可控", "校园道路图远小于订单调度规模；最短路预处理一次完成，后续主要查表。"],
        ["批次规模小", "5kg 载重和 10 分钟时限让一趟很难带很多单，默认最多 4 单。"],
        ["候选池有限", "标准池默认 8 单，seed 伙伴池默认最多 12 单，兜底最多 14 单。"],
        ["事件数有限", "只在订单到达、配送员回场和安全边界附近重算，不做逐分钟全量扫描。"],
      ],
      "four"
    )}
  `,
  "最后落到实际实例，说明为什么公式看起来复杂但运行可控。"
);

divider("06 · 结果与展示", "从数字结果跳到交互前端", "结果不只是表格，还能点击查看每批装载、路径和在线对比。", "进入最后部分：结果和可视化展示。");

slide(
  "06 · 结果与展示",
  "离线最少人数结果",
  `
    <table class="wide-table result">
      <thead><tr><th>数据集</th><th>订单</th><th>批次</th><th>均批量</th><th>最少人数</th><th>峰值订单</th><th>前端</th></tr></thead>
      <tbody>${resultTable()}</tbody>
    </table>
    <div class="link-strip">
      <a href="frontends/offline/index.html" target="_blank">打开离线展示总览</a>
      <a href="frontends/offline/npu_npu-monday_report.html" target="_blank">NPU 周一案例</a>
      <a href="frontends/offline/cdut_cdut-Wednesday_report.html" target="_blank">CDUT 周三案例</a>
    </div>
  `,
  "这是结果主页面。HTML 演示时可以直接点击打开前端页面，查看具体路径、批次和高峰窗口。"
);

slide(
  "06 · 结果与展示",
  "在线与离线对比结果",
  `
    <div class="two-panel">
      <table class="wide-table result">
        <thead><tr><th>数据集</th><th>离线</th><th>在线</th><th>差值</th><th>前端</th></tr></thead>
        <tbody>${compareTable()}</tbody>
      </table>
      <div class="panel emphasis">
        <h2>最大差距</h2>
        <strong>+${maxDeltaRow.delta}</strong>
        <p>${maxDeltaRow.name}：在线需要 ${maxDeltaRow.online} 人，离线需要 ${maxDeltaRow.offline} 人。六组平均额外需求约 ${fmt(avgDelta, 1)} 人。</p>
        <div class="bar-stack compact">${bars(comparisons, "online", maxOnline, " 人")}</div>
      </div>
    </div>
  `,
  "说明在线策略因为不能预知未来，通常比离线多用一些人。"
);

slide(
  "06 · 结果与展示",
  "前端展示入口",
  `
    <div class="portal-grid">
      <a href="frontends/offline/index.html" target="_blank">
        <b>离线调度展示</b>
        <span>最少人数、路径图、批次装载、高峰窗口、配送员占用。</span>
      </a>
      <a href="frontends/online/index.html" target="_blank">
        <b>在线调度展示</b>
        <span>等待与派送决策、当前可见订单、复核时刻、实时滚动策略。</span>
      </a>
      <a href="frontends/compare/index.html" target="_blank">
        <b>离线在线对比</b>
        <span>人数差异、策略损失、同一数据集下的对照分析。</span>
      </a>
    </div>
    <p class="support-copy">现场演示建议：先点离线总览，再打开 NPU 周一或 CDUT 周三；最后用对比页解释在线策略的额外成本。</p>
  `,
  "这一页就是前端跳转目录。三个入口明确分开，现场展示不会迷路。"
);

slide(
  "06 · 结果与展示",
  "高峰批次案例：NPU 周一",
  `
    <div class="two-panel">
      <div class="panel">
        <h2>短时高峰</h2>
        <div class="bar-stack">${bars(reports, "peakOrders", maxPeak, " 单")}</div>
      </div>
      <div class="panel case-card">
        <h2>典型三单批次</h2>
        <div class="case-metrics">
          <div><b>${exampleAssignment.order_ids.length}</b><span>订单数</span></div>
          <div><b>${fmt(exampleAssignment.total_weight_kg, 1)}kg</b><span>总重量</span></div>
          <div><b>${fmt(exampleAssignment.duration_minute, 1)}min</b><span>出发到回场</span></div>
          <div><b>${fmt(exampleAssignment.slack_minute, 1)}min</b><span>安全余量</span></div>
        </div>
        <p class="route-pill">校门 → ${exampleAssignment.delivery_sequence
          .map((id) => `订单 ${id}`)
          .join(" → ")} → 校门</p>
      </div>
    </div>
  `,
  "用具体批次证明结果不是黑盒。这个三单批次总重量 5kg，安全余量很小，能体现时间窗压力。"
);

slide(
  "结束",
  "",
  `
    <img class="tail-image" src="${TAIL_ASSET}" alt="感谢聆听 恳请指正">
  `,
  "结尾页使用用户提供的 PPT 尾页图片。",
  `data-tail-image="true"`
);

const css = `
:root {
  --ink: #10243a;
  --muted: #58708a;
  --line: rgba(16, 36, 58, .14);
  --paper: #fbfdff;
  --panel: rgba(255,255,255,.88);
  --blue: #2563eb;
  --cyan: #0ea5b7;
  --green: #0f9f75;
  --orange: #f97316;
  --red: #e0475f;
  --shadow: 0 22px 60px rgba(37, 99, 235, .10);
}
* { box-sizing: border-box; }
html, body { margin: 0; height: 100%; overflow: hidden; background: #0d1726; color: var(--ink); font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif; }
a { color: inherit; }
#stage { position: fixed; left: 0; top: 0; width: 1920px; height: 1080px; transform-origin: top left; background: #fff; box-shadow: 0 26px 90px rgba(0,0,0,.34); }
.slide { display: none; position: absolute; inset: 0; width: 1920px; height: 1080px; padding: 70px 96px 72px; overflow: hidden; background:
  linear-gradient(118deg, rgba(37,99,235,.08) 0 18%, transparent 18% 100%),
  linear-gradient(155deg, transparent 0 72%, rgba(15,159,117,.10) 72% 100%),
  linear-gradient(135deg, #ffffff 0%, #f8fbff 62%, #eef8ff 100%);
}
.slide:nth-child(3n) { background:
  linear-gradient(118deg, rgba(249,115,22,.08) 0 17%, transparent 17% 100%),
  linear-gradient(155deg, transparent 0 72%, rgba(14,165,183,.10) 72% 100%),
  linear-gradient(135deg, #ffffff 0%, #fbfffd 100%);
}
.slide::before { content: ""; position: absolute; left: 96px; right: 96px; top: 104px; height: 1px; background: linear-gradient(90deg, rgba(37,99,235,.25), rgba(15,159,117,.18), transparent); }
.slide.active { display: block; }
.slide[data-divider="true"] { background: linear-gradient(135deg, #10243a 0%, #173f62 52%, #0f9f75 100%); color: white; }
.slide[data-divider="true"]::before { background: linear-gradient(90deg, rgba(255,255,255,.72), rgba(255,255,255,.16), transparent); }
.chrome { position: absolute; left: 96px; right: 96px; top: 34px; display: flex; justify-content: space-between; color: var(--muted); font-size: 18px; }
.chrome span { color: var(--blue); font-weight: 850; letter-spacing: .04em; text-transform: uppercase; }
.chrome b { font-weight: 650; color: rgba(16,36,58,.58); }
.slide[data-divider="true"] .chrome, .slide[data-divider="true"] .chrome b, .slide[data-divider="true"] .chrome span { color: rgba(255,255,255,.72); }
.slide-body { position: relative; z-index: 1; }
.slide:first-child .slide-body { position: static; }
.slide[data-cover-image] { padding: 0; background: #fff; }
.slide[data-cover-image]::before, .slide[data-cover-image] .chrome, .slide[data-cover-image] .page-no, .slide[data-cover-image] h1 { display: none; }
.slide[data-cover-image] .slide-body { position: absolute; inset: 0; z-index: 1; }
.cover-image { width: 100%; height: 100%; display: block; object-fit: cover; }
.slide[data-tail-image] { padding: 0; background: #eef5ff; }
.slide[data-tail-image]::before, .slide[data-tail-image] .chrome, .slide[data-tail-image] .page-no, .slide[data-tail-image] h1 { display: none; }
.slide[data-tail-image] .slide-body { position: absolute; inset: 0; z-index: 1; display: grid; place-items: center; background: #eef5ff; }
.tail-image { width: auto; height: 96%; max-width: 100%; display: block; object-fit: initial; }
.slide[data-cover] { background: linear-gradient(135deg, #ffffff 0%, #f5f9ff 58%, #e8f7f4 100%); }
.slide[data-cover] .chrome, .slide[data-thanks] .chrome { display: none; }
.slide[data-cover] .slide-body, .slide[data-thanks] .slide-body { height: 100%; display: flex; flex-direction: column; justify-content: center; align-items: flex-start; }
.slide[data-cover] h1 { max-width: 1500px !important; margin: 0 !important; font-size: 104px !important; line-height: 1.08 !important; }
.cover-reporter { margin-top: 56px; color: #4d647d; font-size: 44px; font-weight: 760; }
.slide[data-thanks] { background: linear-gradient(135deg, #ffffff 0%, #f1f8ff 58%, #e8f7f4 100%); }
.slide[data-thanks] .slide-body { align-items: center; text-align: center; }
.slide[data-thanks] h1 { max-width: none !important; margin: 0 !important; font-size: 132px !important; }
.thanks-copy { margin-top: 34px; color: #58708a; font-size: 36px; font-weight: 680; }
h1 { margin: 28px 0 0; max-width: 1380px; color: var(--ink); font-size: 72px; line-height: 1.1; letter-spacing: 0; font-weight: 920; }
.slide[data-divider="true"] h1 { margin-top: 210px; max-width: 1180px; color: #fff; font-size: 88px; }
h2 { margin: 0 0 20px; font-size: 34px; line-height: 1.18; color: var(--ink); }
h3 { margin: 0; font-size: 28px; line-height: 1.22; color: var(--ink); }
p { margin: 0; }
.hero-copy { margin-top: 34px; width: 960px; color: #4d647d; font-size: 34px; line-height: 1.55; font-weight: 600; }
.hero-dashboard { position: absolute; left: 96px; bottom: 92px; display: grid; grid-template-columns: repeat(4, 1fr); gap: 20px; width: 1210px; }
.hero-dashboard div, .info-card, .panel, .callout, .formula-panel, .map-card { background: var(--panel); border: 1px solid var(--line); border-radius: 8px; box-shadow: var(--shadow); }
.hero-dashboard div { padding: 26px 28px; height: 142px; }
.hero-dashboard b { display: block; font-size: 52px; line-height: 1; font-weight: 920; color: var(--ink); font-variant-numeric: tabular-nums; }
.hero-dashboard span { display: block; margin-top: 14px; color: var(--muted); font-size: 20px; }
.campus-visual { position: absolute; right: 110px; top: 218px; width: 560px; height: 520px; }
.campus-visual svg { position: absolute; inset: 0; width: 100%; height: 100%; }
.campus-visual path { fill: none; stroke-width: 8; stroke-linecap: round; opacity: .74; }
.campus-visual path:nth-child(1) { stroke: #70a2ff; }
.campus-visual path:nth-child(2) { stroke: #34c99a; }
.campus-visual path:nth-child(3) { stroke: #ff9b5f; }
.campus-visual path:nth-child(4) { stroke: #35bed0; }
.campus-visual i { position: absolute; display: grid; place-items: center; font-style: normal; font-weight: 880; }
.campus-visual .gate { left: 214px; top: 176px; width: 132px; height: 132px; border-radius: 50%; background: linear-gradient(135deg, var(--blue), #2fb6d2); color: white; font-size: 30px; box-shadow: 0 24px 46px rgba(37,99,235,.22); }
.campus-visual .dorm { width: 104px; height: 104px; border-radius: 50%; background: #fff; border: 2px solid #dbe8ff; font-size: 23px; box-shadow: var(--shadow); }
.d1 { left: 56px; top: 54px; } .d2 { right: 38px; top: 44px; } .d3 { left: 70px; bottom: 42px; } .d4 { right: 62px; bottom: 66px; }
.toc-grid { margin-top: 54px; display: grid; grid-template-columns: repeat(3, 1fr); gap: 24px; width: 1500px; }
.toc-card { text-align: left; border: 1px solid var(--line); background: rgba(255,255,255,.9); border-radius: 8px; min-height: 188px; padding: 28px; cursor: pointer; box-shadow: var(--shadow); }
.toc-card span { display: inline-grid; place-items: center; width: 48px; height: 48px; border-radius: 50%; background: rgba(37,99,235,.10); color: var(--blue); font-size: 22px; font-weight: 900; }
.toc-card b { display: block; margin-top: 20px; font-size: 33px; color: var(--ink); }
.toc-card em { display: block; margin-top: 12px; color: var(--muted); font-style: normal; font-size: 22px; }
.divider-subtitle { margin-top: 30px; color: rgba(255,255,255,.76); font-size: 34px; max-width: 1120px; line-height: 1.45; }
.divider-line { margin-top: 56px; width: 620px; height: 10px; border-radius: 999px; background: linear-gradient(90deg, #fff, rgba(255,255,255,.25)); }
.card-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 24px; margin-top: 42px; max-width: 1300px; }
.card-grid.four { grid-template-columns: repeat(4, 1fr); max-width: 1650px; }
.info-card { min-height: 210px; padding: 30px; position: relative; }
.info-card .card-mark { display: inline-grid; place-items: center; width: 44px; height: 44px; border-radius: 50%; background: rgba(37,99,235,.10); color: var(--blue); font-weight: 900; margin-bottom: 18px; }
.info-card p { margin-top: 16px; color: var(--muted); font-size: 24px; line-height: 1.42; }
.claim-band, .closing-line { margin-top: 34px; width: 1420px; padding: 24px 30px; border-radius: 8px; background: linear-gradient(90deg, rgba(37,99,235,.12), rgba(15,159,117,.11)); border: 1px solid rgba(37,99,235,.18); color: #234663; font-size: 31px; font-weight: 820; }
.param-board { margin-top: 52px; display: grid; grid-template-columns: repeat(4, 1fr); gap: 22px; width: 1500px; }
.param-board div { background: #fff; border: 1px solid var(--line); border-radius: 8px; padding: 32px; box-shadow: var(--shadow); min-height: 250px; }
.param-board.compact div { min-height: 220px; }
.param-board b { display: block; font-size: 48px; color: var(--blue); font-variant-numeric: tabular-nums; }
.param-board span { display: block; margin-top: 16px; font-size: 28px; color: var(--ink); font-weight: 860; }
.param-board p { margin-top: 14px; color: var(--muted); font-size: 22px; line-height: 1.44; }
.support-copy { margin-top: 30px; color: var(--muted); font-size: 28px; line-height: 1.5; width: 1380px; }
.support-copy.narrow { width: auto; margin-top: 12px; font-size: 24px; }
.pipeline { margin-top: 52px; display: grid; grid-template-columns: repeat(5, 1fr); gap: 18px; }
.pipeline div, .architecture div, .flow-grid div, .decision-board div, .process-ladder div, .complexity-grid div { background: #fff; border: 1px solid var(--line); border-radius: 8px; box-shadow: var(--shadow); padding: 28px; }
.pipeline span, .architecture span { display: inline-grid; place-items: center; width: 46px; height: 46px; border-radius: 50%; color: #fff; background: var(--blue); font-weight: 900; font-size: 22px; }
.pipeline b, .architecture b, .flow-grid b, .decision-board b, .process-ladder b, .complexity-grid b { display: block; margin-top: 18px; color: var(--ink); font-size: 29px; }
.pipeline p, .architecture p, .flow-grid p, .decision-board p, .process-ladder p, .complexity-grid p { margin-top: 13px; color: var(--muted); font-size: 22px; line-height: 1.42; }
.two-panel { margin-top: 42px; display: grid; grid-template-columns: 1.08fr .92fr; gap: 34px; align-items: start; }
.panel, .map-card, .callout { padding: 34px; }
.compact-table, .wide-table { width: 100%; border-collapse: collapse; background: #fff; border-radius: 8px; overflow: hidden; box-shadow: var(--shadow); }
.compact-table th, .compact-table td, .wide-table th, .wide-table td { padding: 16px 18px; border-bottom: 1px solid rgba(16,36,58,.10); text-align: left; font-size: 22px; vertical-align: top; }
.compact-table th, .wide-table th { background: #edf5ff; color: #415b76; font-weight: 850; font-size: 19px; }
.wide-table.plain td:first-child, .symbol-table td:first-child { font-weight: 900; color: var(--ink); }
.symbol-table td, .symbol-table th { font-size: 21px; padding: 14px 18px; }
.bar-stack { display: grid; gap: 16px; }
.bar-row { display: grid; grid-template-columns: 150px 1fr 74px; gap: 14px; align-items: center; font-size: 20px; color: #34506a; }
.bar-row span { font-weight: 740; }
.bar-row b { text-align: right; color: var(--ink); font-variant-numeric: tabular-nums; }
.bar-track { height: 18px; border-radius: 999px; background: #e6eef8; overflow: hidden; }
.bar-track i { display: block; height: 100%; border-radius: 999px; }
.bar-track .blue { background: linear-gradient(90deg, #86a9ff, var(--blue)); }
.bar-track .green { background: linear-gradient(90deg, #7ee2c3, var(--green)); }
.network-figure svg { width: 100%; height: 450px; }
.network-figure line { stroke: #a9bdd3; stroke-width: 8; stroke-linecap: round; }
.network-figure circle { fill: #fff; stroke: var(--blue); stroke-width: 5; }
.network-figure .gate-node { fill: var(--blue); stroke: #96b5ff; }
.network-figure text { fill: var(--ink); font-size: 24px; text-anchor: middle; dominant-baseline: middle; font-weight: 900; }
.clean-list { list-style: none; margin: 18px 0 0; padding: 0; display: grid; gap: 14px; }
.clean-list li { position: relative; padding: 15px 18px 15px 44px; color: #405770; background: rgba(255,255,255,.78); border: 1px solid var(--line); border-radius: 8px; font-size: 24px; line-height: 1.4; }
.clean-list li:before { content: ""; position: absolute; left: 18px; top: 28px; width: 11px; height: 11px; border-radius: 50%; background: var(--blue); }
.formula-card { margin-top: 42px; display: inline-block; padding: 32px 42px; border-radius: 8px; background: #10243a; color: #fff; font-family: "SF Mono", Consolas, monospace; font-size: 40px; line-height: 1.45; box-shadow: 0 22px 60px rgba(16,36,58,.18); }
.formula-card.small { font-size: 30px; padding: 26px 34px; }
.formula-note { margin-top: 24px; color: #58708a; font-size: 22px; line-height: 1.46; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif; }
.formula-layout { margin-top: 42px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 24px; align-items: stretch; width: 1500px; }
.formula-layout .panel { min-height: 260px; }
.formula-card.pretty { margin-top: 0; display: flex; flex-direction: column; justify-content: center; min-height: 210px; background: #10243a; }
.formula-card.pretty span { display: block; color: rgba(255,255,255,.72); font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif; font-size: 24px; font-weight: 760; }
.formula-card.pretty b { display: block; margin-top: 18px; color: #fff; font-family: Georgia, "Times New Roman", serif; font-size: 38px; line-height: 1.34; font-weight: 800; letter-spacing: 0; }
.formula-card.pretty.wide { grid-column: 1 / -1; min-height: 180px; }
.formula-card.math-pretty b { font-size: 54px; line-height: 1.22; }
.formula-card.math-pretty sub, .formula-card.math-pretty sup { font-size: 24px; line-height: 0; }
.formula-explain, .complexity-notes, .weight-list { display: grid; gap: 16px; }
.formula-explain { grid-column: 1 / -1; grid-template-columns: repeat(4, 1fr); }
.formula-explain div, .complexity-notes div, .weight-list div { background: #fff; border: 1px solid var(--line); border-radius: 8px; box-shadow: var(--shadow); padding: 22px; }
.formula-explain b { display: block; color: var(--blue); font-family: Georgia, "Times New Roman", serif; font-size: 36px; line-height: 1.1; }
.formula-explain span { display: block; margin-top: 12px; color: var(--muted); font-size: 22px; line-height: 1.36; }
.complexity-notes { margin-top: 24px; width: 1500px; grid-template-columns: repeat(3, 1fr); }
.complexity-notes b, .weight-list b { display: block; color: var(--ink); font-size: 28px; line-height: 1.16; }
.complexity-notes span, .weight-list span { display: block; margin-top: 12px; color: var(--muted); font-size: 22px; line-height: 1.36; }
.weight-list { grid-template-columns: repeat(2, 1fr); }
.weight-list div { min-height: 132px; }
.weight-list b { color: var(--blue); font-size: 38px; font-variant-numeric: tabular-nums; }
.weight-list p { margin-top: 8px; color: var(--muted); font-size: 19px; line-height: 1.32; }
.math-layout { margin-top: 36px; display: grid; grid-template-columns: .92fr 1.08fr; gap: 34px; align-items: start; }
.math-note .card-grid { margin-top: 0; grid-template-columns: repeat(2, 1fr); }
.timeline { margin-top: 38px; position: relative; width: 1520px; height: 180px; border-radius: 8px; background: rgba(255,255,255,.72); border: 1px solid var(--line); box-shadow: var(--shadow); }
.timeline:before { content: ""; position: absolute; left: 90px; right: 90px; top: 88px; height: 8px; border-radius: 999px; background: linear-gradient(90deg, var(--blue), var(--green), var(--orange)); }
.timeline i { position: absolute; top: 48px; width: 3px; height: 84px; background: rgba(16,36,58,.26); font-style: normal; }
.timeline i b { position: absolute; top: -38px; transform: translateX(-50%); white-space: nowrap; color: var(--ink); font-size: 24px; }
.timeline i span { position: absolute; top: 94px; transform: translateX(-50%); white-space: nowrap; color: var(--muted); font-size: 18px; }
.architecture { margin-top: 52px; display: grid; grid-template-columns: repeat(4, 1fr); gap: 22px; }
.flow-grid { margin-top: 48px; display: grid; grid-template-columns: repeat(5, 1fr); gap: 18px; }
.process-ladder, .decision-board { margin-top: 42px; display: grid; grid-template-columns: repeat(5, 1fr); gap: 18px; }
.pool-merge { margin-top: 44px; display: grid; grid-template-columns: repeat(4, 1fr); gap: 18px; width: 1580px; }
.pool-merge div { min-height: 260px; padding: 30px; border: 1px solid var(--line); border-radius: 8px; background: #fff; box-shadow: var(--shadow); position: relative; }
.pool-merge div:not(:last-child)::after { content: "→"; position: absolute; right: -25px; top: 50%; transform: translateY(-50%); color: var(--blue); font-size: 42px; font-weight: 900; }
.pool-merge b { display: block; color: var(--ink); font-size: 30px; line-height: 1.18; }
.pool-merge span { display: block; margin-top: 18px; color: var(--muted); font-size: 23px; line-height: 1.42; }
.strategy-strip { margin-top: 28px; display: grid; grid-template-columns: repeat(4, 1fr); gap: 18px; }
.strategy-strip div { background: #fff; border: 1px solid var(--line); border-radius: 8px; box-shadow: var(--shadow); padding: 24px; min-height: 142px; }
.strategy-strip b { display: block; color: var(--ink); font-size: 28px; }
.strategy-strip span { display: block; margin-top: 14px; color: var(--muted); font-size: 21px; line-height: 1.36; }
.formula-panel { padding: 34px; min-height: 390px; }
.formula-panel h2 { margin-bottom: 26px; }
.formula-line { font-family: "SF Mono", Consolas, monospace; font-size: 34px; line-height: 1.7; color: var(--blue); }
.thresholds { margin-top: 26px; display: flex; gap: 18px; flex-wrap: wrap; }
.thresholds span { padding: 14px 18px; border-radius: 8px; background: #fff; border: 1px solid var(--line); color: #405770; font-size: 20px; font-weight: 800; box-shadow: var(--shadow); }
.wide-table { margin-top: 42px; font-size: 22px; }
.wide-table th, .wide-table td { font-size: 22px; }
.wide-table.result td, .wide-table.result th { font-size: 20px; padding: 14px 16px; }
.metric-blue { color: var(--blue); font-weight: 900; }
.metric-green { color: var(--green); font-weight: 900; }
.metric-orange { color: var(--orange); font-weight: 900; }
.inline-link { display: inline-flex; align-items: center; justify-content: center; padding: 7px 12px; border-radius: 8px; color: #fff; background: var(--blue); text-decoration: none; font-weight: 850; }
.link-strip { margin-top: 28px; display: flex; gap: 18px; }
.link-strip a, .portal-grid a { text-decoration: none; color: #fff; background: var(--blue); border-radius: 8px; box-shadow: var(--shadow); }
.link-strip a { display: inline-flex; padding: 17px 24px; font-size: 23px; font-weight: 860; }
.link-strip a:nth-child(2) { background: var(--green); }
.link-strip a:nth-child(3) { background: var(--orange); }
.portal-grid { margin-top: 54px; display: grid; grid-template-columns: repeat(3, 1fr); gap: 28px; width: 1540px; }
.portal-grid a { min-height: 260px; padding: 36px; }
.portal-grid a:nth-child(2) { background: var(--green); }
.portal-grid a:nth-child(3) { background: var(--orange); }
.portal-grid b { display: block; font-size: 40px; line-height: 1.1; }
.portal-grid span { display: block; margin-top: 28px; color: rgba(255,255,255,.86); font-size: 27px; line-height: 1.42; }
.emphasis strong { display: block; font-size: 112px; line-height: 1; color: var(--orange); font-weight: 920; font-variant-numeric: tabular-nums; }
.emphasis p { margin: 24px 0; color: var(--muted); font-size: 26px; line-height: 1.48; }
.bar-stack.compact { gap: 10px; }
.case-card .case-metrics { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-top: 20px; }
.case-metrics div { background: #f6fbff; border: 1px solid var(--line); border-radius: 8px; padding: 18px; }
.case-metrics b { display: block; font-size: 34px; color: var(--blue); font-variant-numeric: tabular-nums; }
.case-metrics span { display: block; margin-top: 8px; color: var(--muted); font-size: 18px; }
.route-pill { margin-top: 30px; padding: 22px 26px; border-radius: 8px; background: #10243a; color: white; font-size: 25px; line-height: 1.45; }
.complexity-grid { margin-top: 42px; display: grid; grid-template-columns: repeat(2, 1fr); gap: 22px; width: 1480px; }
.complexity-grid div { min-height: 190px; }
.complexity-grid b { margin-top: 0; }
.complexity-grid span { display: block; margin-top: 16px; color: var(--blue); font-family: "SF Mono", Consolas, monospace; font-size: 30px; }
.closing-line { font-size: 33px; }
.page-no { position: absolute; right: 96px; bottom: 36px; color: rgba(16,36,58,.42); font-size: 18px; font-variant-numeric: tabular-nums; }
.counter, .hint, .notes { position: fixed; z-index: 20; color: #fff; background: rgba(13,23,38,.82); backdrop-filter: blur(10px); border-radius: 999px; font-size: 14px; padding: 8px 14px; }
.counter { right: 22px; bottom: 22px; }
.hint { left: 22px; bottom: 22px; }
.counter, .hint { display: none; }
.notes { display: none; left: 90px; right: 90px; bottom: 70px; border-radius: 8px; padding: 20px 24px; font-size: 22px; line-height: 1.46; }
.notes.show { display: block; }
@page { size: 1920px 1080px; margin: 0; }
@media print {
  html, body { background: #fff; overflow: visible; height: auto; }
  #stage { position: static; transform: none !important; width: 1920px; height: auto; box-shadow: none; }
  .slide { display: block !important; position: relative; page-break-after: always; }
  .slide:last-child { page-break-after: auto; }
  .counter, .hint, .notes { display: none !important; }
}
`;

const script = `
(function(){
  var slides = Array.prototype.slice.call(document.querySelectorAll('.slide'));
  var notes = ${JSON.stringify(notes)};
  var current = 0;
  var notesVisible = false;
  var stage = document.getElementById('stage');
  var counter = document.getElementById('counter');
  var notesBox = document.getElementById('notes');
  function fit(){
    var scale = Math.min(window.innerWidth / 1920, window.innerHeight / 1080);
    var x = (window.innerWidth - 1920 * scale) / 2;
    var y = (window.innerHeight - 1080 * scale) / 2;
    stage.style.transform = 'translate(' + x + 'px,' + y + 'px) scale(' + scale + ')';
  }
  function show(index){
    current = Math.max(0, Math.min(slides.length - 1, index));
    slides.forEach(function(slide, i){ slide.classList.toggle('active', i === current); });
    counter.textContent = (current + 1) + ' / ' + slides.length;
    notesBox.textContent = notes[current] || '';
    notesBox.classList.toggle('show', notesVisible);
    if (location.hash !== '#slide-' + (current + 1)) {
      history.replaceState(null, '', '#slide-' + (current + 1));
    }
  }
  function readHash(){
    var m = location.hash.match(/slide-(\\d+)/);
    if (m) current = Math.max(0, Math.min(slides.length - 1, parseInt(m[1], 10) - 1));
  }
  document.addEventListener('keydown', function(event){
    if (event.key === 'ArrowRight' || event.key === ' ' || event.key === 'PageDown') { event.preventDefault(); show(current + 1); }
    if (event.key === 'ArrowLeft' || event.key === 'PageUp') { event.preventDefault(); show(current - 1); }
    if (event.key === 'Home') { event.preventDefault(); show(0); }
    if (event.key === 'End') { event.preventDefault(); show(slides.length - 1); }
    if (event.key === 'n' || event.key === 'N') { notesVisible = !notesVisible; show(current); }
    if (event.key === 'p' || event.key === 'P') { window.print(); }
  });
  document.addEventListener('click', function(event){
    var target = event.target.closest('[data-go]');
    var sectionTarget = event.target.closest('[data-section-go]');
    if (sectionTarget) {
      event.preventDefault();
      var sectionName = sectionTarget.getAttribute('data-section-go');
      var sectionIndex = slides.findIndex(function(slide){ return slide.getAttribute('data-section') === sectionName; });
      if (sectionIndex >= 0) show(sectionIndex);
      return;
    }
    if (target) {
      event.preventDefault();
      show(parseInt(target.getAttribute('data-go'), 10) - 1);
      return;
    }
    if (event.target.closest('a, button, input, textarea, select, label')) return;
    if (event.clientX > window.innerWidth / 2) {
      show(current + 1);
    } else {
      show(current - 1);
    }
  });
  window.addEventListener('resize', fit);
  window.addEventListener('hashchange', function(){ readHash(); show(current); });
  readHash();
  fit();
  show(current);
})();
`;

const html = `<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>校园外卖最小配送人员问题 · 详细汇报版</title>
<style>${css}</style>
</head>
<body>
<div id="stage">${slides.join("\n").replace(/__TOTAL__/g, String(slides.length))}</div>
<div class="hint">← / → 翻页 · N 讲稿 · P 打印 · 目录和结果页可点击</div>
<div class="counter" id="counter">1 / ${slides.length}</div>
<div class="notes" id="notes"></div>
<script>${script}</script>
</body>
</html>`;

fs.mkdirSync(OUT, { recursive: true });
if (fs.existsSync(COVER_SOURCE)) {
  fs.copyFileSync(COVER_SOURCE, path.join(OUT, COVER_ASSET));
}
if (fs.existsSync(TAIL_SOURCE)) {
  fs.copyFileSync(TAIL_SOURCE, path.join(OUT, TAIL_ASSET));
}
fs.writeFileSync(path.join(OUT, "index.html"), html, "utf8");
console.log(path.join(OUT, "index.html"));
