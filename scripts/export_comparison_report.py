from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Dict


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from campus_delivery import (  # noqa: E402
    OnlineStrategyConfig,
    find_minimum_courier_count,
    find_minimum_online_courier_count,
    get_campus_map,
    load_orders,
)
from report_support import (  # noqa: E402
    build_utilization_summary,
    find_peak_window,
    serialize_assignments,
    serialize_orders,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export a comparison report for offline vs online strategies.")
    parser.add_argument("--campus", choices=["npu", "cdut"], required=True)
    parser.add_argument("--orders", required=True, help="path to one order file")
    parser.add_argument("--offline-max-batch-size", type=int, default=4)
    parser.add_argument("--offline-candidate-pool-size", type=int, default=8)
    parser.add_argument("--offline-seed-limit", type=int, default=4)
    parser.add_argument("--online-max-batch-size", type=int, default=4)
    parser.add_argument("--online-candidate-pool-size", type=int, default=8)
    parser.add_argument("--online-wait-fraction", type=float, default=0.5)
    parser.add_argument("--online-urgency-buffer-minute", type=float, default=1.0)
    parser.add_argument("--online-min-dispatch-slack-minute", type=float, default=1.0)
    parser.add_argument("--online-backlog-trigger-gap", type=int, default=2)
    parser.add_argument("--online-max-wait-cap-minute", type=float, default=3.0)
    parser.add_argument(
        "--output-dir",
        default=str(ROOT / "outputs" / "comparison_reports"),
        help="where to place the generated json/html files",
    )
    return parser.parse_args()


def _sample_assignments(assignments: list[dict]) -> list[dict]:
    peak_related = [item for item in assignments if item["contains_peak_order"]]
    source = peak_related if peak_related else assignments
    return [
        {
            "assignment_index": item["assignment_index"],
            "courier_id": item["courier_id"],
            "departure_hhmm": item["departure_hhmm"],
            "return_hhmm": item["return_hhmm"],
            "order_ids": item["order_ids"],
            "delivery_sequence": item["delivery_sequence"],
            "total_weight_kg": item["total_weight_kg"],
        }
        for item in source[:12]
    ]


def build_payload(args: argparse.Namespace) -> Dict[str, Any]:
    campus = get_campus_map(args.campus)
    orders = load_orders(args.orders)
    order_records = serialize_orders(orders)
    orders_by_id = {record["order_id"]: record for record in order_records}
    peak_window = find_peak_window(order_records)
    peak_order_ids = set(peak_window["order_ids"])

    offline_result = find_minimum_courier_count(
        campus=campus,
        orders=orders,
        max_batch_size=args.offline_max_batch_size,
        candidate_pool_size=args.offline_candidate_pool_size,
        seed_limit=args.offline_seed_limit,
    )
    online_result = find_minimum_online_courier_count(
        campus=campus,
        orders=orders,
        config=OnlineStrategyConfig(
            max_batch_size=args.online_max_batch_size,
            candidate_pool_size=args.online_candidate_pool_size,
            wait_fraction=args.online_wait_fraction,
            urgency_buffer_minute=args.online_urgency_buffer_minute,
            min_dispatch_slack_minute=args.online_min_dispatch_slack_minute,
            backlog_trigger_gap=args.online_backlog_trigger_gap,
            max_wait_cap_minute=args.online_max_wait_cap_minute,
        ),
    )

    offline_assignments = serialize_assignments(offline_result.assignments, orders_by_id, peak_order_ids)
    online_assignments = serialize_assignments(online_result.assignments, orders_by_id, peak_order_ids)
    offline_util = build_utilization_summary(offline_assignments, offline_result.courier_count)
    online_util = build_utilization_summary(online_assignments, online_result.courier_count)

    stem = f"{args.campus}_{Path(args.orders).stem}"
    offline_link = f"../visual_reports/{stem}_report.html"
    online_link = f"../online_visual_reports/{stem}_online_report.html"

    return {
        "summary": {
            "campus": campus.name,
            "orders_file": Path(args.orders).name,
            "order_count": len(orders),
            "offline_couriers": offline_result.courier_count,
            "online_couriers": online_result.courier_count,
            "delta": online_result.courier_count - offline_result.courier_count,
        },
        "peak_window": peak_window,
        "links": {
            "offline_report": offline_link,
            "online_report": online_link,
        },
        "offline": {
            "minimum_couriers": offline_result.courier_count,
            "assignment_count": len(offline_assignments),
            "peak_assignment_count": sum(1 for item in offline_assignments if item["contains_peak_order"]),
            "max_active_couriers": offline_util["max_active_couriers"],
            "full_utilization_interval_count": offline_util["full_utilization_interval_count"],
            "utilization": offline_util,
            "sample_assignments": _sample_assignments(offline_assignments),
        },
        "online": {
            "minimum_couriers": online_result.courier_count,
            "assignment_count": len(online_assignments),
            "peak_assignment_count": sum(1 for item in online_assignments if item["contains_peak_order"]),
            "max_active_couriers": online_util["max_active_couriers"],
            "full_utilization_interval_count": online_util["full_utilization_interval_count"],
            "utilization": online_util,
            "sample_assignments": _sample_assignments(online_assignments),
        },
    }


def build_html(payload: Dict[str, Any]) -> str:
    data_json = json.dumps(payload, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>离线与在线调度对比</title>
  <style>
    :root {{
      --bg: #f2efe9;
      --panel: rgba(255, 252, 247, 0.92);
      --ink: #1f2d30;
      --muted: #607074;
      --offline: #c4572f;
      --online: #2c8a62;
      --line: rgba(31, 45, 48, 0.12);
      --shadow: 0 18px 42px rgba(36, 32, 24, 0.12);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Avenir Next", "Segoe UI", "Helvetica Neue", sans-serif;
      color: var(--ink);
      background:
        radial-gradient(circle at top left, rgba(196, 87, 47, 0.12), transparent 28%),
        radial-gradient(circle at top right, rgba(44, 138, 98, 0.14), transparent 28%),
        linear-gradient(180deg, #faf7f1 0%, var(--bg) 100%);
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
      padding: 26px 28px;
      margin-bottom: 18px;
    }}
    h1, h2, h3 {{ margin: 0; font-weight: 700; }}
    h1 {{ font-size: clamp(30px, 4vw, 46px); line-height: 1.02; letter-spacing: -0.04em; max-width: 12ch; }}
    .subtitle {{ margin-top: 12px; color: var(--muted); max-width: 74ch; line-height: 1.6; }}
    .metrics {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 12px;
      margin-top: 20px;
    }}
    .metric {{
      padding: 14px 16px;
      border-radius: 18px;
      background: rgba(255,255,255,0.82);
      border: 1px solid var(--line);
    }}
    .metric-label {{ font-size: 12px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); }}
    .metric-value {{ margin-top: 8px; font-size: 26px; font-weight: 700; }}
    .control-row {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 16px; }}
    .link-button {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      border-radius: 999px;
      padding: 10px 16px;
      text-decoration: none;
      font-weight: 700;
      color: white;
    }}
    .offline-btn {{ background: var(--offline); }}
    .online-btn {{ background: var(--online); }}
    .two-col {{
      display: grid;
      grid-template-columns: 1.15fr 1fr;
      gap: 18px;
      margin-bottom: 18px;
      align-items: start;
    }}
    .section {{ padding: 18px; }}
    .legend {{ display: flex; gap: 16px; flex-wrap: wrap; margin-top: 12px; color: var(--muted); font-size: 13px; }}
    .legend span::before {{
      content: "";
      display: inline-block;
      width: 12px;
      height: 12px;
      border-radius: 999px;
      margin-right: 8px;
      vertical-align: -1px;
    }}
    .legend .offline::before {{ background: var(--offline); }}
    .legend .online::before {{ background: var(--online); }}
    .chart-wrap {{
      margin-top: 12px;
      border: 1px solid var(--line);
      border-radius: 18px;
      background: rgba(255,255,255,0.82);
      padding: 12px;
    }}
    svg {{ width: 100%; height: auto; display: block; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
    th, td {{ text-align: left; padding: 10px 8px; border-bottom: 1px solid var(--line); vertical-align: top; }}
    th {{ color: var(--muted); font-size: 12px; text-transform: uppercase; letter-spacing: 0.08em; }}
    .compare-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 18px;
      margin-bottom: 18px;
    }}
    .subcard {{
      padding: 18px;
      border: 1px solid var(--line);
      border-radius: 20px;
      background: rgba(255,255,255,0.78);
    }}
    .subhead {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 12px;
    }}
    .badge {{
      display: inline-flex;
      padding: 6px 10px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.08em;
      color: white;
    }}
    .badge.offline {{ background: var(--offline); }}
    .badge.online {{ background: var(--online); }}
    .detail-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px;
      margin: 12px 0;
    }}
    .detail-item {{
      padding: 12px;
      border-radius: 14px;
      background: rgba(255,255,255,0.8);
      border: 1px solid var(--line);
    }}
    .snapshot-buttons {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 12px 0; }}
    .snapshot-buttons button {{
      border: none;
      border-radius: 999px;
      padding: 8px 12px;
      cursor: pointer;
      background: rgba(31,45,48,0.08);
      color: var(--ink);
    }}
    .snapshot-buttons button.active.offline {{ background: var(--offline); color: white; }}
    .snapshot-buttons button.active.online {{ background: var(--online); color: white; }}
    .peak-note {{ color: var(--muted); line-height: 1.6; font-size: 14px; }}
    @media (max-width: 1100px) {{
      .two-col, .compare-grid {{ grid-template-columns: 1fr; }}
      .metrics {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    }}
    @media (max-width: 680px) {{
      .page {{ padding: 16px; }}
      .metrics, .detail-grid {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <div class="page">
    <section class="panel hero">
      <h1>离线与在线调度对比</h1>
      <p class="subtitle" id="subtitle"></p>
      <div class="metrics" id="metrics"></div>
      <div class="control-row">
        <a id="offline-link" class="link-button offline-btn" href="#">打开离线独立页</a>
        <a id="online-link" class="link-button online-btn" href="#">打开在线独立页</a>
      </div>
    </section>

    <section class="two-col">
      <div class="panel section">
        <h2>全天在岗曲线</h2>
        <p class="peak-note">这里叠加展示离线与在线在全天各时刻的同时在岗人数，方便直接观察峰值和节奏差异。</p>
        <div class="chart-wrap">
          <svg id="timeline-chart" viewBox="0 0 980 360" preserveAspectRatio="xMidYMid meet"></svg>
        </div>
        <div class="legend">
          <span class="offline">离线策略</span>
          <span class="online">在线策略</span>
        </div>
      </div>

      <div class="panel section">
        <h2>指标对照</h2>
        <table>
          <thead>
            <tr><th>指标</th><th>离线</th><th>在线</th></tr>
          </thead>
          <tbody id="metrics-table"></tbody>
        </table>
      </div>
    </section>

    <section class="compare-grid">
      <div class="panel section">
        <div class="subhead">
          <h2>离线代表快照</h2>
          <span class="badge offline">OFFLINE</span>
        </div>
        <p class="peak-note">满载快照和高峰相关批次样例，帮助观察离线策略如何利用未来信息。</p>
        <div class="snapshot-buttons" id="offline-snapshot-buttons"></div>
        <div class="detail-grid" id="offline-snapshot-grid"></div>
        <table>
          <thead>
            <tr><th>骑手</th><th>批次</th><th>执行区间</th><th>订单</th><th>顺序</th></tr>
          </thead>
          <tbody id="offline-snapshot-table"></tbody>
        </table>
        <h3 style="margin-top:18px;">高峰相关批次样例</h3>
        <table>
          <thead>
            <tr><th>批次</th><th>骑手</th><th>时段</th><th>顺序</th></tr>
          </thead>
          <tbody id="offline-sample-table"></tbody>
        </table>
      </div>

      <div class="panel section">
        <div class="subhead">
          <h2>在线代表快照</h2>
          <span class="badge online">ONLINE</span>
        </div>
        <p class="peak-note">这里对照展示在线策略在相似压力下的在岗状态与批次样例。</p>
        <div class="snapshot-buttons" id="online-snapshot-buttons"></div>
        <div class="detail-grid" id="online-snapshot-grid"></div>
        <table>
          <thead>
            <tr><th>骑手</th><th>批次</th><th>执行区间</th><th>订单</th><th>顺序</th></tr>
          </thead>
          <tbody id="online-snapshot-table"></tbody>
        </table>
        <h3 style="margin-top:18px;">高峰相关批次样例</h3>
        <table>
          <thead>
            <tr><th>批次</th><th>骑手</th><th>时段</th><th>顺序</th></tr>
          </thead>
          <tbody id="online-sample-table"></tbody>
        </table>
      </div>
    </section>
  </div>

  <script>
    const reportData = {data_json};
    const state = {{
      offlineSnapshotIndex: 0,
      onlineSnapshotIndex: 0,
    }};

    function renderHeader() {{
      const s = reportData.summary;
      document.getElementById("subtitle").textContent =
        `${{s.campus.toUpperCase()}} 校园，订单文件 ${{s.orders_file}}。这里对比当前离线最优方案与在线强基线在同一份数据上的人数、峰值与节奏差异。`;
      document.getElementById("metrics").innerHTML = [
        ["离线外卖员", s.offline_couriers],
        ["在线外卖员", s.online_couriers],
        ["在线 - 离线", s.delta],
        ["订单总数", s.order_count],
      ].map(([label, value]) => `
        <div class="metric">
          <div class="metric-label">${{label}}</div>
          <div class="metric-value">${{value}}</div>
        </div>
      `).join("");
      document.getElementById("offline-link").href = reportData.links.offline_report;
      document.getElementById("online-link").href = reportData.links.online_report;
    }}

    function renderMetricsTable() {{
      const rows = [
        ["高峰 10 分钟窗口", `${{reportData.peak_window.start_hhmm}} - ${{reportData.peak_window.end_hhmm}}`, `${{reportData.peak_window.start_hhmm}} - ${{reportData.peak_window.end_hhmm}}`],
        ["高峰窗口订单数", reportData.peak_window.order_count, reportData.peak_window.order_count],
        ["批次数", reportData.offline.assignment_count, reportData.online.assignment_count],
        ["高峰相关批次", reportData.offline.peak_assignment_count, reportData.online.peak_assignment_count],
        ["最大同时在岗", reportData.offline.max_active_couriers, reportData.online.max_active_couriers],
        ["满载区间数", reportData.offline.full_utilization_interval_count, reportData.online.full_utilization_interval_count],
      ];
      document.getElementById("metrics-table").innerHTML = rows.map(([label, left, right]) => `
        <tr><td>${{label}}</td><td>${{left}}</td><td>${{right}}</td></tr>
      `).join("");
    }}

    function buildStepPolyline(timeline, maxCount, x0, y0, width, height) {{
      if (!timeline.length) return "";
      const minMinute = Math.min(...timeline.map(item => item.start_minute));
      const maxMinute = Math.max(...timeline.map(item => item.end_minute));
      const minuteToX = (minute) => x0 + (minute - minMinute) / Math.max(1, (maxMinute - minMinute)) * width;
      const countToY = (count) => y0 + height - count / Math.max(1, maxCount) * height;
      const points = [];
      let first = true;
      for (const item of timeline) {{
        const x1 = minuteToX(item.start_minute);
        const x2 = minuteToX(item.end_minute);
        const y = countToY(item.active_count);
        if (first) {{
          points.push(`${{x1}},${{y}}`);
          first = false;
        }} else {{
          points.push(`${{x1}},${{y}}`);
        }}
        points.push(`${{x2}},${{y}}`);
      }}
      return points.join(" ");
    }}

    function renderTimelineChart() {{
      const svg = document.getElementById("timeline-chart");
      const offline = reportData.offline.utilization.timeline;
      const online = reportData.online.utilization.timeline;
      const all = [...offline, ...online];
      if (!all.length) {{
        svg.innerHTML = "";
        return;
      }}
      const maxCount = Math.max(
        reportData.offline.minimum_couriers,
        reportData.online.minimum_couriers,
        ...all.map(item => item.active_count),
      );
      const x0 = 80, y0 = 24, width = 840, height = 270;
      const offlineLine = buildStepPolyline(offline, maxCount, x0, y0, width, height);
      const onlineLine = buildStepPolyline(online, maxCount, x0, y0, width, height);
      const labels = Array.from({{ length: maxCount + 1 }}, (_, i) => i).filter(i => i === 0 || i === maxCount || i % 5 === 0);
      const yGuides = labels.map(value => {{
        const y = y0 + height - value / Math.max(1, maxCount) * height;
        return `
          <g>
            <line x1="${{x0}}" y1="${{y}}" x2="${{x0 + width}}" y2="${{y}}" stroke="rgba(31,45,48,0.08)" />
            <text x="${{x0 - 12}}" y="${{y + 4}}" text-anchor="end" font-size="12" fill="var(--muted)">${{value}}</text>
          </g>
        `;
      }}).join("");
      svg.innerHTML = `
        <rect x="0" y="0" width="980" height="360" fill="transparent"></rect>
        ${{yGuides}}
        <line x1="${{x0}}" y1="${{y0 + height}}" x2="${{x0 + width}}" y2="${{y0 + height}}" stroke="rgba(31,45,48,0.18)" />
        <polyline points="${{offlineLine}}" fill="none" stroke="var(--offline)" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" />
        <polyline points="${{onlineLine}}" fill="none" stroke="var(--online)" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" />
      `;
    }}

    function renderSnapshot(side) {{
      const data = reportData[side].utilization.snapshots || [];
      const buttons = document.getElementById(`${{side}}-snapshot-buttons`);
      const grid = document.getElementById(`${{side}}-snapshot-grid`);
      const table = document.getElementById(`${{side}}-snapshot-table`);
      const stateKey = side === "offline" ? "offlineSnapshotIndex" : "onlineSnapshotIndex";
      if (!data.length) {{
        buttons.innerHTML = "<span class='peak-note'>没有满载快照。</span>";
        grid.innerHTML = "";
        table.innerHTML = "";
        return;
      }}
      if (state[stateKey] >= data.length) state[stateKey] = 0;
      buttons.innerHTML = data.map((item, index) => `
        <button class="${{index === state[stateKey] ? `active ${{side}}` : ""}}" data-index="${{index}}">${{item.snapshot_hhmm}}</button>
      `).join("");
      buttons.querySelectorAll("button").forEach(button => {{
        button.addEventListener("click", () => {{
          state[stateKey] = Number(button.dataset.index);
          renderSnapshot(side);
        }});
      }});
      const selected = data[state[stateKey]];
      grid.innerHTML = [
        ["快照时刻", selected.snapshot_hhmm],
        ["覆盖区间", `${{selected.start_hhmm}} - ${{selected.end_hhmm}}`],
        ["在岗人数", `${{selected.active_count}} / ${{reportData[side].minimum_couriers}}`],
        ["骑手编号", selected.courier_ids.join(", ")],
      ].map(([label, value]) => `
        <div class="detail-item">
          <div class="metric-label">${{label}}</div>
          <div style="margin-top:6px;font-weight:700;line-height:1.5">${{value}}</div>
        </div>
      `).join("");
      table.innerHTML = selected.active_assignments.map(item => `
        <tr>
          <td>#${{item.courier_id}}</td>
          <td>${{item.assignment_index}}</td>
          <td>${{item.departure_hhmm}} - ${{item.return_hhmm}}</td>
          <td>${{item.order_ids.join(", ")}}</td>
          <td>${{item.delivery_sequence.join(" → ")}}</td>
        </tr>
      `).join("");
    }}

    function renderSamples(side) {{
      const table = document.getElementById(`${{side}}-sample-table`);
      table.innerHTML = reportData[side].sample_assignments.map(item => `
        <tr>
          <td>${{item.assignment_index}}</td>
          <td>#${{item.courier_id}}</td>
          <td>${{item.departure_hhmm}} - ${{item.return_hhmm}}</td>
          <td>${{item.delivery_sequence.join(" → ")}}</td>
        </tr>
      `).join("");
    }}

    renderHeader();
    renderMetricsTable();
    renderTimelineChart();
    renderSnapshot("offline");
    renderSnapshot("online");
    renderSamples("offline");
    renderSamples("online");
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
    json_path = output_dir / f"{stem}_compare_report.json"
    html_path = output_dir / f"{stem}_compare_report.html"

    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    html_path.write_text(build_html(payload), encoding="utf-8")

    print(f"[ok] json -> {json_path}")
    print(f"[ok] html -> {html_path}")


if __name__ == "__main__":
    main()
