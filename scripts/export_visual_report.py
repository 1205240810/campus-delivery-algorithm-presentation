from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Dict, List, Tuple


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from campus_delivery import (  # noqa: E402
    find_minimum_courier_count,
    get_campus_map,
    load_orders,
    minutes_to_hhmm,
)
from campus_delivery import offline as offline_solver  # noqa: E402
from interactive_report import build_dispatch_demo_html  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export an interactive HTML report for the offline solver.")
    parser.add_argument("--campus", choices=["npu", "cdut"], required=True)
    parser.add_argument("--orders", required=True, help="path to one order file")
    parser.add_argument("--max-batch-size", type=int, default=4)
    parser.add_argument("--candidate-pool-size", type=int, default=8)
    parser.add_argument("--seed-limit", type=int, default=4)
    parser.add_argument(
        "--output-dir",
        default=str(ROOT / "outputs" / "visual_reports"),
        help="where to place the generated json/html files",
    )
    return parser.parse_args()


def find_peak_window(order_records: List[Dict[str, Any]], window_minutes: int = 10) -> Dict[str, Any]:
    records = sorted(order_records, key=lambda item: (item["arrival_minute"], item["order_id"]))
    best_start = records[0]["arrival_minute"]
    best_end = best_start + window_minutes - 1
    best_count = 0
    left = 0
    for right, record in enumerate(records):
        current_time = record["arrival_minute"]
        while records[left]["arrival_minute"] < current_time - (window_minutes - 1):
            left += 1
        count = right - left + 1
        if count > best_count:
            best_count = count
            best_start = records[left]["arrival_minute"]
            best_end = current_time
    order_ids = [
        record["order_id"]
        for record in records
        if best_start <= record["arrival_minute"] <= best_end
    ]
    return {
        "start_minute": best_start,
        "end_minute": best_end,
        "start_hhmm": minutes_to_hhmm(best_start),
        "end_hhmm": minutes_to_hhmm(best_end),
        "order_count": best_count,
        "order_ids": order_ids,
    }


def build_utilization_summary(assignments: List[Dict[str, Any]], courier_count: int) -> Dict[str, Any]:
    if not assignments:
        return {
            "max_active_couriers": 0,
            "full_utilization_interval_count": 0,
            "snapshots": [],
        }

    change_points = sorted(
        {
            float(item["departure_minute"])
            for item in assignments
        }
        | {
            float(item["return_minute"])
            for item in assignments
        }
    )

    intervals: List[Dict[str, Any]] = []
    max_active = 0
    for start, end in zip(change_points, change_points[1:]):
        active = [
            item
            for item in assignments
            if item["departure_minute"] <= start + 1e-9 and item["return_minute"] > start + 1e-9
        ]
        if not active:
            continue
        active_count = len(active)
        max_active = max(max_active, active_count)
        intervals.append(
            {
                "start_minute": start,
                "end_minute": end,
                "start_hhmm": minutes_to_hhmm(start),
                "end_hhmm": minutes_to_hhmm(end),
                "active_count": active_count,
                "courier_ids": [item["courier_id"] for item in active],
                "assignment_indices": [item["assignment_index"] for item in active],
                "active_assignments": [
                    {
                        "courier_id": item["courier_id"],
                        "assignment_index": item["assignment_index"],
                        "departure_hhmm": item["departure_hhmm"],
                        "return_hhmm": item["return_hhmm"],
                        "order_ids": item["order_ids"],
                        "delivery_sequence": item["delivery_sequence"],
                    }
                    for item in sorted(active, key=lambda row: row["courier_id"])
                ],
            }
        )

    full_intervals = [
        item for item in intervals if item["active_count"] == courier_count
    ]
    snapshots = []
    for item in full_intervals[:8]:
        snapshot_minute = item["start_minute"] + min(0.5, max(0.0, item["end_minute"] - item["start_minute"]) / 2)
        snapshots.append(
            {
                **item,
                "snapshot_minute": round(snapshot_minute, 2),
                "snapshot_hhmm": minutes_to_hhmm(snapshot_minute),
            }
        )

    return {
        "max_active_couriers": max_active,
        "full_utilization_interval_count": len(full_intervals),
        "snapshots": snapshots,
    }
