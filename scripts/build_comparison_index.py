from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "outputs" / "comparison_reports"
OUTPUT_PATH = REPORT_DIR / "index.html"


def collect_reports() -> list[dict]:
    reports = []
    for path in sorted(REPORT_DIR.glob("*_compare_report.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        summary = data["summary"]
        reports.append(
            {
                "html_name": path.with_suffix(".html").name,
                "campus": summary["campus"],
                "orders_file": summary["orders_file"],
                "order_count": summary["order_count"],
                "offline": summary["offline_couriers"],
                "online": summary["online_couriers"],
                "delta": summary["delta"],
                "offline_active": data["offline"]["max_active_couriers"],
                "online_active": data["online"]["max_active_couriers"],
            }
        )
    return reports


def build_html(reports: list[dict]) -> str:
    cards = "\n".join(
        f"""
        <a class="card" href="{report['html_name']}">
          <div class="badge">{report['campus'].upper()}</div>
          <h2>{report['orders_file']}</h2>
          <p class="sub">点击进入离线与在线对比界面，查看人数、全天在岗曲线与满载快照差异。</p>
          <dl>
            <div><dt>离线人数</dt><dd>{report['offline']}</dd></div>
            <div><dt>在线人数</dt><dd>{report['online']}</dd></div>
            <div><dt>在线 - 离线</dt><dd>{report['delta']}</dd></div>
            <div><dt>订单总数</dt><dd>{report['order_count']}</dd></div>
            <div><dt>离线峰值在岗</dt><dd>{report['offline_active']}</dd></div>
            <div><dt>在线峰值在岗</dt><dd>{report['online_active']}</dd></div>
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
  <title>离线在线对比总览</title>
  <style>
    :root {{
      --bg: #f3efe8;
      --ink: #1b2a2d;
      --muted: #607075;
      --accent: #4d5d95;
      --line: rgba(27, 42, 45, 0.12);
      --panel: rgba(255, 252, 247, 0.9);
      --shadow: 0 18px 40px rgba(38, 31, 23, 0.12);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Avenir Next", "Segoe UI", "Helvetica Neue", sans-serif;
      color: var(--ink);
      background:
        radial-gradient(circle at top left, rgba(196, 87, 47, 0.12), transparent 28%),
        radial-gradient(circle at bottom right, rgba(44, 138, 98, 0.12), transparent 24%),
        linear-gradient(180deg, #fbf8f2 0%, var(--bg) 100%);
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
      background: rgba(77, 93, 149, 0.14);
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
      <h1>离线在线对比总览</h1>
      <p>这里集中展示 6 份数据在当前离线方案与当前在线方案下的结果对比。每张卡片都可以点开，查看全天在岗曲线与代表性快照。</p>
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
