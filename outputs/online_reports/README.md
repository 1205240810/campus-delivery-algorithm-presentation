# Online Dispatch Workspace

这个子目录专门放在线调度部分的结果与说明，和离线展示分开。

## 当前在线策略

在线场景里，调度器在任意时刻只能看到已经到达校门的订单，不能偷看未来订单。因此我们采用一套保守的事件驱动策略：

1. 维护当前可见订单集合与骑手空闲状态。
2. 对当前可见订单，枚举小批量组合，并沿用离线部分的精确排列搜索，找出每个批次内部的最优送达顺序。
3. 对当前最优可见批次，计算它最多还能等待多久。
4. 如果存在快到极限的订单，或者当前积压明显，就立刻发车。
5. 否则先等待一段保守时间，再在新的事件点重新决策。

## 默认等待策略

- 安全等待上界：`min(当前批次最晚出发时刻, 当前所有可见订单的最晚单送出发时刻) - 当前时刻`
- 计划等待时长：`min(安全等待上界 × 0.5, 3 分钟)`
- 重新决策触发条件：
  - 新订单到达
  - 有骑手返回
  - 达到计划复核时刻

## 当前代码入口

- 在线核心模块：[src/campus_delivery/online.py](/Users/tscjj/Desktop/算法分析大作业/src/campus_delivery/online.py)
- 运行脚本：[scripts/run_online_solver.py](/Users/tscjj/Desktop/算法分析大作业/scripts/run_online_solver.py)

## 典型运行方式

```bash
python3 scripts/run_online_solver.py \
  --campus npu \
  --orders '校园外卖最小人员配送问题/校园外卖最小人员配送问题/npu-tuesday.txt' \
  --output-json outputs/online_reports/npu_tuesday_online.json
```

如果想固定骑手人数做仿真，可以补 `--couriers 24` 之类的参数。