def build_report_payload(args: argparse.Namespace) -> Dict[str, Any]:
    campus = get_campus_map(args.campus)
    orders = load_orders(args.orders)
    result = find_minimum_courier_count(
        campus=campus,
        orders=orders,
        max_batch_size=args.max_batch_size,
        candidate_pool_size=args.candidate_pool_size,
        seed_limit=args.seed_limit,
    )

    order_records = [
        {
            "order_id": order.order_id,
            "arrival_minute": order.arrival_minute,
            "arrival_hhmm": minutes_to_hhmm(order.arrival_minute),
            "deadline_minute": order.deadline_minute,
            "deadline_hhmm": minutes_to_hhmm(order.deadline_minute),
            "weight_kg": order.weight_kg,
            "destination": order.destination,
        }
        for order in orders
    ]
    orders_by_id = {record["order_id"]: record for record in order_records}
    peak_window = find_peak_window(order_records)
    peak_order_ids = set(peak_window["order_ids"])

    assignments: List[Dict[str, Any]] = []
    for index, assignment in enumerate(result.assignments, start=1):
        batch = assignment.batch
        delivered_orders = []
        contains_peak_order = False
        for order_id in batch.delivery_sequence:
            order_record = orders_by_id[order_id]
            delivered_minute = assignment.departure_minute + batch.delivery_offsets_minute[order_id]
            if order_id in peak_order_ids:
                contains_peak_order = True
            delivered_orders.append(
                {
                    **order_record,
                    "delivered_minute": delivered_minute,
                    "delivered_hhmm": minutes_to_hhmm(delivered_minute),
                    "delivery_offset_minute": round(batch.delivery_offsets_minute[order_id], 2),
                    "slack_after_delivery_minute": round(order_record["deadline_minute"] - delivered_minute, 2),
                }
            )

        assignments.append(
            {
                "assignment_index": index,
                "courier_id": assignment.courier_id,
                "departure_minute": assignment.departure_minute,
                "departure_hhmm": minutes_to_hhmm(assignment.departure_minute),
                "return_minute": assignment.return_minute,
                "return_hhmm": minutes_to_hhmm(assignment.return_minute),
                "duration_minute": round(assignment.return_minute - assignment.departure_minute, 2),
                "earliest_departure_minute": batch.earliest_departure_minute,
                "latest_departure_minute": round(batch.latest_departure_minute, 2),
                "latest_departure_hhmm": minutes_to_hhmm(batch.latest_departure_minute),
                "slack_minute": round(batch.slack_minute, 2),
                "total_weight_kg": round(batch.total_weight_kg, 2),
                "order_ids": list(batch.order_ids),
                "delivery_sequence": list(batch.delivery_sequence),
                "path_nodes": list(batch.path_nodes),
                "orders": delivered_orders,
                "contains_peak_order": contains_peak_order,
            }
        )

    peak_assignments = [item for item in assignments if item["contains_peak_order"]]
    courier_peak_counts: Dict[int, int] = {}
    for item in peak_assignments:
        courier_peak_counts[item["courier_id"]] = courier_peak_counts.get(item["courier_id"], 0) + 1
    utilization = build_utilization_summary(assignments, result.courier_count)
    summary = {
        "campus": campus.name,
        "orders_file": Path(args.orders).name,
        "order_count": len(orders),
        "minimum_couriers": result.courier_count,
        "assignment_count": len(assignments),
        "peak_assignment_count": len(peak_assignments),
        "max_active_couriers": utilization["max_active_couriers"],
        "full_utilization_interval_count": utilization["full_utilization_interval_count"],
        "max_batch_size": args.max_batch_size,
        "candidate_pool_size": args.candidate_pool_size,
        "seed_limit": args.seed_limit,
        "lookahead_window_minutes": offline_solver.LOOKAHEAD_WINDOW_MINUTES,
        "lookahead_order_limit": offline_solver.LOOKAHEAD_ORDER_LIMIT,
        "seed_pool_cap": offline_solver.SEED_POOL_CAP,
        "wait_gain_threshold": offline_solver.WAIT_GAIN_THRESHOLD,
        "dispatch_pressure_threshold": offline_solver.DISPATCH_PRESSURE_THRESHOLD,
        "hard_dispatch_slack_minutes": offline_solver.HARD_DISPATCH_SLACK_MINUTES,
    }

    campus_view = {
        "gate": campus.gate,
        "dorms": campus.dorms,
        "nodes": [
            {
                "id": node,
                "x": campus.node_positions[node][0],
                "y": campus.node_positions[node][1],
                "kind": "gate" if node == campus.gate else ("dorm" if node in campus.dorms else "junction"),
            }
            for node in campus.graph.nodes
        ],
        "edges": [
            {"from": u, "to": v, "weight_m": weight}
            for u, v, weight in campus.graph.edges
        ],
    }

    return {
        "summary": summary,
        "peak_window": peak_window,
        "campus_view": campus_view,
        "orders": order_records,
        "assignments": assignments,
        "courier_peak_counts": courier_peak_counts,
        "utilization": utilization,
    }


