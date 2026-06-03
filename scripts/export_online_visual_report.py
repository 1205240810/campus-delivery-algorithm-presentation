from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Dict, List


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from campus_delivery import (  # noqa: E402
    OnlineStrategyConfig,
    find_minimum_online_courier_count,
    get_campus_map,
    load_orders,
    minutes_to_hhmm,
)
from report_support import (  # noqa: E402
    build_campus_view,
    build_utilization_summary,
    find_peak_window,
    serialize_assignments,
    serialize_orders,
)
from interactive_report import build_dispatch_demo_html  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export an interactive HTML report for the online solver.")
    parser.add_argument("--campus", choices=["npu", "cdut"], required=True)
    parser.add_argument("--orders", required=True, help="path to one order file")
    parser.add_argument("--max-batch-size", type=int, default=4)
    parser.add_argument("--candidate-pool-size", type=int, default=8)
    parser.add_argument("--wait-fraction", type=float, default=0.5)
    parser.add_argument("--urgency-buffer-minute", type=float, default=1.0)
    parser.add_argument("--min-dispatch-slack-minute", type=float, default=1.0)
    parser.add_argument("--backlog-trigger-gap", type=int, default=2)
    parser.add_argument("--max-wait-cap-minute", type=float, default=3.0)
    parser.add_argument(
        "--output-dir",
        default=str(ROOT / "outputs" / "online_visual_reports"),
        help="where to place the generated json/html files",
    )
    return parser.parse_args()


def build_payload(args: argparse.Namespace) -> Dict[str, Any]:
    campus = get_campus_map(args.campus)
    orders = load_orders(args.orders)
    strategy = OnlineStrategyConfig(
        max_batch_size=args.max_batch_size,
        candidate_pool_size=args.candidate_pool_size,
        wait_fraction=args.wait_fraction,
        urgency_buffer_minute=args.urgency_buffer_minute,
        min_dispatch_slack_minute=args.min_dispatch_slack_minute,
        backlog_trigger_gap=args.backlog_trigger_gap,
        max_wait_cap_minute=args.max_wait_cap_minute,
    )
    result = find_minimum_online_courier_count(
        campus=campus,
        orders=orders,
        config=strategy,
    )

    order_records = serialize_orders(orders)
    orders_by_id = {record["order_id"]: record for record in order_records}
    peak_window = find_peak_window(order_records)
    peak_order_ids = set(peak_window["order_ids"])
    assignments = serialize_assignments(result.assignments, orders_by_id, peak_order_ids)
    peak_assignments = [item for item in assignments if item["contains_peak_order"]]
    courier_peak_counts: Dict[int, int] = {}
    for item in peak_assignments:
        courier_peak_counts[item["courier_id"]] = courier_peak_counts.get(item["courier_id"], 0) + 1
    utilization = build_utilization_summary(assignments, result.courier_count)

    decisions: List[Dict[str, Any]] = []
    dispatch_counter = 0
    for decision in result.decisions:
        assignment_index = None
        if decision.action == "dispatch":
            dispatch_counter += 1
            assignment_index = dispatch_counter
        decisions.append(
            {
                "decision_time": decision.decision_time,
                "decision_hhmm": minutes_to_hhmm(decision.decision_time),
                "action": decision.action,
                "courier_id": decision.courier_id,
                "pending_order_ids": list(decision.pending_order_ids),
                "selected_order_ids": list(decision.selected_order_ids),
                "selected_sequence": list(decision.selected_sequence),
                "planned_review_time": decision.planned_review_time,
                "planned_review_hhmm": (
                    minutes_to_hhmm(decision.planned_review_time)
                    if decision.planned_review_time is not None
                    else None
                ),
                "reason": decision.reason,
                "assignment_index": assignment_index,
            }
        )

    wait_count = sum(1 for item in decisions if item["action"] == "wait")
    dispatch_count = sum(1 for item in decisions if item["action"] == "dispatch")
    summary = {
        "campus": campus.name,
        "orders_file": Path(args.orders).name,
        "order_count": len(orders),
        "minimum_couriers": result.courier_count,
        "assignment_count": len(assignments),
        "peak_assignment_count": len(peak_assignments),
        "max_active_couriers": utilization["max_active_couriers"],
        "full_utilization_interval_count": utilization["full_utilization_interval_count"],
        "decision_count": len(decisions),
        "wait_decision_count": wait_count,
        "dispatch_decision_count": dispatch_count,
        "max_batch_size": args.max_batch_size,
        "candidate_pool_size": args.candidate_pool_size,
        "wait_fraction": args.wait_fraction,
        "urgency_buffer_minute": args.urgency_buffer_minute,
        "max_wait_cap_minute": args.max_wait_cap_minute,
    }

    return {
        "summary": summary,
        "peak_window": peak_window,
        "campus_view": build_campus_view(campus),
        "orders": order_records,
        "assignments": assignments,
        "decisions": decisions,
        "courier_peak_counts": courier_peak_counts,
        "utilization": utilization,
    }


