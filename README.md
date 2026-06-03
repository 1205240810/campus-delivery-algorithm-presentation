# Campus Delivery Algorithm Presentation

这是校园外卖最小配送人员问题的完整分享版，包含算法后端代码、数据、脚本、结果输出、HTML 汇报和 PDF。

## 在线/本地打开方式

- 打开 `index.html` 查看 HTML 汇报。
- 鼠标或触屏点击页面右半边：下一页。
- 鼠标或触屏点击页面左半边：上一页。
- 目录页、结果页和前端展示入口可以直接点击跳转。

不需要安装依赖，不需要启动服务器。

## 内容结构

- `index.html`：主汇报 HTML。
- `src/campus_delivery/`：核心算法后端代码，包括建图、订单读取、离线调度、在线调度和基线策略。
- `scripts/`：求解、预计算、报告导出、可视化页面生成脚本。
- `tests/`：调度逻辑单元测试。
- `data/raw/orders/`：原始订单数据。
- `data/raw/problem_statement/`：题目原始文档。
- `docs/`：算法设计分析、派单逻辑复核和报告框架文档。
- `outputs/`：保留的关键计算结果和可视化输出。
- `frontends/offline/`：离线结果展示页和对应 JSON 数据。
- `frontends/online/`：在线策略展示页和对应 JSON 数据。
- `frontends/compare/`：离线/在线对比展示页和对应 JSON 数据。
- `pdf/校园外卖最小配送人员问题-详细汇报优化版.pdf`：视觉保底 PDF。
- `pdf/校园外卖最小配送人员问题-详细汇报打印版-可点击.pdf`：备用可点击 PDF。
- `build_deck.mjs`：HTML 汇报生成脚本。
- `build_visual_pdf.py`：视觉版 PDF 生成脚本。
- `ppt-cover.png` / `ppt-tail.png`：封面与尾页图片。

## 去重说明

没有上传以下重复或中间产物：

- `.DS_Store`
- `preview/` 预览截图
- `pdf_visual_pages/` PDF 制作用逐页截图
- `debug/` 调试截图
- 压缩包
- 旧版重复 PDF

## 运行提示

后端代码主要使用 Python 标准库。可以用下面的方式运行测试：

```bash
python3 -m unittest discover -s tests
```

示例运行离线求解：

```bash
python3 scripts/run_offline_solver.py --campus npu --orders data/raw/orders/npu-monday.txt
```
