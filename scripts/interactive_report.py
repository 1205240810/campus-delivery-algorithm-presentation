from __future__ import annotations

import json
from typing import Any, Dict


def build_dispatch_demo_html(payload: Dict[str, Any], title: str, mode: str) -> str:
    data_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    accent = "#c4572f" if mode == "offline" else "#2c8a62"
    accent_dark = "#84391f" if mode == "offline" else "#176144"
    tint = "#fff7f1" if mode == "offline" else "#f4fbf7"
    mode_label = "离线调度" if mode == "offline" else "在线调度"

    html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>__TITLE__</title>
  <style>
    :root {
      --bg: #f6f6f2;
      --surface: #ffffff;
      --surface-2: __TINT__;
      --ink: #172126;
      --muted: #657177;
      --line: rgba(23, 33, 38, 0.13);
      --accent: __ACCENT__;
      --accent-dark: __ACCENT_DARK__;
      --ok: #16845b;
      --warn: #b55b18;
      --shadow: 0 18px 40px rgba(24, 32, 35, 0.10);
      --radius: 8px;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      color: var(--ink);
      font-family: "Avenir Next", "Segoe UI", "Helvetica Neue", Arial, sans-serif;
      background:
        linear-gradient(110deg, rgba(196,87,47,0.10), transparent 26%),
        linear-gradient(250deg, rgba(44,138,98,0.12), transparent 28%),
        var(--bg);
    }
    button, input { font: inherit; }
    button {
      border: 1px solid var(--line);
      border-radius: var(--radius);
      background: var(--surface);
      color: var(--ink);
      cursor: pointer;
      min-height: 36px;
      padding: 8px 12px;
      transition: background 150ms ease, border-color 150ms ease, transform 150ms ease;
    }
    button:hover { border-color: color-mix(in srgb, var(--accent) 45%, var(--line)); transform: translateY(-1px); }
    button.active, button.primary { background: var(--accent); border-color: var(--accent); color: #fff; }
    .page { max-width: 1500px; margin: 0 auto; padding: 22px; }
    .topbar {
      display: grid;
      grid-template-columns: minmax(0, 1.2fr) minmax(520px, 1fr);
      gap: 14px;
      margin-bottom: 14px;
    }
    .panel {
      background: color-mix(in srgb, var(--surface) 94%, transparent);
      border: 1px solid var(--line);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
    }
    .hero { padding: 20px; }
    .eyebrow { color: var(--accent-dark); font-weight: 800; font-size: 13px; letter-spacing: 0.08em; }
    h1, h2, h3 { margin: 0; letter-spacing: 0; }
    h1 { margin-top: 8px; font-size: clamp(26px, 3.8vw, 42px); line-height: 1.06; }
    h2 { font-size: 18px; }
    h3 { font-size: 15px; }
    .subtitle { margin: 10px 0 0; color: var(--muted); line-height: 1.6; max-width: 78ch; }
    .metrics {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 10px;
      margin-top: 16px;
    }
    .metric, .info-box, .detail-item {
      border: 1px solid var(--line);
      border-radius: var(--radius);
      background: var(--surface);
      padding: 12px;
    }
    .metric-label { color: var(--muted); font-size: 12px; letter-spacing: 0.06em; }
    .metric-value { margin-top: 6px; font-weight: 850; font-size: 24px; line-height: 1.1; }
    .side-summary { padding: 14px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
    .info-box strong { display: block; margin-top: 7px; font-size: 23px; }
    .workspace {
      display: grid;
      grid-template-columns: minmax(640px, 1.35fr) minmax(380px, 0.85fr);
      gap: 14px;
      align-items: start;
    }
    .map-panel { padding: 14px; }
    .panel-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 12px; }
    .toolbar { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; }
    .map-wrap {
      border: 1px solid var(--line);
      border-radius: var(--radius);
      overflow: hidden;
      background:
        linear-gradient(rgba(255,255,255,0.84), rgba(255,255,255,0.84)),
        repeating-linear-gradient(0deg, transparent, transparent 31px, rgba(23,33,38,0.04) 32px),
        repeating-linear-gradient(90deg, transparent, transparent 31px, rgba(23,33,38,0.04) 32px);
    }
    #campus-map { width: 100%; min-height: 520px; display: block; }
    .map-status {
      display: grid;
      gap: 4px;
      margin: 0 12px 12px;
      padding: 10px 12px;
      border-radius: var(--radius);
      border: 1px solid var(--line);
      background: rgba(255,255,255,0.92);
    }
    .status-main { font-weight: 850; }
    .status-sub { color: var(--muted); font-size: 13px; line-height: 1.45; }
    .playbar {
      display: grid;
      grid-template-columns: auto auto minmax(160px, 1fr) auto;
      gap: 8px;
      align-items: center;
      margin-top: 12px;
      padding: 10px;
      border: 1px solid var(--line);
      border-radius: var(--radius);
      background: var(--surface);
    }
    input[type="range"] { width: 100%; accent-color: var(--accent); }
    .speed-group { display: flex; gap: 6px; }
    .content-panel { padding: 14px; display: grid; gap: 12px; }
    .tabs { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }
    .search-row { display: grid; grid-template-columns: 1fr auto; gap: 8px; }
    .search-row input {
      min-height: 36px;
      border: 1px solid var(--line);
      border-radius: var(--radius);
      padding: 8px 10px;
      background: var(--surface);
      color: var(--ink);
    }
    .assignment-list, .decision-list {
      display: grid;
      gap: 8px;
      max-height: 330px;
      overflow: auto;
      padding-right: 4px;
    }
    .assignment-card, .decision-card {
      border: 1px solid var(--line);
      border-radius: var(--radius);
      padding: 11px;
      background: var(--surface);
      cursor: pointer;
    }
    .assignment-card.active, .decision-card.active {
      border-color: color-mix(in srgb, var(--accent) 70%, var(--line));
      background: var(--surface-2);
      box-shadow: inset 3px 0 0 var(--accent);
    }
    .card-meta { display: flex; justify-content: space-between; gap: 10px; color: var(--muted); font-size: 12px; margin-bottom: 6px; }
    .sequence { font-weight: 850; line-height: 1.45; }
    .detail-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
    .detail-item.wide { grid-column: 1 / -1; }
    .detail-value { margin-top: 6px; font-weight: 800; line-height: 1.45; overflow-wrap: anywhere; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th, td { text-align: left; border-bottom: 1px solid var(--line); padding: 9px 7px; vertical-align: top; }
    th { color: var(--muted); font-size: 11px; letter-spacing: 0.06em; }
    tr.done td { color: var(--ok); font-weight: 700; }
    tr.active-stop td { background: color-mix(in srgb, var(--accent) 12%, transparent); }
    .lower-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 14px; }
    .lower-grid .panel { padding: 14px; }
    .snapshot-list { display: flex; flex-wrap: wrap; gap: 8px; margin: 12px 0; }
    .timeline {
      margin-top: 12px;
      height: 54px;
      border-radius: var(--radius);
      border: 1px solid var(--line);
      background: var(--surface);
      position: relative;
      overflow: hidden;
    }
    .timeline-block {
      position: absolute;
      top: 11px;
      height: 30px;
      border-radius: 5px;
      background: color-mix(in srgb, var(--accent) 26%, #ffffff);
      border: 1px solid color-mix(in srgb, var(--accent) 50%, var(--line));
      cursor: pointer;
      opacity: 0.34;
    }
    .timeline-block:hover { opacity: 0.7; }
    .timeline-block.active { background: var(--accent); opacity: 1; }
    .timeline-now {
      position: absolute;
      top: 0;
      bottom: 0;
      width: 2px;
      background: var(--accent-dark);
      pointer-events: none;
    }
    .legend { display: flex; flex-wrap: wrap; gap: 12px; color: var(--muted); font-size: 12px; margin-top: 10px; }
    .legend span::before { content: ""; display: inline-block; width: 11px; height: 11px; border-radius: 999px; margin-right: 6px; vertical-align: -1px; }
    .legend .route::before { background: var(--accent); }
    .legend .done::before { background: var(--ok); }
    .legend .gate::before { background: #243f46; }
    .legend .dorm::before { background: #fff; border: 1px solid var(--line); }
    .empty { color: var(--muted); line-height: 1.6; padding: 12px; border: 1px dashed var(--line); border-radius: var(--radius); }
    @media (max-width: 1180px) {
      .topbar, .workspace, .lower-grid { grid-template-columns: 1fr; }
      .workspace { display: block; }
      .content-panel { margin-top: 14px; }
    }
    @media (max-width: 720px) {
      .page { padding: 12px; }
      .metrics, .side-summary, .detail-grid { grid-template-columns: 1fr; }
      .playbar { grid-template-columns: 1fr; }
      #campus-map { min-height: 360px; }
    }
  </style>
</head>
<body>
  <main class="page">
    <section class="topbar">
      <div class="panel hero">
        <div class="eyebrow">__MODE_LABEL__</div>
        <h1>校园外卖配送演示</h1>
        <p class="subtitle" id="subtitle"></p>
        <div class="metrics" id="metrics"></div>
      </div>
      <div class="panel side-summary" id="side-summary"></div>
    </section>

    <section class="workspace">
      <div class="panel map-panel">
        <div class="panel-head">
          <h2>路径动画</h2>
          <div class="toolbar">
            <button id="filter-all" class="active">全部</button>
            <button id="filter-peak">高峰</button>
          </div>
        </div>
        <div class="map-wrap">
          <svg id="campus-map" preserveAspectRatio="xMidYMid meet"></svg>
          <div class="map-status">
            <div class="status-main" id="status-main">等待选择批次</div>
            <div class="status-sub" id="status-sub"></div>
          </div>
        </div>
        <div class="playbar">
          <button id="play-button" class="primary">播放</button>
          <button id="reset-button">重置</button>
          <input id="progress-input" type="range" min="0" max="1000" value="0" />
          <div class="speed-group">
            <button data-speed="0.75">0.75x</button>
            <button data-speed="1" class="active">1x</button>
            <button data-speed="1.5">1.5x</button>
            <button data-speed="2">2x</button>
          </div>
        </div>
        <div class="timeline" id="timeline"></div>
        <div class="legend">
          <span class="route">当前路线</span>
          <span class="done">已送达</span>
          <span class="gate">校门</span>
          <span class="dorm">宿舍楼 / 路口</span>
        </div>
      </div>

      <div class="panel content-panel">
        <div class="tabs">
          <button id="tab-batches" class="active">批次</button>
          <button id="tab-detail">详情</button>
          <button id="tab-decisions">决策</button>
        </div>
        <div id="batches-view">
          <div class="search-row">
            <input id="assignment-search" placeholder="搜索骑手、订单、宿舍" />
            <button id="focus-peak">高峰首单</button>
          </div>
          <div class="assignment-list" id="assignment-list"></div>
        </div>
        <div id="detail-view" hidden>
          <h2 id="detail-title">批次详情</h2>
          <div class="detail-grid" id="detail-grid"></div>
          <table>
            <thead>
              <tr>
                <th>订单</th>
                <th>宿舍</th>
                <th>到达</th>
                <th>送达</th>
                <th>余量</th>
              </tr>
            </thead>
            <tbody id="detail-orders"></tbody>
          </table>
        </div>
        <div id="decisions-view" hidden>
          <div class="decision-list" id="decision-list"></div>
        </div>
      </div>
    </section>

    <section class="lower-grid">
      <div class="panel">
        <div class="panel-head">
          <h2>满载快照</h2>
          <div class="metric-label" id="snapshot-label"></div>
        </div>
        <div class="snapshot-list" id="snapshot-list"></div>
        <table>
          <thead>
            <tr>
              <th>骑手</th>
              <th>区间</th>
              <th>订单</th>
              <th>顺序</th>
            </tr>
          </thead>
          <tbody id="snapshot-active"></tbody>
        </table>
      </div>
      <div class="panel">
        <div class="panel-head">
          <h2>演示结果</h2>
          <div class="metric-label">当前选择</div>
        </div>
        <div class="detail-grid" id="presentation-grid"></div>
      </div>
    </section>
  </main>

  <script>
    const reportData = __DATA_JSON__;
    const modeLabel = "__MODE_LABEL__";
    const state = {
      filter: "all",
      tab: "batches",
      selectedAssignmentIndex: null,
      selectedSnapshotIndex: 0,
      progress: 0,
      playing: false,
      speed: 1,
      rafId: null,
      lastFrame: null,
      query: "",
    };

    const nodeMap = new Map(reportData.campus_view.nodes.map(node => [node.id, node]));
    const assignmentByIndex = new Map(reportData.assignments.map(item => [item.assignment_index, item]));
    const bounds = computeBounds(reportData.campus_view.nodes);

    const el = {
      subtitle: document.getElementById("subtitle"),
      metrics: document.getElementById("metrics"),
      sideSummary: document.getElementById("side-summary"),
      map: document.getElementById("campus-map"),
      statusMain: document.getElementById("status-main"),
      statusSub: document.getElementById("status-sub"),
      play: document.getElementById("play-button"),
      reset: document.getElementById("reset-button"),
      progress: document.getElementById("progress-input"),
      list: document.getElementById("assignment-list"),
      search: document.getElementById("assignment-search"),
      timeline: document.getElementById("timeline"),
      detailTitle: document.getElementById("detail-title"),
      detailGrid: document.getElementById("detail-grid"),
      detailOrders: document.getElementById("detail-orders"),
      decisionList: document.getElementById("decision-list"),
      snapshotLabel: document.getElementById("snapshot-label"),
      snapshotList: document.getElementById("snapshot-list"),
      snapshotActive: document.getElementById("snapshot-active"),
      presentationGrid: document.getElementById("presentation-grid"),
    };

    function computeBounds(nodes) {
      const xs = nodes.map(node => node.x);
      const ys = nodes.map(node => node.y);
      const pad = 90;
      const minX = Math.min(...xs) - pad;
      const minY = Math.min(...ys) - pad;
      const maxX = Math.max(...xs) + pad;
      const maxY = Math.max(...ys) + pad;
      return { minX, minY, width: maxX - minX, height: maxY - minY };
    }

    function minutesToHHMM(value) {
      const total = Math.round(value);
      const hour = Math.floor(total / 60);
      const minute = total % 60;
      return `${String(hour).padStart(2, "0")}:${String(minute).padStart(2, "0")}`;
    }

    function selectedAssignment() {
      return assignmentByIndex.get(state.selectedAssignmentIndex) || null;
    }

    function routePoints(assignment) {
      return (assignment?.path_nodes || [])
        .map(nodeId => nodeMap.get(nodeId))
        .filter(Boolean)
        .map(node => ({ id: node.id, x: node.x, y: node.y }));
    }

    function routeGeometry(points) {
      if (!points.length) return { total: 1, cumulative: [0], segments: [] };
      let total = 0;
      const cumulative = [0];
      const segments = [];
      for (let index = 1; index < points.length; index += 1) {
        const from = points[index - 1];
        const to = points[index];
        const length = Math.hypot(to.x - from.x, to.y - from.y);
        total += length;
        cumulative.push(total);
        segments.push({ from, to, length, start: total - length, end: total });
      }
      return { total: Math.max(total, 1), cumulative, segments };
    }

    function positionAt(points, geometry, progress) {
      if (!points.length) return { x: 0, y: 0, nodeId: "" };
      if (points.length === 1) return { ...points[0], nodeId: points[0].id };
      const target = geometry.total * Math.min(1, Math.max(0, progress));
      const segment = geometry.segments.find(item => target <= item.end) || geometry.segments.at(-1);
      const local = segment.length ? (target - segment.start) / segment.length : 0;
      return {
        x: segment.from.x + (segment.to.x - segment.from.x) * local,
        y: segment.from.y + (segment.to.y - segment.from.y) * local,
        nodeId: local > 0.5 ? segment.to.id : segment.from.id,
      };
    }

    function deliveryProgresses(assignment, points, geometry) {
      const byOrder = new Map();
      let cursor = 0;
      for (const orderId of assignment.delivery_sequence) {
        const order = assignment.orders.find(item => item.order_id === orderId);
        if (!order) continue;
        let found = points.findIndex((point, index) => index >= cursor && point.id === order.destination);
        if (found < 0) found = points.findIndex(point => point.id === order.destination);
        if (found < 0) found = cursor;
        cursor = found;
        byOrder.set(orderId, geometry.cumulative[found] / geometry.total);
      }
      return byOrder;
    }

    function filteredAssignments() {
      const query = state.query.trim().toLowerCase();
      return reportData.assignments.filter(item => {
        const filterOk = state.filter === "all" || item.contains_peak_order;
        if (!filterOk) return false;
        if (!query) return true;
        const haystack = [
          item.courier_id,
          item.assignment_index,
          ...item.order_ids,
          ...item.delivery_sequence,
          ...item.orders.map(order => order.destination),
        ].join(" ").toLowerCase();
        return haystack.includes(query);
      });
    }

    function ensureSelection() {
      const items = filteredAssignments();
      if (!items.length) {
        state.selectedAssignmentIndex = null;
        return;
      }
      if (!items.some(item => item.assignment_index === state.selectedAssignmentIndex)) {
        state.selectedAssignmentIndex = items[0].assignment_index;
        state.progress = 0;
      }
    }

    function setAssignment(index, resetProgress = true) {
      if (!assignmentByIndex.has(index)) return;
      state.selectedAssignmentIndex = index;
      if (resetProgress) state.progress = 0;
      state.playing = false;
      state.lastFrame = null;
      renderAll();
    }

    function renderHeader() {
      const summary = reportData.summary;
      el.subtitle.textContent = `${summary.campus.toUpperCase()} ${modeLabel}，订单文件 ${summary.orders_file}。`;
      const decisionMetrics = summary.decision_count
        ? [["决策次数", summary.decision_count], ["等待决策", summary.wait_decision_count]]
        : [["高峰批次", summary.peak_assignment_count], ["满载区间", summary.full_utilization_interval_count]];
      el.metrics.innerHTML = [
        ["最少骑手", summary.minimum_couriers],
        ["订单总数", summary.order_count],
        ["出车批次", summary.assignment_count],
        ...decisionMetrics,
      ].slice(0, 4).map(metricCard).join("");
      el.sideSummary.innerHTML = [
        infoBox("高峰窗口", `${reportData.peak_window.start_hhmm} - ${reportData.peak_window.end_hhmm}`, `${reportData.peak_window.order_count} 单集中到达`),
        infoBox("峰值在岗", `${summary.max_active_couriers} / ${summary.minimum_couriers}`, `${summary.full_utilization_interval_count} 段满载区间`),
        infoBox("批次载重", `${averageLoad().toFixed(2)} kg`, "平均单次装载重量"),
        infoBox("平均订单", `${averageOrdersPerBatch().toFixed(2)} 单`, "每次出车覆盖订单"),
      ].join("");
    }

    function metricCard([label, value]) {
      return `<div class="metric"><div class="metric-label">${label}</div><div class="metric-value">${value}</div></div>`;
    }

    function infoBox(label, value, note) {
      return `<div class="info-box"><div class="metric-label">${label}</div><strong>${value}</strong><div class="status-sub">${note}</div></div>`;
    }

    function averageLoad() {
      if (!reportData.assignments.length) return 0;
      return reportData.assignments.reduce((sum, item) => sum + item.total_weight_kg, 0) / reportData.assignments.length;
    }

    function averageOrdersPerBatch() {
      if (!reportData.assignments.length) return 0;
      return reportData.assignments.reduce((sum, item) => sum + item.order_ids.length, 0) / reportData.assignments.length;
    }

    function renderAssignmentList() {
      ensureSelection();
      const items = filteredAssignments();
      el.list.innerHTML = items.length ? items.map(item => `
        <article class="assignment-card ${item.assignment_index === state.selectedAssignmentIndex ? "active" : ""}" data-assignment="${item.assignment_index}">
          <div class="card-meta">
            <span>批次 ${item.assignment_index} | 骑手 #${item.courier_id}</span>
            <span>${item.departure_hhmm} → ${item.return_hhmm}</span>
          </div>
          <div class="sequence">${item.delivery_sequence.join(" → ")}</div>
          <div class="card-meta">
            <span>${item.order_ids.length} 单 / ${item.total_weight_kg} kg</span>
            <span>${item.contains_peak_order ? "高峰相关" : "常规"}</span>
          </div>
        </article>
      `).join("") : `<div class="empty">没有匹配的批次。</div>`;
      el.list.querySelectorAll(".assignment-card").forEach(card => {
        card.addEventListener("click", () => setAssignment(Number(card.dataset.assignment)));
      });
    }

    function renderMap() {
      const assignment = selectedAssignment();
      const points = routePoints(assignment);
      const geometry = routeGeometry(points);
      const position = positionAt(points, geometry, state.progress);
      const deliveryMarks = assignment ? deliveryProgresses(assignment, points, geometry) : new Map();
      const pathPoints = points.map(point => `${point.x},${point.y}`).join(" ");
      const routeLength = geometry.total;
      const routeDone = routeLength * state.progress;
      el.map.setAttribute("viewBox", `${bounds.minX} ${bounds.minY} ${bounds.width} ${bounds.height}`);
      el.map.innerHTML = `
        <defs>
          <filter id="softShadow" x="-30%" y="-30%" width="160%" height="160%">
            <feDropShadow dx="0" dy="8" stdDeviation="8" flood-color="rgba(23,33,38,0.20)" />
          </filter>
        </defs>
        ${reportData.campus_view.edges.map(edgeMarkup).join("")}
        ${pathPoints ? `<polyline points="${pathPoints}" fill="none" stroke="rgba(23,33,38,0.12)" stroke-width="13" stroke-linecap="round" stroke-linejoin="round" />` : ""}
        ${pathPoints ? `<polyline points="${pathPoints}" fill="none" stroke="var(--accent)" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="${routeLength}" stroke-dashoffset="${routeLength - routeDone}" />` : ""}
        ${reportData.campus_view.nodes.map(nodeMarkup).join("")}
        ${assignment ? assignment.orders.map(order => stopMarkup(order, deliveryMarks)).join("") : ""}
        ${assignment ? courierMarkup(position) : ""}
      `;
      updateStatus(assignment, position, deliveryMarks);
      el.progress.value = Math.round(state.progress * 1000);
    }

    function edgeMarkup(edge) {
      const from = nodeMap.get(edge.from);
      const to = nodeMap.get(edge.to);
      return `<line x1="${from.x}" y1="${from.y}" x2="${to.x}" y2="${to.y}" stroke="rgba(23,33,38,0.20)" stroke-width="5" stroke-linecap="round" />`;
    }

    function nodeMarkup(node) {
      const isGate = node.kind === "gate";
      const isDorm = node.kind === "dorm";
      const r = isGate ? 15 : isDorm ? 10 : 6;
      const fill = isGate ? "#243f46" : isDorm ? "#fff" : "rgba(23,33,38,0.42)";
      const stroke = isDorm ? "rgba(23,33,38,0.30)" : "transparent";
      const label = isGate || isDorm ? `<text x="${node.x}" y="${node.y - r - 8}" text-anchor="middle" font-size="13" font-weight="800" fill="var(--ink)">${node.id}</text>` : "";
      return `<g><circle cx="${node.x}" cy="${node.y}" r="${r}" fill="${fill}" stroke="${stroke}" stroke-width="2" />${label}</g>`;
    }

    function stopMarkup(order, deliveryMarks) {
      const node = nodeMap.get(order.destination);
      const threshold = deliveryMarks.get(order.order_id) ?? 1;
      const done = state.progress + 0.002 >= threshold;
      const active = Math.abs(state.progress - threshold) <= 0.025;
      const fill = done ? "var(--ok)" : active ? "var(--accent)" : "#fff";
      const textColor = done || active ? "#fff" : "var(--accent-dark)";
      const stroke = done || active ? "transparent" : "var(--accent)";
      return `
        <g filter="${active ? "url(#softShadow)" : ""}">
          <circle cx="${node.x}" cy="${node.y}" r="${active ? 19 : 16}" fill="${fill}" stroke="${stroke}" stroke-width="3" />
          <text x="${node.x}" y="${node.y + 5}" text-anchor="middle" font-size="12" font-weight="850" fill="${textColor}">${order.order_id}</text>
        </g>
      `;
    }

    function courierMarkup(position) {
      return `
        <g transform="translate(${position.x} ${position.y})" filter="url(#softShadow)">
          <circle r="18" fill="var(--accent-dark)" />
          <circle r="9" fill="#fff" opacity="0.96" />
          <path d="M-7 5 L0 -8 L7 5 Z" fill="var(--accent)" />
        </g>
      `;
    }

    function updateStatus(assignment, position, deliveryMarks) {
      if (!assignment) {
        el.statusMain.textContent = "等待选择批次";
        el.statusSub.textContent = "";
        return;
      }
      const elapsed = (assignment.return_minute - assignment.departure_minute) * state.progress;
      const time = minutesToHHMM(assignment.departure_minute + elapsed);
      const delivered = assignment.orders.filter(order => state.progress + 0.002 >= (deliveryMarks.get(order.order_id) ?? 1));
      const next = assignment.orders.find(order => state.progress + 0.002 < (deliveryMarks.get(order.order_id) ?? 1));
      el.statusMain.textContent = next
        ? `${time} 正在前往 ${next.destination}`
        : `${time} 正在返回校门`;
      el.statusSub.textContent = `批次 ${assignment.assignment_index}，骑手 #${assignment.courier_id}，已送达 ${delivered.length}/${assignment.orders.length} 单，当前位置 ${position.nodeId || "路径中"}`;
    }

    function renderDetails() {
      const assignment = selectedAssignment();
      if (!assignment) {
        el.detailTitle.textContent = "批次详情";
        el.detailGrid.innerHTML = "";
        el.detailOrders.innerHTML = "";
        return;
      }
      const points = routePoints(assignment);
      const geometry = routeGeometry(points);
      const deliveryMarks = deliveryProgresses(assignment, points, geometry);
      el.detailTitle.textContent = `批次 ${assignment.assignment_index} | 骑手 #${assignment.courier_id}`;
      el.detailGrid.innerHTML = [
        ["出发 / 返回", `${assignment.departure_hhmm} / ${assignment.return_hhmm}`],
        ["订单 / 重量", `${assignment.order_ids.length} 单 / ${assignment.total_weight_kg} kg`],
        ["配送顺序", assignment.delivery_sequence.join(" → ")],
        ["安全余量", `${assignment.slack_minute} min`],
        ["最晚出发", `${assignment.latest_departure_hhmm} (${assignment.latest_departure_minute.toFixed(2)})`],
        ["路径节点", assignment.path_nodes.join(" → "), "wide"],
      ].map(([label, value, wide]) => `
        <div class="detail-item ${wide ? "wide" : ""}">
          <div class="metric-label">${label}</div>
          <div class="detail-value">${value}</div>
        </div>
      `).join("");
      el.detailOrders.innerHTML = assignment.orders.map(order => {
        const progress = deliveryMarks.get(order.order_id) ?? 1;
        const done = state.progress + 0.002 >= progress;
        const active = Math.abs(state.progress - progress) <= 0.025;
        return `
          <tr class="${done ? "done" : ""} ${active ? "active-stop" : ""}">
            <td>${order.order_id}</td>
            <td>${order.destination}</td>
            <td>${order.arrival_hhmm}</td>
            <td>${order.delivered_hhmm}</td>
            <td>${order.slack_after_delivery_minute} min</td>
          </tr>
        `;
      }).join("");
    }

    function renderTimeline() {
      const assignments = reportData.assignments;
      if (!assignments.length) {
        el.timeline.innerHTML = "";
        return;
      }
      const minTime = Math.min(...assignments.map(item => item.departure_minute));
      const maxTime = Math.max(...assignments.map(item => item.return_minute));
      const span = Math.max(maxTime - minTime, 1);
      const selected = selectedAssignment();
      const now = selected ? selected.departure_minute + (selected.return_minute - selected.departure_minute) * state.progress : minTime;
      el.timeline.innerHTML = assignments.map(item => {
        const left = ((item.departure_minute - minTime) / span) * 100;
        const width = Math.max(((item.return_minute - item.departure_minute) / span) * 100, 0.35);
        return `<button class="timeline-block ${item.assignment_index === state.selectedAssignmentIndex ? "active" : ""}" data-assignment="${item.assignment_index}" style="left:${left}%;width:${width}%" title="批次 ${item.assignment_index}"></button>`;
      }).join("") + `<div class="timeline-now" style="left:${((now - minTime) / span) * 100}%"></div>`;
      el.timeline.querySelectorAll(".timeline-block").forEach(block => {
        block.addEventListener("click", () => setAssignment(Number(block.dataset.assignment)));
      });
    }

    function renderPresentation() {
      const assignment = selectedAssignment();
      const summary = reportData.summary;
      const peakIds = new Set(reportData.peak_window.order_ids);
      const selectedPeakOrders = assignment ? assignment.order_ids.filter(id => peakIds.has(id)).length : 0;
      const rows = [
        ["最终最少骑手", `${summary.minimum_couriers} 人`],
        ["总出车批次", `${summary.assignment_count} 次`],
        ["高峰窗口", `${reportData.peak_window.start_hhmm} - ${reportData.peak_window.end_hhmm}`],
        ["高峰订单数", `${reportData.peak_window.order_count} 单`],
        ["当前批次覆盖高峰单", `${selectedPeakOrders} 单`],
        ["演示批次", assignment ? `#${assignment.assignment_index} 骑手 #${assignment.courier_id}` : "-"],
      ];
      if (summary.lookahead_window_minutes !== undefined) {
        rows.push(
          ["前瞻池", `${summary.lookahead_window_minutes} 分钟 / ${summary.lookahead_order_limit} 单`],
          ["Seed / 候选池", `${summary.seed_limit} / ${summary.candidate_pool_size}`],
          ["发车阈值", `收益 ${summary.wait_gain_threshold} / 压力 ${summary.dispatch_pressure_threshold}`],
        );
      }
      el.presentationGrid.innerHTML = rows.map(([label, value]) => `
        <div class="detail-item">
          <div class="metric-label">${label}</div>
          <div class="detail-value">${value}</div>
        </div>
      `).join("");
    }

    function renderSnapshots() {
      const snapshots = reportData.utilization?.snapshots || [];
      el.snapshotLabel.textContent = snapshots.length ? `${snapshots.length} 个可选快照` : "无满载快照";
      if (!snapshots.length) {
        el.snapshotList.innerHTML = `<div class="empty">当前结果中没有全员同时在外的区间。</div>`;
        el.snapshotActive.innerHTML = "";
        return;
      }
      if (state.selectedSnapshotIndex >= snapshots.length) state.selectedSnapshotIndex = 0;
      el.snapshotList.innerHTML = snapshots.map((snapshot, index) => `
        <button class="${index === state.selectedSnapshotIndex ? "active" : ""}" data-snapshot="${index}">${snapshot.snapshot_hhmm}</button>
      `).join("");
      el.snapshotList.querySelectorAll("button").forEach(button => {
        button.addEventListener("click", () => {
          state.selectedSnapshotIndex = Number(button.dataset.snapshot);
          renderSnapshots();
        });
      });
      const selected = snapshots[state.selectedSnapshotIndex];
      el.snapshotActive.innerHTML = selected.active_assignments.map(item => `
        <tr>
          <td>#${item.courier_id}</td>
          <td>${item.departure_hhmm} - ${item.return_hhmm}</td>
          <td>${item.order_ids.join(", ")}</td>
          <td>${item.delivery_sequence.join(" → ")}</td>
        </tr>
      `).join("");
    }

    function renderDecisions() {
      const decisions = reportData.decisions || [];
      if (!decisions.length) {
        el.decisionList.innerHTML = `<div class="empty">离线报告没有实时等待决策流。</div>`;
        return;
      }
      el.decisionList.innerHTML = decisions.slice(0, 260).map((decision, index) => `
        <article class="decision-card ${decision.assignment_index === state.selectedAssignmentIndex ? "active" : ""}" data-assignment="${decision.assignment_index || ""}">
          <div class="card-meta">
            <span>${decision.decision_hhmm} | ${decision.action === "dispatch" ? "发车" : "等待"}</span>
            <span>${decision.courier_id ? `骑手 #${decision.courier_id}` : ""}</span>
          </div>
          <div class="sequence">${decision.selected_sequence.length ? decision.selected_sequence.join(" → ") : decision.selected_order_ids.join(", ")}</div>
          <div class="status-sub">${decision.reason}</div>
        </article>
      `).join("");
      el.decisionList.querySelectorAll(".decision-card").forEach(card => {
        card.addEventListener("click", () => {
          if (card.dataset.assignment) setAssignment(Number(card.dataset.assignment));
        });
      });
    }

    function setTab(tab) {
      state.tab = tab;
      document.getElementById("tab-batches").classList.toggle("active", tab === "batches");
      document.getElementById("tab-detail").classList.toggle("active", tab === "detail");
      document.getElementById("tab-decisions").classList.toggle("active", tab === "decisions");
      document.getElementById("batches-view").hidden = tab !== "batches";
      document.getElementById("detail-view").hidden = tab !== "detail";
      document.getElementById("decisions-view").hidden = tab !== "decisions";
    }

    function setFilter(filter) {
      state.filter = filter;
      document.getElementById("filter-all").classList.toggle("active", filter === "all");
      document.getElementById("filter-peak").classList.toggle("active", filter === "peak");
      state.progress = 0;
      renderAll();
    }

    function animationStep(timestamp) {
      if (!state.playing) return;
      if (!state.lastFrame) state.lastFrame = timestamp;
      const delta = timestamp - state.lastFrame;
      state.lastFrame = timestamp;
      const assignment = selectedAssignment();
      const duration = assignment ? Math.max(3500, Math.min(16000, (assignment.return_minute - assignment.departure_minute) * 900)) : 6000;
      state.progress = Math.min(1, state.progress + (delta * state.speed) / duration);
      renderMap();
      renderDetails();
      renderTimeline();
      renderPresentation();
      if (state.progress >= 1) {
        state.playing = false;
        state.lastFrame = null;
        el.play.textContent = "播放";
        return;
      }
      state.rafId = requestAnimationFrame(animationStep);
    }

    function togglePlay() {
      if (!selectedAssignment()) return;
      state.playing = !state.playing;
      el.play.textContent = state.playing ? "暂停" : "播放";
      if (state.playing) {
        state.lastFrame = null;
        state.rafId = requestAnimationFrame(animationStep);
      } else if (state.rafId) {
        cancelAnimationFrame(state.rafId);
      }
    }

    function renderAll() {
      ensureSelection();
      renderAssignmentList();
      renderMap();
      renderDetails();
      renderTimeline();
      renderPresentation();
      renderSnapshots();
      renderDecisions();
      el.play.textContent = state.playing ? "暂停" : "播放";
    }

    document.getElementById("filter-all").addEventListener("click", () => setFilter("all"));
    document.getElementById("filter-peak").addEventListener("click", () => setFilter("peak"));
    document.getElementById("tab-batches").addEventListener("click", () => setTab("batches"));
    document.getElementById("tab-detail").addEventListener("click", () => setTab("detail"));
    document.getElementById("tab-decisions").addEventListener("click", () => setTab("decisions"));
    document.getElementById("focus-peak").addEventListener("click", () => {
      const item = reportData.assignments.find(row => row.contains_peak_order) || reportData.assignments[0];
      if (item) setAssignment(item.assignment_index);
    });
    el.search.addEventListener("input", event => {
      state.query = event.target.value;
      renderAll();
    });
    el.play.addEventListener("click", togglePlay);
    el.reset.addEventListener("click", () => {
      state.progress = 0;
      state.playing = false;
      state.lastFrame = null;
      renderAll();
    });
    el.progress.addEventListener("input", event => {
      state.progress = Number(event.target.value) / 1000;
      state.playing = false;
      renderAll();
    });
    document.querySelectorAll("[data-speed]").forEach(button => {
      button.addEventListener("click", () => {
        state.speed = Number(button.dataset.speed);
        document.querySelectorAll("[data-speed]").forEach(item => item.classList.toggle("active", item === button));
      });
    });

    renderHeader();
    setTab("batches");
    renderAll();
  </script>
</body>
</html>
"""

    return (
        html.replace("__TITLE__", title)
        .replace("__DATA_JSON__", data_json)
        .replace("__ACCENT__", accent)
        .replace("__ACCENT_DARK__", accent_dark)
        .replace("__TINT__", tint)
        .replace("__MODE_LABEL__", mode_label)
    )