def build_html(payload: Dict[str, Any]) -> str:
    return build_dispatch_demo_html(payload, "校园外卖在线调度演示", "online")
    data_json = json.dumps(payload, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>校园外卖在线调度演示</title>
  <style>
    :root {{
      --bg: #eef4ef;
      --panel: rgba(251, 255, 251, 0.92);
      --ink: #172826;
      --muted: #5b6d68;
      --accent: #2c8a62;
      --accent-soft: #b9e4d1;
      --line: rgba(23, 40, 38, 0.12);
      --shadow: 0 16px 48px rgba(28, 44, 36, 0.12);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Avenir Next", "Segoe UI", "Helvetica Neue", sans-serif;
      color: var(--ink);
      background:
        radial-gradient(circle at top left, rgba(44, 138, 98, 0.16), transparent 30%),
        radial-gradient(circle at top right, rgba(34, 84, 103, 0.14), transparent 28%),
        linear-gradient(180deg, #f7fbf7 0%, var(--bg) 100%);
      min-height: 100vh;
    }}
    .page {{ max-width: 1440px; margin: 0 auto; padding: 28px; }}
    .panel {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 24px;
      box-shadow: var(--shadow);
      backdrop-filter: blur(10px);
    }}
    .hero {{
      display: grid;
      grid-template-columns: 2fr 1fr;
      gap: 18px;
      margin-bottom: 18px;
    }}
    .hero-main {{ padding: 26px 28px; }}
    .hero-side {{ padding: 22px; display: grid; gap: 12px; align-content: start; }}
    h1, h2, h3 {{ margin: 0; font-weight: 700; }}
    h1 {{ font-size: clamp(28px, 4vw, 44px); line-height: 1.02; letter-spacing: -0.03em; max-width: 12ch; }}
    .subtitle {{ margin-top: 12px; color: var(--muted); max-width: 70ch; line-height: 1.6; }}
    .metrics {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 12px;
      margin-top: 22px;
    }}
    .metric {{
      padding: 14px 16px;
      border-radius: 18px;
      background: rgba(255,255,255,0.82);
      border: 1px solid var(--line);
    }}
    .metric-label {{ font-size: 12px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); }}
    .metric-value {{ margin-top: 8px; font-size: 26px; font-weight: 700; }}
    .peak-window {{
      padding: 18px;
      border-radius: 18px;
      background: linear-gradient(135deg, rgba(44, 138, 98, 0.12), rgba(34, 84, 103, 0.12));
    }}
    .peak-window strong {{ display: block; margin-top: 6px; font-size: 24px; }}
    .layout {{
      display: grid;
      grid-template-columns: 1.4fr 1fr;
      gap: 18px;
      align-items: start;
    }}
    .viz-panel {{ padding: 18px; overflow: hidden; }}
    .assignments-panel {{
      padding: 18px;
      display: grid;
      grid-template-rows: auto auto 1fr;
      gap: 14px;
      min-height: 820px;
    }}
    .assignment-list, .decision-list {{
      display: grid;
      gap: 10px;
      max-height: 360px;
      overflow: auto;
      padding-right: 6px;
    }}
    .control-row {{ display: flex; flex-wrap: wrap; gap: 10px; margin: 14px 0 16px; }}
    button {{
      border: none;
      border-radius: 999px;
      padding: 10px 16px;
      font: inherit;
      cursor: pointer;
      background: rgba(23, 40, 38, 0.08);
      color: var(--ink);
      transition: transform 160ms ease, background 160ms ease;
    }}
    button:hover {{ transform: translateY(-1px); }}
    button.active {{ background: var(--accent); color: white; }}
    .map-wrap {{
      border-radius: 18px;
      border: 1px solid var(--line);
      background: linear-gradient(180deg, rgba(255,255,255,0.94), rgba(246,253,248,0.9));
      padding: 10px;
    }}
    svg {{ width: 100%; height: auto; display: block; }}
    .assignment-card, .decision-card {{
      border: 1px solid var(--line);
      border-radius: 18px;
      padding: 14px;
      background: rgba(255,255,255,0.78);
      cursor: pointer;
    }}
    .assignment-card.active, .decision-card.active {{
      border-color: rgba(44, 138, 98, 0.5);
      box-shadow: inset 0 0 0 1px rgba(44, 138, 98, 0.28);
      background: rgba(238, 251, 244, 0.98);
    }}
    .assignment-card .meta, .decision-card .meta {{
      display: flex;
      justify-content: space-between;
      gap: 10px;
      color: var(--muted);
      font-size: 13px;
      margin-bottom: 8px;
    }}
    .sequence {{ font-weight: 700; line-height: 1.5; }}
    .detail-panel {{ border-top: 1px solid var(--line); padding-top: 14px; }}
    .detail-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px;
      margin-bottom: 12px;
    }}
    .detail-item {{
      padding: 12px;
      border-radius: 14px;
      background: rgba(255,255,255,0.8);
      border: 1px solid var(--line);
    }}
    table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
    th, td {{
      text-align: left;
      padding: 10px 8px;
      border-bottom: 1px solid var(--line);
      vertical-align: top;
    }}
    th {{
      color: var(--muted);
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
    }}
    .legend {{
      display: flex;
      gap: 16px;
      flex-wrap: wrap;
      margin-top: 10px;
      color: var(--muted);
      font-size: 13px;
    }}
    .legend span::before {{
      content: "";
      display: inline-block;
      width: 12px;
      height: 12px;
      border-radius: 999px;
      margin-right: 8px;
      vertical-align: -1px;
    }}
    .legend .route::before {{ background: var(--accent); }}
    .legend .gate::before {{ background: #215d4c; }}
    .legend .dorm::before {{ background: #ffffff; border: 1px solid rgba(23,40,38,0.25); }}
    .peak-note {{ color: var(--muted); line-height: 1.6; font-size: 14px; }}
    .decision-tag {{
      display: inline-block;
      padding: 4px 8px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.04em;
    }}
    .tag-dispatch {{ background: rgba(44, 138, 98, 0.16); color: #1f6d4d; }}
    .tag-wait {{ background: rgba(34, 84, 103, 0.12); color: #265a70; }}
    @media (max-width: 1100px) {{
      .hero, .layout {{ grid-template-columns: 1fr; }}
      .metrics {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .assignments-panel {{ min-height: auto; }}
    }}
    @media (max-width: 680px) {{
      .page {{ padding: 16px; }}
      .metrics, .detail-grid {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <div class="page">
    <section class="hero">
      <div class="panel hero-main">
        <h1>校园外卖在线调度演示</h1>
        <p class="subtitle" id="subtitle"></p>
        <div class="metrics" id="metrics"></div>
      </div>
      <div class="panel hero-side">
        <div class="peak-window">
          <div class="metric-label">高峰 10 分钟窗口</div>
          <strong id="peak-range"></strong>
          <div id="peak-count" class="peak-note"></div>
        </div>
        <div class="peak-window">
          <div class="metric-label">满载快照</div>
          <strong id="full-util-summary"></strong>
          <div id="full-util-note" class="peak-note"></div>
        </div>
        <div class="peak-note" id="peak-note"></div>
      </div>
    </section>

    <section class="layout">
      <div class="panel viz-panel">
        <h2>校园路径图</h2>
        <div class="control-row">
          <button id="filter-all" class="active">全部批次</button>
          <button id="filter-peak">只看高峰相关批次</button>
        </div>
        <div class="map-wrap">
          <svg id="campus-map" viewBox="0 0 1000 720" preserveAspectRatio="xMidYMid meet"></svg>
        </div>
        <div class="legend">
          <span class="route">当前选中批次路径</span>
          <span class="gate">校门</span>
          <span class="dorm">宿舍楼 / 路口</span>
        </div>
      </div>

      <div class="panel assignments-panel">
        <div>
          <h2>批次列表</h2>
          <p class="peak-note">在线策略下的每次出发批次。点击后可以在左侧地图高亮路线，并查看该批次的送达顺序。</p>
        </div>
        <div class="assignment-list" id="assignment-list"></div>
        <div class="detail-panel">
          <h3 id="detail-title">批次详情</h3>
          <div class="detail-grid" id="detail-grid"></div>
          <table>
            <thead>
              <tr>
                <th>订单</th>
                <th>宿舍</th>
                <th>到达</th>
                <th>送达</th>
                <th>剩余余量</th>
              </tr>
            </thead>
            <tbody id="detail-orders"></tbody>
          </table>
        </div>
      </div>
    </section>

    <section class="panel" style="margin-top:18px;padding:18px;">
      <h2>在线决策日志</h2>
      <p class="peak-note">这里记录调度器在每个事件点的判断。点击某条 `dispatch` 决策，会自动联动到对应批次。</p>
      <div class="control-row">
        <button id="decision-all" class="active">全部决策</button>
        <button id="decision-dispatch">只看发车</button>
        <button id="decision-wait">只看等待</button>
      </div>
      <div class="decision-list" id="decision-list"></div>
    </section>

    <section class="panel" style="margin-top:18px;padding:18px;">
      <h2>满载快照</h2>
      <p class="peak-note">当在线策略把所有骑手都调出去时，这里会展示那一刻各骑手分别在送哪些批次。</p>
      <div class="control-row" id="snapshot-list"></div>
      <div class="detail-grid" id="snapshot-grid"></div>
      <table>
        <thead>
          <tr>
            <th>骑手</th>
            <th>批次</th>
            <th>执行区间</th>
            <th>订单</th>
            <th>顺序</th>
          </tr>
        </thead>
        <tbody id="snapshot-active"></tbody>
      </table>
    </section>
  </div>

  <script>
    const reportData = {data_json};
    const state = {{
      filter: "all",
      decisionFilter: "all",
      selectedAssignmentIndex: null,
      selectedSnapshotIndex: 0,
      selectedDecisionKey: null,
    }};
    const nodeMap = new Map(reportData.campus_view.nodes.map(node => [node.id, node]));

    const subtitle = document.getElementById("subtitle");
    const metrics = document.getElementById("metrics");
    const peakRange = document.getElementById("peak-range");
    const peakCount = document.getElementById("peak-count");
    const fullUtilSummary = document.getElementById("full-util-summary");
    const fullUtilNote = document.getElementById("full-util-note");
    const peakNote = document.getElementById("peak-note");
    const assignmentList = document.getElementById("assignment-list");
    const mapSvg = document.getElementById("campus-map");
    const detailTitle = document.getElementById("detail-title");
    const detailGrid = document.getElementById("detail-grid");
    const detailOrders = document.getElementById("detail-orders");
    const decisionList = document.getElementById("decision-list");
    const snapshotList = document.getElementById("snapshot-list");
    const snapshotGrid = document.getElementById("snapshot-grid");
    const snapshotActive = document.getElementById("snapshot-active");
    const filterAll = document.getElementById("filter-all");
    const filterPeak = document.getElementById("filter-peak");
    const decisionAll = document.getElementById("decision-all");
    const decisionDispatch = document.getElementById("decision-dispatch");
    const decisionWait = document.getElementById("decision-wait");

    function renderHeader() {{
      const summary = reportData.summary;
      subtitle.textContent = `${{summary.campus.toUpperCase()}} 校园，订单文件 ${{summary.orders_file}}。这里展示在线策略下的最少外卖员人数、决策日志和实际配送路径。`;
      metrics.innerHTML = [
        ["最少外卖员", summary.minimum_couriers],
        ["订单总数", summary.order_count],
        ["发车批次", summary.assignment_count],
        ["决策次数", summary.decision_count],
      ].map(([label, value]) => `
        <div class="metric">
          <div class="metric-label">${{label}}</div>
          <div class="metric-value">${{value}}</div>
        </div>
      `).join("");
      peakRange.textContent = `${{reportData.peak_window.start_hhmm}} - ${{reportData.peak_window.end_hhmm}}`;
      peakCount.textContent = `该窗口内共有 ${{reportData.peak_window.order_count}} 单到达校门。`;
      peakNote.textContent = `在线决策日志中共有 ${{summary.wait_decision_count}} 次等待、${{summary.dispatch_decision_count}} 次发车。`;
      fullUtilSummary.textContent = `${{summary.max_active_couriers}} / ${{summary.minimum_couriers}} 人同时在岗`;
      fullUtilNote.textContent = `全天共有 ${{summary.full_utilization_interval_count}} 段区间达到“全员在岗”。`;
    }}

    function getFilteredAssignments() {{
      return reportData.assignments.filter(item => state.filter === "all" || item.contains_peak_order);
    }}

    function ensureSelection() {{
      const assignments = getFilteredAssignments();
      if (!assignments.length) {{
        state.selectedAssignmentIndex = null;
        return;
      }}
      if (!assignments.some(item => item.assignment_index === state.selectedAssignmentIndex)) {{
        state.selectedAssignmentIndex = assignments[0].assignment_index;
      }}
    }}

    function renderAssignmentList() {{
      ensureSelection();
      const assignments = getFilteredAssignments();
      assignmentList.innerHTML = assignments.map(item => `
        <article class="assignment-card ${{item.assignment_index === state.selectedAssignmentIndex ? "active" : ""}}" data-assignment="${{item.assignment_index}}">
          <div class="meta">
            <span>外卖员 #${{item.courier_id}}</span>
            <span>${{item.departure_hhmm}} → ${{item.return_hhmm}}</span>
          </div>
          <div class="sequence">${{item.delivery_sequence.join(" → ")}}</div>
          <div class="meta">
            <span>${{item.order_ids.length}} 单 / ${{item.total_weight_kg}} kg</span>
            <span>余量 ${{item.slack_minute}} min</span>
          </div>
        </article>
      `).join("");
      assignmentList.querySelectorAll(".assignment-card").forEach(card => {{
        card.addEventListener("click", () => {{
          state.selectedAssignmentIndex = Number(card.dataset.assignment);
          renderAssignmentList();
          renderMap();
          renderDetails();
        }});
      }});
    }}

    function renderMap() {{
      const selected = reportData.assignments.find(item => item.assignment_index === state.selectedAssignmentIndex);
      const edgeLines = reportData.campus_view.edges.map(edge => {{
        const from = nodeMap.get(edge.from);
        const to = nodeMap.get(edge.to);
        return `<line x1="${{from.x}}" y1="${{from.y}}" x2="${{to.x}}" y2="${{to.y}}" stroke="rgba(23,40,38,0.24)" stroke-width="6" stroke-linecap="round" />`;
      }}).join("");
      let routeMarkup = "";
      let stopMarkup = "";
      if (selected) {{
        const routePoints = selected.path_nodes.map(nodeId => {{
          const node = nodeMap.get(nodeId);
          return `${{node.x}},${{node.y}}`;
        }}).join(" ");
        routeMarkup = `<polyline points="${{routePoints}}" fill="none" stroke="var(--accent)" stroke-width="10" stroke-linecap="round" stroke-linejoin="round" />`;
        stopMarkup = selected.delivery_sequence.map((orderId, index) => {{
          const order = selected.orders.find(item => item.order_id === orderId);
          const node = nodeMap.get(order.destination);
          return `
            <g>
              <circle cx="${{node.x}}" cy="${{node.y}}" r="18" fill="var(--accent)" />
              <text x="${{node.x}}" y="${{node.y + 6}}" text-anchor="middle" font-size="14" fill="#fff" font-weight="700">${{index + 1}}</text>
            </g>
          `;
        }}).join("");
      }}
      const nodesMarkup = reportData.campus_view.nodes.map(node => {{
        const radius = node.kind === "gate" ? 16 : node.kind === "dorm" ? 11 : 7;
        const fill = node.kind === "gate" ? "#215d4c" : node.kind === "dorm" ? "#ffffff" : "rgba(23,40,38,0.35)";
        const stroke = node.kind === "dorm" ? "rgba(23,40,38,0.25)" : "transparent";
        const labelDy = node.kind === "gate" ? -20 : -16;
        return `
          <g>
            <circle cx="${{node.x}}" cy="${{node.y}}" r="${{radius}}" fill="${{fill}}" stroke="${{stroke}}" stroke-width="2" />
            <text x="${{node.x}}" y="${{node.y + labelDy}}" text-anchor="middle" font-size="14" fill="var(--ink)" font-weight="700">${{node.id}}</text>
          </g>
        `;
      }}).join("");
      mapSvg.innerHTML = `
        <rect x="0" y="0" width="1000" height="720" fill="transparent"></rect>
        <g transform="translate(60, 120)">
          ${{edgeLines}}
          ${{routeMarkup}}
          ${{nodesMarkup}}
          ${{stopMarkup}}
        </g>
      `;
    }}

    function renderDetails() {{
      const selected = reportData.assignments.find(item => item.assignment_index === state.selectedAssignmentIndex);
      if (!selected) {{
        detailTitle.textContent = "批次详情";
        detailGrid.innerHTML = "";
        detailOrders.innerHTML = "";
        return;
      }}
      detailTitle.textContent = `外卖员 #${{selected.courier_id}} | ${{selected.departure_hhmm}} 出发`;
      detailGrid.innerHTML = [
        ["批次订单", selected.order_ids.join(", ")],
        ["配送顺序", selected.delivery_sequence.join(" → ")],
        ["总重量", `${{selected.total_weight_kg}} kg`],
        ["回场时刻", selected.return_hhmm],
        ["最晚安全出发", `${{selected.latest_departure_hhmm}} (${{selected.latest_departure_minute.toFixed(2)}})`],
        ["本批次时间余量", `${{selected.slack_minute}} min`],
        ["路径节点", selected.path_nodes.join(" → ")],
      ].map(([label, value]) => `
        <div class="detail-item">
          <div class="metric-label">${{label}}</div>
          <div style="margin-top:6px;font-weight:700;line-height:1.5">${{value}}</div>
        </div>
      `).join("");
      detailOrders.innerHTML = selected.orders.map(order => `
        <tr>
          <td>${{order.order_id}}</td>
          <td>${{order.destination}}</td>
          <td>${{order.arrival_hhmm}}</td>
          <td>${{order.delivered_hhmm}}</td>
          <td>${{order.slack_after_delivery_minute}} min</td>
        </tr>
      `).join("");
    }}

    function getFilteredDecisions() {{
      return reportData.decisions.filter(item => state.decisionFilter === "all" || item.action === state.decisionFilter);
    }}

    function renderDecisionList() {{
      const decisions = getFilteredDecisions();
      decisionList.innerHTML = decisions.map((item, index) => `
        <article class="decision-card ${{state.selectedDecisionKey === `${{item.action}}-${{index}}` ? "active" : ""}}" data-key="${{item.action}}-${{index}}" data-assignment="${{item.assignment_index ?? ""}}">
          <div class="meta">
            <span>${{item.decision_hhmm}}</span>
            <span class="decision-tag tag-${{item.action}}">${{item.action}}</span>
          </div>
          <div class="sequence">${{item.selected_sequence.length ? item.selected_sequence.join(" → ") : "无具体批次"}}</div>
          <div class="peak-note" style="margin-top:8px;">${{item.reason}}</div>
          <div class="meta" style="margin-top:8px;">
            <span>待送 ${{item.pending_order_ids.length}} 单</span>
            <span>${{item.planned_review_hhmm ? `复核 ${{item.planned_review_hhmm}}` : (item.courier_id ? `骑手 #${{item.courier_id}}` : "-")}}</span>
          </div>
        </article>
      `).join("");
      decisionList.querySelectorAll(".decision-card").forEach(card => {{
        card.addEventListener("click", () => {{
          state.selectedDecisionKey = card.dataset.key;
          const assignment = Number(card.dataset.assignment);
          if (assignment) {{
            state.selectedAssignmentIndex = assignment;
            renderAssignmentList();
            renderMap();
            renderDetails();
          }}
          renderDecisionList();
        }});
      }});
    }}

    function renderSnapshots() {{
      const snapshots = reportData.utilization.snapshots || [];
      if (!snapshots.length) {{
        snapshotList.innerHTML = "<span class='peak-note'>当前报告没有检测到全员在岗快照。</span>";
        snapshotGrid.innerHTML = "";
        snapshotActive.innerHTML = "";
        return;
      }}
      if (state.selectedSnapshotIndex >= snapshots.length) {{
        state.selectedSnapshotIndex = 0;
      }}
      snapshotList.innerHTML = snapshots.map((snapshot, index) => `
        <button class="${{index === state.selectedSnapshotIndex ? "active" : ""}}" data-snapshot="${{index}}">
          ${{snapshot.snapshot_hhmm}}
        </button>
      `).join("");
      snapshotList.querySelectorAll("button").forEach(button => {{
        button.addEventListener("click", () => {{
          state.selectedSnapshotIndex = Number(button.dataset.snapshot);
          renderSnapshots();
        }});
      }});
      const selected = snapshots[state.selectedSnapshotIndex];
      snapshotGrid.innerHTML = [
        ["快照时刻", selected.snapshot_hhmm],
        ["覆盖区间", `${{selected.start_hhmm}} - ${{selected.end_hhmm}}`],
        ["在岗人数", `${{selected.active_count}} / ${{reportData.summary.minimum_couriers}}`],
        ["骑手编号", selected.courier_ids.join(", ")],
      ].map(([label, value]) => `
        <div class="detail-item">
          <div class="metric-label">${{label}}</div>
          <div style="margin-top:6px;font-weight:700;line-height:1.5">${{value}}</div>
        </div>
      `).join("");
      snapshotActive.innerHTML = selected.active_assignments.map(item => `
        <tr>
          <td>#${{item.courier_id}}</td>
          <td>${{item.assignment_index}}</td>
          <td>${{item.departure_hhmm}} - ${{item.return_hhmm}}</td>
          <td>${{item.order_ids.join(", ")}}</td>
          <td>${{item.delivery_sequence.join(" → ")}}</td>
        </tr>
      `).join("");
    }}

    function setFilter(nextFilter) {{
      state.filter = nextFilter;
      filterAll.classList.toggle("active", nextFilter === "all");
      filterPeak.classList.toggle("active", nextFilter === "peak");
      renderAssignmentList();
      renderMap();
      renderDetails();
    }}
    function setDecisionFilter(nextFilter) {{
      state.decisionFilter = nextFilter;
      decisionAll.classList.toggle("active", nextFilter === "all");
      decisionDispatch.classList.toggle("active", nextFilter === "dispatch");
      decisionWait.classList.toggle("active", nextFilter === "wait");
      renderDecisionList();
    }}

    filterAll.addEventListener("click", () => setFilter("all"));
    filterPeak.addEventListener("click", () => setFilter("peak"));
    decisionAll.addEventListener("click", () => setDecisionFilter("all"));
    decisionDispatch.addEventListener("click", () => setDecisionFilter("dispatch"));
    decisionWait.addEventListener("click", () => setDecisionFilter("wait"));

    renderHeader();
    ensureSelection();
    renderAssignmentList();
    renderMap();
    renderDetails();
    renderDecisionList();
    renderSnapshots();
  </script>
</body>
</html>
"""


def main() -> None:
    args = parse_args()
    payload = build_payload(args)
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    stem = f"{args.campus}_{Path(args.orders).stem}"
    json_path = output_dir / f"{stem}_online_report.json"
    html_path = output_dir / f"{stem}_online_report.html"

    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    html_path.write_text(build_html(payload), encoding="utf-8")

    print(f"[ok] json -> {json_path}")
    print(f"[ok] html -> {html_path}")


if __name__ == "__main__":
    main()
