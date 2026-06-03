from __future__ import annotations

from dataclasses import dataclass, replace
import heapq
from math import inf
from typing import Dict, List, Sequence, Tuple

from .campus_maps import CampusMap
from .offline import BatchEvaluation, CourierAssignment, generate_feasible_batches
from .orders import Order


@dataclass(frozen=True)
class OnlineStrategyConfig:
    max_batch_size: int = 4
    candidate_pool_size: int = 8
    wait_fraction: float = 0.5
    urgency_buffer_minute: float = 1.0
    min_dispatch_slack_minute: float = 1.0
    backlog_trigger_gap: int = 2
    max_wait_cap_minute: float = 3.0
    sticky_wait_mode: bool = False


@dataclass(frozen=True)
class OnlineDecision:
    decision_time: float
    action: str
    courier_id: int | None
    pending_order_ids: Tuple[str, ...]
    selected_order_ids: Tuple[str, ...]
    selected_sequence: Tuple[str, ...]
    planned_review_time: float | None
    reason: str


@dataclass(frozen=True)
class OnlineSimulationResult:
    feasible: bool
    courier_count: int
    assignments: Tuple[CourierAssignment, ...]
    decisions: Tuple[OnlineDecision, ...]
    strategy: OnlineStrategyConfig
    failure_reason: str | None = None


def _singleton_latest_departure(campus: CampusMap, order: Order) -> float:
    evaluation_list = generate_feasible_batches(campus, [order], max_batch_size=1)
    if not evaluation_list:
        return -inf
    return evaluation_list[0].latest_departure_minute


def _visible_candidate_orders(
    pending_orders: Sequence[Order],
    candidate_pool_size: int,
) -> List[Order]:
    return sorted(
        pending_orders,
        key=lambda order: (order.deadline_minute, order.arrival_minute, order.order_id),
    )[:candidate_pool_size]


def _collect_visible_batches(
    campus: CampusMap,
    pending_orders: Sequence[Order],
    current_time: float,
    config: OnlineStrategyConfig,
) -> List[BatchEvaluation]:
    pool_orders = _visible_candidate_orders(pending_orders, config.candidate_pool_size)
    batches = generate_feasible_batches(
        campus=campus,
        pending_orders=pool_orders,
        max_batch_size=config.max_batch_size,
    )
    return [
        batch
        for batch in batches
        if batch.earliest_departure_minute <= current_time + 1e-9
        and current_time <= batch.latest_departure_minute + 1e-9
    ]


def _dispatch_priority_key(
    batch: BatchEvaluation,
    singleton_latest: Dict[str, float],
    current_time: float,
    urgency_buffer_minute: float,
) -> Tuple[int, int, float, float, Tuple[str, ...]]:
    urgent_orders_covered = sum(
        1
        for order_id in batch.order_ids
        if singleton_latest[order_id] <= current_time + urgency_buffer_minute + 1e-9
    )
    return (
        urgent_orders_covered,
        len(batch.order_ids),
        -batch.return_offset_minute,
        batch.latest_departure_minute,
        tuple(reversed(batch.delivery_sequence)),
    )


def _select_batch_for_dispatch(
    campus: CampusMap,
    pending_orders: Sequence[Order],
    current_time: float,
    singleton_latest: Dict[str, float],
    config: OnlineStrategyConfig,
) -> BatchEvaluation | None:
    candidates = _collect_visible_batches(
        campus=campus,
        pending_orders=pending_orders,
        current_time=current_time,
        config=config,
    )
    if not candidates:
        return None
    candidates.sort(
        key=lambda batch: _dispatch_priority_key(
            batch=batch,
            singleton_latest=singleton_latest,
            current_time=current_time,
            urgency_buffer_minute=config.urgency_buffer_minute,
        ),
        reverse=True,
    )
    return candidates[0]


def _dispatch_reason(
    pending_orders: Sequence[Order],
    idle_count: int,
    batch: BatchEvaluation,
    current_time: float,
    singleton_latest: Dict[str, float],
    config: OnlineStrategyConfig,
) -> str | None:
    if any(
        latest <= current_time + config.urgency_buffer_minute + 1e-9
        for latest in singleton_latest.values()
    ):
        return "存在接近最晚出发时刻的订单，需要立即发车。"
    if len(pending_orders) >= idle_count + config.backlog_trigger_gap:
        return "当前待送订单积压明显，优先发车释放后续调度空间。"
    if len(batch.order_ids) >= config.max_batch_size:
        return "当前批次已经达到批量上限，继续等待的收益很低。"
    wait_ceiling = min(
        batch.latest_departure_minute,
        min(singleton_latest.values()),
    ) - current_time
    if wait_ceiling <= config.min_dispatch_slack_minute + 1e-9:
        return "继续等待的安全余量过小，直接发车更稳妥。"
    return None


