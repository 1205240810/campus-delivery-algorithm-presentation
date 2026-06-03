from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "outputs" / "online_visual_reports"
OUTPUT_PATH = REPORT_DIR / "index.html"


def collect_reports() -> list[dict]:
    reports = []
    for path in sorted(REPORT_DIR.glob("*_online_report.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        summary = data["summary"]
        peak = data["peak_window"]
        reports.append(
            {
                "html_name": path.with_suffix(".html").name,
                "campus": summary["campus"],
                "orders_file": summary["orders_file"],
                "order_count": summary["order_count"],
                "minimum_couriers": summary["minimum_couriers"],
                "decision_count": summary["decision_count"],
                "wait_count": summary["wait_decision_count"],
                "dispatch_count": summary["dispatch_decision_count"],
                "max_active_couriers": summary["max_active_couriers"],
                "peak_range": f'{peak["start_hhmm"]} - {peak["end_hhmm"]}',
                "peak_order_count": peak["order_count"],
            }
        )
    return reports


def build_html(reports: list[dict]) -> str:
    cards = "\n".join(
        f"""
        <a class="card" href="{report['html_name']}">
          <div class="badge">{report['campus'].upper()}</div>
          <h2>{report['orders_file']}</h2>
          <p class="sub">点击进入在线调度可视化页面，查看在线决策日志、配送批次与路径图。</p>
          <dl>
            <div><dt>在线最少外卖员</dt><dd>{report['minimum_couriers']}</dd></div>
            <div><dt>订单总数</dt><dd>{report['order_count']}</dd></div>
            <div><dt>决策总数</dt><dd>{report['decision_count']}</dd></div>
            <div><dt>等待次数</dt><dd>{report['wait_count']}</dd></div>
            <div><dt>发车次数</dt><dd>{report['dispatch_count']}</dd></div>
            <div><dt>最大同时在岗</dt><dd>{report['max_active_couriers']}</dd></div>
            <div><dt>高峰窗口</dt><dd>{report['peak_range']}</dd></div>
            <div><dt>高峰窗口订单</dt><dd>{report['peak_order_count']}</dd></div>
          </dl>
        </a>
        """.strip()
        for report in reports
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>六份数据在线可视化总览</title>
  <style>
    :root {{
      --bg: #edf5ef;
      --ink: #182624;
      --muted: #5a6b66;
      --accent: #2c8a62;
      --line: rgba(24, 38, 36, 0.12);
      --panel: rgba(252, 255, 252, 0.9);
      --shadow: 0 18px 40px rgba(29, 42, 34, 0.12);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Avenir Next", "Segoe UI", "Helvetica Neue", sans-serif;
      color: var(--ink);
      background:
        radial-gradient(circle at top left, rgba(44, 138, 98, 0.18), transparent 28%),
        radial-gradient(circle at bottom right, rgba(29, 90, 110, 0.16), transparent 24%),
        linear-gradient(180deg, #f8fcf9 0%, var(--bg) 100%);
      min-height: 100vh;
    }}
    .page {{ max-width: 1280px; margin: 0 auto; padding: 32px 24px 56px; }}
    .hero {{
      padding: 28px;
      border-radius: 28px;
      background: var(--panel);
      border: 1px solid var(--line);
      box-shadow: var(--shadow);
      margin-bottom: 20px;
    }}
    h1 {{ margin: 0; font-size: clamp(30px, 5vw, 52px); line-height: 1.02; letter-spacing: -0.04em; max-width: 10ch; }}
    .hero p {{ margin: 14px 0 0; color: var(--muted); max-width: 72ch; line-height: 1.7; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 18px; }}
    .card {{
      display: block;
      text-decoration: none;
      color: inherit;
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 24px;
      padding: 20px;
      box-shadow: var(--shadow);
    }}
    .badge {{
      display: inline-flex;
      padding: 6px 10px;
      border-radius: 999px;
      background: rgba(44, 138, 98, 0.14);
      color: var(--accent);
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.08em;
    }}
    h2 {{ margin: 14px 0 6px; font-size: 28px; letter-spacing: -0.03em; }}
    .sub {{ margin: 0 0 16px; color: var(--muted); line-height: 1.6; }}
    dl {{ display: grid; gap: 10px; margin: 0; }}
    dl div {{
      display: flex;
      justify-content: space-between;
      gap: 12px;
      padding: 10px 0;
      border-bottom: 1px solid var(--line);
    }}
    dt {{ color: var(--muted); }}
    dd {{ margin: 0; font-weight: 700; }}
  </style>
</head>
<body>
  <div class="page">
    <section class="hero">
      <h1>六份数据在线可视化总览</h1>
      <p>这里汇总了 6 份订单数据在在线策略下的求解结果。每张卡片都可以点开，查看在线等待/发车决策、配送批次和路径图。</p>
    </section>
    <section class="grid">
      {cards}
    </section>
  </div>
</body>
</html>"""


def main() -> None:
    reports = collect_reports()
    OUTPUT_PATH.write_text(build_html(reports), encoding="utf-8")
    print(f"[ok] index -> {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
