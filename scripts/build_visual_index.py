from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "outputs" / "visual_reports"
OUTPUT_PATH = REPORT_DIR / "index.html"


def collect_reports() -> list[dict]:
    reports = []
    for path in sorted(REPORT_DIR.glob("*_report.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        summary = data["summary"]
        peak = data["peak_window"]
        reports.append(
            {
                "json_name": path.name,
                "html_name": path.with_suffix(".html").name,
                "campus": summary["campus"],
                "orders_file": summary["orders_file"],
                "order_count": summary["order_count"],
                "minimum_couriers": summary["minimum_couriers"],
                "max_active_couriers": summary.get("max_active_couriers", 0),
                "assignment_count": summary["assignment_count"],
                "peak_assignment_count": summary["peak_assignment_count"],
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
          <p class="sub">点击进入交互式可视化页面，查看高峰期装载方案、路径图和每个批次的送达时刻。</p>
          <dl>
            <div><dt>最少外卖员</dt><dd>{report['minimum_couriers']}</dd></div>
            <div><dt>订单总数</dt><dd>{report['order_count']}</dd></div>
            <div><dt>最大同时在岗</dt><dd>{report['max_active_couriers']}</dd></div>
            <div><dt>批次数</dt><dd>{report['assignment_count']}</dd></div>
            <div><dt>高峰窗口</dt><dd>{report['peak_range']}</dd></div>
            <div><dt>高峰窗口订单</dt><dd>{report['peak_order_count']}</dd></div>
            <div><dt>高峰相关批次</dt><dd>{report['peak_assignment_count']}</dd></div>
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
  <title>六份数据可视化总览</title>
  <style>
    :root {{
      --bg: #efe7da;
      --ink: #182528;
      --muted: #5d6b70;
      --accent: #b5522f;
      --line: rgba(24, 37, 40, 0.12);
      --panel: rgba(255, 252, 247, 0.9);
      --shadow: 0 18px 40px rgba(41, 33, 23, 0.12);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Avenir Next", "Segoe UI", "Helvetica Neue", sans-serif;
      color: var(--ink);
      background:
        radial-gradient(circle at top left, rgba(181, 82, 47, 0.16), transparent 28%),
        radial-gradient(circle at bottom right, rgba(27, 84, 88, 0.18), transparent 24%),
        linear-gradient(180deg, #f9f5ee 0%, var(--bg) 100%);
      min-height: 100vh;
    }}
    .page {{
      max-width: 1280px;
      margin: 0 auto;
      padding: 32px 24px 56px;
    }}
    .hero {{
      padding: 28px;
      border-radius: 28px;
      background: var(--panel);
      border: 1px solid var(--line);
      box-shadow: var(--shadow);
      margin-bottom: 20px;
    }}
    h1 {{
      margin: 0;
      font-size: clamp(30px, 5vw, 52px);
      line-height: 1.02;
      letter-spacing: -0.04em;
      max-width: 10ch;
    }}
    .hero p {{
      margin: 14px 0 0;
      color: var(--muted);
      max-width: 72ch;
      line-height: 1.7;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
      gap: 18px;
    }}
    .card {{
      display: block;
      text-decoration: none;
      color: inherit;
      padding: 20px;
      border-radius: 24px;
      background: var(--panel);
      border: 1px solid var(--line);
      box-shadow: var(--shadow);
      transition: transform 180ms ease, box-shadow 180ms ease;
    }}
    .card:hover {{
      transform: translateY(-3px);
      box-shadow: 0 22px 52px rgba(41, 33, 23, 0.16);
    }}
    .badge {{
      display: inline-flex;
      align-items: center;
      padding: 6px 10px;
      border-radius: 999px;
      background: rgba(181, 82, 47, 0.12);
      color: var(--accent);
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }}
    h2 {{
      margin: 14px 0 8px;
      font-size: 24px;
      line-height: 1.15;
    }}
    .sub {{
      margin: 0 0 16px;
      color: var(--muted);
      line-height: 1.6;
    }}
    dl {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px;
      margin: 0;
    }}
    dl div {{
      padding: 12px 14px;
      border-radius: 16px;
      background: rgba(255,255,255,0.76);
      border: 1px solid var(--line);
    }}
    dt {{
      font-size: 12px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--muted);
      margin-bottom: 6px;
    }}
    dd {{
      margin: 0;
      font-size: 20px;
      font-weight: 700;
    }}
    .footer {{
      margin-top: 20px;
      color: var(--muted);
      font-size: 14px;
    }}
    @media (max-width: 640px) {{
      .page {{ padding: 18px 14px 36px; }}
      dl {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <div class="page">
    <section class="hero">
      <h1>六份数据可视化总览</h1>
      <p>这里汇总了两所学校共 6 份订单数据的离线求解结果。每张卡片都可以点开进入对应的交互式本地网页，查看最少外卖员人数、高峰 10 分钟窗口、批次装载方案和校园路径图。</p>
    </section>
    <section class="grid">
      {cards}
    </section>
    <div class="footer">索引页位置：{OUTPUT_PATH}</div>
  </div>
</body>
</html>
"""


def main() -> None:
    reports = collect_reports()
    OUTPUT_PATH.write_text(build_html(reports), encoding="utf-8")
    print(f"[ok] index -> {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