def _plan_review_time(
    batch: BatchEvaluation,
    current_time: float,
    singleton_latest: Dict[str, float],
    config: OnlineStrategyConfig,
) -> float:
    safe_wait_upper = min(
        batch.latest_departure_minute,
        min(singleton_latest.values()),
    ) - current_time
    if safe_wait_upper <= 0:
        return current_time
    planned_wait = min(
        config.max_wait_cap_minute,
        safe_wait_upper * config.wait_fraction,
    )
    return current_time + planned_wait


def simulate_online_dispatch(
    campus: CampusMap,
    orders: Sequence[Order],
    courier_count: int,
    config: OnlineStrategyConfig | None = None,
) -> OnlineSimulationResult:
    if courier_count < 1:
        raise ValueError("courier_count must be positive")

    config = config or OnlineStrategyConfig()
    future_orders = sorted(orders, key=lambda order: (order.arrival_minute, order.order_id))
    if not future_orders:
        return OnlineSimulationResult(
            feasible=True,
            courier_count=courier_count,
            assignments=tuple(),
            decisions=tuple(),
            strategy=config,
        )

    pending: Dict[str, Order] = {}
    busy_heap: List[Tuple[float, int]] = []
    idle_couriers = list(range(1, courier_count + 1))
    singleton_latest_cache: Dict[str, float] = {}
    assignments: List[CourierAssignment] = []
    decisions: List[OnlineDecision] = []
    next_index = 0
    current_time = float(future_orders[0].arrival_minute)
    planned_review_time = inf
    planned_batch: BatchEvaluation | None = None

    while True:
        while next_index < len(future_orders) and future_orders[next_index].arrival_minute <= current_time + 1e-9:
            order = future_orders[next_index]
            pending[order.order_id] = order
            next_index += 1

        while busy_heap and busy_heap[0][0] <= current_time + 1e-9:
            _, courier_id = heapq.heappop(busy_heap)
            idle_couriers.append(courier_id)

        if not pending and next_index >= len(future_orders):
            return OnlineSimulationResult(
                feasible=True,
                courier_count=courier_count,
                assignments=tuple(assignments),
                decisions=tuple(decisions),
                strategy=config,
            )

        next_arrival = (
            float(future_orders[next_index].arrival_minute)
            if next_index < len(future_orders)
            else inf
        )
        next_free = busy_heap[0][0] if busy_heap else inf

        if not pending:
            current_time = min(next_arrival, next_free)
            planned_review_time = inf
            planned_batch = None
            continue

        singleton_latest: Dict[str, float] = {}
        for order_id, order in pending.items():
            cached = singleton_latest_cache.get(order_id)
            if cached is None:
                cached = _singleton_latest_departure(campus, order)
                singleton_latest_cache[order_id] = cached
            singleton_latest[order_id] = cached

        min_singleton_latest = min(singleton_latest.values())
        if min_singleton_latest + 1e-9 < current_time:
            return OnlineSimulationResult(
                feasible=False,
                courier_count=courier_count,
                assignments=tuple(assignments),
                decisions=tuple(decisions),
                strategy=config,
                failure_reason="存在订单在当前时刻之前就已失去单送可行性。",
            )

        if not idle_couriers:
            if next_free > min_singleton_latest + 1e-9:
                return OnlineSimulationResult(
                    feasible=False,
                    courier_count=courier_count,
                    assignments=tuple(assignments),
                    decisions=tuple(decisions),
                    strategy=config,
                    failure_reason="没有骑手能在待送订单失去可行性之前返回。",
                )
            current_time = min(next_arrival, next_free)
            planned_review_time = inf
            planned_batch = None
            continue

        if (
            config.sticky_wait_mode
            and planned_batch is not None
            and planned_review_time > current_time + 1e-9
            and min_singleton_latest > planned_review_time + 1e-9
        ):
            current_time = min(next_arrival, next_free, planned_review_time)
            continue

        batch: BatchEvaluation | None = None
        if (
            config.sticky_wait_mode
            and planned_batch is not None
            and planned_review_time <= current_time + 1e-9
            and all(order_id in pending for order_id in planned_batch.order_ids)
            and planned_batch.earliest_departure_minute <= current_time + 1e-9
            and current_time <= planned_batch.latest_departure_minute + 1e-9
        ):
            batch = planned_batch
        else:
            batch = _select_batch_for_dispatch(
                campus=campus,
                pending_orders=list(pending.values()),
                current_time=current_time,
                singleton_latest=singleton_latest,
                config=config,
            )
        if batch is None:
            return OnlineSimulationResult(
                feasible=False,
                courier_count=courier_count,
                assignments=tuple(assignments),
                decisions=tuple(decisions),
                strategy=config,
                failure_reason="当前可见订单中找不到可行批次。",
            )

        reason = _dispatch_reason(
            pending_orders=list(pending.values()),
            idle_count=len(idle_couriers),
            batch=batch,
            current_time=current_time,
            singleton_latest=singleton_latest,
            config=config,
        )

        if reason is not None or planned_review_time <= current_time + 1e-9:
            courier_id = idle_couriers.pop()
            return_minute = current_time + batch.return_offset_minute
            heapq.heappush(busy_heap, (return_minute, courier_id))
            assignments.append(
                CourierAssignment(
                    courier_id=courier_id,
                    departure_minute=current_time,
                    return_minute=return_minute,
                    batch=batch,
                )
            )
            decisions.append(
                OnlineDecision(
                    decision_time=current_time,
                    action="dispatch",
                    courier_id=courier_id,
                    pending_order_ids=tuple(sorted(pending)),
                    selected_order_ids=batch.order_ids,
                    selected_sequence=batch.delivery_sequence,
                    planned_review_time=None,
                    reason=reason or "到达预设复核时刻，执行当前最优可见批次。",
                )
            )
            for order_id in batch.order_ids:
                pending.pop(order_id, None)
                singleton_latest_cache.pop(order_id, None)
            planned_review_time = inf
            planned_batch = None
            continue

        review_time = _plan_review_time(
            batch=batch,
            current_time=current_time,
            singleton_latest=singleton_latest,
            config=config,
        )
        if review_time <= current_time + 1e-9:
            planned_review_time = current_time
            continue

        decisions.append(
            OnlineDecision(
                decision_time=current_time,
                action="wait",
                courier_id=None,
                pending_order_ids=tuple(sorted(pending)),
                selected_order_ids=batch.order_ids,
                selected_sequence=batch.delivery_sequence,
                planned_review_time=review_time,
                reason="当前批次仍有等待空间，先保守等待一段时间争取拼单。",
            )
        )
        planned_review_time = review_time
        planned_batch = batch
        current_time = min(next_arrival, next_free, planned_review_time)


