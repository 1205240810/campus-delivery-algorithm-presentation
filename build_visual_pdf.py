from __future__ import annotations

from pathlib import Path

from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas


ROOT = Path(__file__).resolve().parent
PAGE_DIR = ROOT / "pdf_visual_pages"
OUT = ROOT / "pdf" / "校园外卖最小配送人员问题-详细汇报优化版.pdf"

PAGE_W = 1920
PAGE_H = 1080


def add_portal_links(pdf: canvas.Canvas, slide_no: int) -> None:
    if slide_no != 42:
        return

    # The visual-safe PDF is image based, so add transparent link rectangles on
    # the portal cards to keep the most important frontend jump points usable.
    top = 230
    left = 96
    gap = 28
    width = (1540 - 2 * gap) / 3
    height = 260
    y1 = PAGE_H - top - height
    y2 = PAGE_H - top
    links = [
        "frontends/offline/index.html",
        "frontends/online/index.html",
        "frontends/compare/index.html",
    ]
    for i, href in enumerate(links):
        x1 = left + i * (width + gap)
        x2 = x1 + width
        pdf.linkURL(href, (x1, y1, x2, y2), relative=0, thickness=0)


def main() -> None:
    images = sorted(PAGE_DIR.glob("slide-*.png"))
    if not images:
        raise SystemExit(f"No slide images found in {PAGE_DIR}")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    pdf = canvas.Canvas(str(OUT), pagesize=(PAGE_W, PAGE_H))
    pdf.setTitle("校园外卖最小配送人员问题-详细汇报优化版")

    for index, image_path in enumerate(images, start=1):
        pdf.drawImage(
            ImageReader(str(image_path)),
            0,
            0,
            width=PAGE_W,
            height=PAGE_H,
            preserveAspectRatio=False,
            mask="auto",
        )
        add_portal_links(pdf, index)
        pdf.showPage()

    pdf.save()
    print(OUT)


if __name__ == "__main__":
    main()