def build_html(payload: Dict[str, Any]) -> str:
    return build_dispatch_demo_html(payload, "校园外卖离线调度演示", "offline")
    data_json = json.dumps(payload, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>校园外卖离线调度演示</title>
  <style>
    :root {{
      --bg: #f5efe4;
      --panel: rgba(255, 252, 246, 0.92);
      --ink: #1d2c2f;
      --muted: #5b6a6f;
      --accent: #c4572f;
      --accent-soft: #f1c8b3;
      --line: rgba(29, 44, 47, 0.12);
      --shadow: 0 16px 48px rgba(42, 35, 26, 0.12);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Avenir Next", "Segoe UI", "Helvetica Neue", sans-serif;
      color: var(--ink);
      background:
        radial-gradient(circle at top left, rgba(196, 87, 47, 0.15), transparent 30%),
        radial-gradient(circle at top right, rgba(38, 86, 89, 0.18), transparent 28%),
        linear-gradient(180deg, #faf6ee 0%, var(--bg) 100%);
      min-height: 100vh;
    }}
    .page {{
      max-width: 1400px;
      margin: 0 auto;
      padding: 28px;
    }}
    .hero {{
      display: grid;
      grid-template-columns: 2fr 1fr;
      gap: 18px;
      margin-bottom: 18px;
    }}
    .panel {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 24px;
      box-shadow: var(--shadow);
      backdrop-filter: blur(10px);
    }}
    .hero-main {{
      padding: 26px 28px;
    }}
    .hero-side {{
      padding: 22px;
      display: grid;
      gap: 12px;
      align-content: start;
    }}
    h1, h2, h3 {{ margin: 0; font-weight: 700; }}
    h1 {{
      font-size: clamp(28px, 4vw, 44px);
      line-height: 1.02;
      letter-spacing: -0.03em;
      max-width: 12ch;
    }}
    .subtitle {{
      margin-top: 12px;
      color: var(--muted);
      max-width: 70ch;
      line-height: 1.6;
    }}
    .metrics {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 12px;
      margin-top: 22px;
    }}
    .metric {{
      padding: 14px 16px;
      border-radius: 18px;
      background: rgba(255,255,255,0.8);
      border: 1px solid var(--line);
    }}
    .metric-label {{
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--muted);
    }}
    .metric-value {{
      margin-top: 8px;
      font-size: 26px;
      font-weight: 700;
    }}
    .peak-window {{
      padding: 18px;
      border-radius: 18px;
      background: linear-gradient(135deg, rgba(196, 87, 47, 0.12), rgba(38, 86, 89, 0.12));
    }}
    .peak-window strong {{
      display: block;
      margin-top: 6px;
      font-size: 24px;
    }}
    .layout {{
      display: grid;
      grid-template-columns: 1.4fr 1fr;
      gap: 18px;
      align-items: start;
    }}
    .viz-panel {{
      padding: 18px;
      overflow: hidden;
    }}
    .control-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      margin: 14px 0 16px;
    }}
    button {{
      border: none;
      border-radius: 999px;
      padding: 10px 16px;
      font: inherit;
      cursor: pointer;
      background: rgba(29, 44, 47, 0.08);
      color: var(--ink);
      transition: transform 160ms ease, background 160ms ease;
    }}
    button:hover {{ transform: translateY(-1px); }}
    button.active {{
      background: var(--accent);
      color: white;
    }}
    .map-wrap {{
      border-radius: 18px;
      border: 1px solid var(--line);
      background: linear-gradient(180deg, rgba(255,255,255,0.92), rgba(255,248,241,0.88));
      padding: 10px;
    }}
    svg {{
      width: 100%;
      height: auto;
      display: block;
    }}
    .assignments-panel {{
      padding: 18px;
      display: grid;
      grid-template-rows: auto auto 1fr;
      gap: 14px;
      min-height: 820px;
    }}
    .assignment-list {{
      display: grid;
      gap: 10px;
      max-height: 360px;
      overflow: auto;
      padding-right: 6px;
    }}
    .assignment-card {{
      border: 1px solid var(--line);
      border-radius: 18px;
      padding: 14px;
      background: rgba(255,255,255,0.78);
      cursor: pointer;
    }}
    .assignment-card.active {{
      border-color: rgba(196, 87, 47, 0.5);
      box-shadow: inset 0 0 0 1px rgba(196, 87, 47, 0.28);
      background: rgba(255, 244, 238, 0.98);
    }}
    .assignment-card .meta {{
      display: flex;
      justify-content: space-between;
      gap: 10px;
      color: var(--muted);
      font-size: 13px;
      margin-bottom: 8px;
    }}
    .sequence {{
      font-weight: 700;
      line-height: 1.5;
    }}
    .detail-panel {{
      border-top: 1px solid var(--line);
      padding-top: 14px;
    }}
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
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 14px;
    }}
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
    .legend .gate::before {{ background: #27565a; }}
    .legend .dorm::before {{ background: #ffffff; border: 1px solid rgba(29,44,47,0.25); }}
    .peak-note {{
      color: var(--muted);
      line-height: 1.6;
      font-size: 14px;
    }}
    @media (max-width: 1100px) {{
      .hero, .layout {{ grid-template-columns: 1fr; }}
      .metrics {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .assignments-panel {{ min-height: auto; }}
    }}
    @media (max-width: 680px) {{
      .page {{ padding: 16px; }}
      .metrics {{ grid-template-columns: 1fr; }}
      .detail-grid {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <div class="page">
    <section class="hero">
      <div class="panel hero-main">
        <h1>校园外卖离线调度演示</h1>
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
          <p class="peak-note">点击任意批次，可以在左侧地图上高亮对应路线，并查看每一单的送达时刻与剩余时间。</p>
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
      <h2>满载快照</h2>
      <p class="peak-note">这里展示“当前方案下全体骑手都在外配送”的时刻。它很适合做演示，可以直观看到某一刻所有骑手分别承担的批次与订单。</p>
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
      selectedAssignmentIndex: null,
      selectedSnapshotIndex: 0,
    }};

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
    const snapshotList = document.getElementById("snapshot-list");
    const snapshotGrid = document.getElementById("snapshot-grid");
    const snapshotActive = document.getElementById("snapshot-active");
    const filterAll = document.getElementById("filter-all");
    const filterPeak = document.getElementById("filter-peak");

    const nodeMap = new Map(reportData.campus_view.nodes.map(node => [node.id, node]));

    function renderHeader() {{
      const summary = reportData.summary;
      subtitle.textContent = `${{summary.campus.toUpperCase()}} 校园，订单文件 ${{summary.orders_file}}。这里展示离线求解得到的最少外卖员人数、高峰窗口，以及每个批次的实际送达路径。`;
      metrics.innerHTML = [
        ["最少外卖员", summary.minimum_couriers],
        ["订单总数", summary.order_count],
        ["批次数", summary.assignment_count],
        ["高峰相关批次", summary.peak_assignment_count],
      ].map(([label, value]) => `
        <div class="metric">
          <div class="metric-label">${{label}}</div>
          <div class="metric-value">${{value}}</div>
        </div>
      `).join("");

      peakRange.textContent = `${{reportData.peak_window.start_hhmm}} - ${{reportData.peak_window.end_hhmm}}`;
      peakCount.textContent = `该窗口内共有 ${{reportData.peak_window.order_count}} 单到达校门。`;
      const activeCouriers = Object.keys(reportData.courier_peak_counts).length;
      peakNote.textContent = `高峰相关批次共覆盖 ${{reportData.peak_window.order_ids.length}} 个订单，涉及 ${{activeCouriers}} 名外卖员。右侧可以逐个查看这些批次的装载方案和路径。`;
      fullUtilSummary.textContent = `${{summary.max_active_couriers}} / ${{summary.minimum_couriers}} 人同时在岗`;
      fullUtilNote.textContent = `全天共有 ${{summary.full_utilization_interval_count}} 段区间达到“全员在岗”。下方快照可以直接看某一刻每个骑手各自在送什么。`;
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
        return `<line x1="${{from.x}}" y1="${{from.y}}" x2="${{to.x}}" y2="${{to.y}}" stroke="rgba(29,44,47,0.24)" stroke-width="6" stroke-linecap="round" />`;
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
        const fill = node.kind === "gate" ? "#27565a" : node.kind === "dorm" ? "#ffffff" : "rgba(29,44,47,0.35)";
        const stroke = node.kind === "dorm" ? "rgba(29,44,47,0.25)" : "transparent";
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

    filterAll.addEventListener("click", () => setFilter("all"));
    filterPeak.addEventListener("click", () => setFilter("peak"));

    renderHeader();
    ensureSelection();
    renderAssignmentList();
    renderMap();
    renderDetails();
    renderSnapshots();
  </script>
</body>
</html>
"""


def main() -> None:
    args = parse_args()
    payload = build_report_payload(args)
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    stem = f"{args.campus}_{Path(args.orders).stem}"
    json_path = output_dir / f"{stem}_report.json"
    html_path = output_dir / f"{stem}_report.html"

    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    html_path.write_text(build_html(payload), encoding="utf-8")

    print(f"[ok] json -> {json_path}")
    print(f"[ok] html -> {html_path}")


if __name__ == "__main__":
    main()