def _online_strategy_variants(config: OnlineStrategyConfig) -> Tuple[OnlineStrategyConfig, ...]:
    variants = [
        config,
        replace(config, sticky_wait_mode=True),
        replace(config, wait_fraction=0.25),
        replace(config, wait_fraction=0.75),
        replace(config, max_wait_cap_minute=max(1.0, config.max_wait_cap_minute * 0.5)),
        replace(config, urgency_buffer_minute=max(config.urgency_buffer_minute, 2.0)),
        replace(config, backlog_trigger_gap=max(1, config.backlog_trigger_gap - 1)),
    ]
    dedup: Dict[OnlineStrategyConfig, OnlineStrategyConfig] = {}
    for variant in variants:
        dedup.setdefault(variant, variant)
    return tuple(dedup.values())


def check_online_dispatch_feasible(
    campus: CampusMap,
    orders: Sequence[Order],
    courier_count: int,
    config: OnlineStrategyConfig | None = None,
) -> OnlineSimulationResult:
    config = config or OnlineStrategyConfig()
    feasible_results: List[OnlineSimulationResult] = []
    first_failure: OnlineSimulationResult | None = None
    for variant in _online_strategy_variants(config):
        result = simulate_online_dispatch(
            campus=campus,
            orders=orders,
            courier_count=courier_count,
            config=variant,
        )
        if result.feasible:
            feasible_results.append(result)
        elif first_failure is None:
            first_failure = result

    if feasible_results:
        return min(
            feasible_results,
            key=lambda result: (
                len(result.assignments),
                len(result.decisions),
                sum(
                    assignment.return_minute - assignment.departure_minute
                    for assignment in result.assignments
                ),
            ),
        )

    if first_failure is not None:
        return first_failure
    raise RuntimeError("online strategy variants were empty")


def find_minimum_online_courier_count(
    campus: CampusMap,
    orders: Sequence[Order],
    config: OnlineStrategyConfig | None = None,
) -> OnlineSimulationResult:
    config = config or OnlineStrategyConfig()
    if not orders:
        return OnlineSimulationResult(
            feasible=True,
            courier_count=0,
            assignments=tuple(),
            decisions=tuple(),
            strategy=config,
        )

    left, right = 1, len(orders)
    best_result: OnlineSimulationResult | None = None
    while left <= right:
        courier_count = (left + right) // 2
        result = check_online_dispatch_feasible(
            campus=campus,
            orders=orders,
            courier_count=courier_count,
            config=config,
        )
        if result.feasible:
            best_result = result
            right = courier_count - 1
        else:
            left = courier_count + 1

    if best_result is None:
        raise RuntimeError("failed to find a feasible courier count for the online strategy")
    return best_result
