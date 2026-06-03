from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations, permutations
import heapq
from math import inf
from typing import Any, Dict, Iterable, List, Sequence, Tuple

from .campus_maps import CampusMap
from .constants import (
    COURIER_SPEED_M_PER_MIN,
    EPSILON,
    MAX_LOAD_KG,
    SERVICE_MINUTES_PER_ORDER,
)
from .orders import Order


LOOKAHEAD_ARRIVAL_STEPS = 6
LOOKAHEAD_WINDOW_MINUTES = 2.5
LOOKAHEAD_ORDER_LIMIT = 24
SEED_POOL_CAP = 14
TIGHT_RESCUE_WINDOW_MINUTES = 2.5
HARD_DISPATCH_SLACK_MINUTES = 1.5
WAIT_GAIN_THRESHOLD = 0.18
DISPATCH_PRESSURE_THRESHOLD = 0.62

FIT_SPACE_WEIGHT = 0.45
FIT_TIME_WEIGHT = 0.25
FIT_URGENCY_WEIGHT = 0.20
FIT_LOAD_WEIGHT = 0.10

_BATCH_EVALUATIONS_CACHE: Dict[
    Tuple[str, Tuple[Tuple[str, int, float, str], ...]],
    Tuple[BatchEvaluation, ...],
] = {}
_DISTANCE_CACHE: Dict[Tuple[str, str, str], float] = {}


@dataclass(frozen=True)
class BatchEvaluation:
    order_ids: Tuple[str, ...]
    delivery_sequence: Tuple[str, ...]
    total_weight_kg: float
    earliest_departure_minute: int
    latest_departure_minute: float
    delivery_offsets_minute: Dict[str, float]
    return_offset_minute: float
    path_nodes: Tuple[str, ...]

    @property
    def slack_minute(self) -> float:
        return self.latest_departure_minute - self.earliest_departure_minute


@dataclass(frozen=True)
class CourierAssignment:
    courier_id: int
    departure_minute: float
    return_minute: float
    batch: BatchEvaluation


@dataclass(frozen=True)
class SimulationResult:
    feasible: bool
    courier_count: int
    assignments: Tuple[CourierAssignment, ...]
    failure_reason: str | None = None


def _travel_minutes(distance_m: float) -> float:
    return distance_m / COURIER_SPEED_M_PER_MIN


def _shortest_distance(campus: CampusMap, source: str, target: str) -> float:
    key = (campus.name, source, target)
    cached = _DISTANCE_CACHE.get(key)
    if cached is not None:
        return cached
    distance = campus.shortest_distance(source, target)
    _DISTANCE_CACHE[key] = distance
    _DISTANCE_CACHE[(campus.name, target, source)] = distance
    return distance


def _order_signature(order: Order) -> Tuple[str, int, float, str]:
    return (
        order.order_id,
        order.arrival_minute,
        order.weight_kg,
        order.destination,
    )


def _merge_paths(segments: Sequence[Sequence[str]]) -> Tuple[str, ...]:
    merged: List[str] = []
    for segment in segments:
        if not segment:
            continue
        if not merged:
            merged.extend(segment)
        else:
            merged.extend(segment[1:])
    return tuple(merged)


def _evaluate_sequence(campus: CampusMap, sequence: Sequence[Order]) -> BatchEvaluation | None:
    total_weight = sum(order.weight_kg for order in sequence)
    if total_weight > MAX_LOAD_KG:
        return None

    current_node = campus.gate
    elapsed = 0.0
    delivery_offsets: Dict[str, float] = {}
    path_segments: List[List[str]] = []

    for order in sequence:
        distance, path = campus.graph.shortest_path(current_node, order.destination)
        elapsed += _travel_minutes(distance)
        elapsed += SERVICE_MINUTES_PER_ORDER
        delivery_offsets[order.order_id] = elapsed
        current_node = order.destination
        path_segments.append(path)

    distance_back, path_back = campus.graph.shortest_path(current_node, campus.gate)
    return_offset = elapsed + _travel_minutes(distance_back)
    path_segments.append(path_back)

    earliest_departure = max(order.arrival_minute for order in sequence)
    latest_departure = min(
        order.deadline_minute - delivery_offsets[order.order_id]
        for order in sequence
    )
    if latest_departure + 1e-9 < earliest_departure:
        return None

    return BatchEvaluation(
        order_ids=tuple(sorted(order.order_id for order in sequence)),
        delivery_sequence=tuple(order.order_id for order in sequence),
        total_weight_kg=total_weight,
        earliest_departure_minute=earliest_departure,
        latest_departure_minute=latest_departure,
        delivery_offsets_minute=delivery_offsets,
        return_offset_minute=return_offset,
        path_nodes=_merge_paths(path_segments),
    )


def _is_better_evaluation(candidate: BatchEvaluation, incumbent: BatchEvaluation) -> bool:
    if candidate.latest_departure_minute > incumbent.latest_departure_minute:
        return True
    if candidate.latest_departure_minute < incumbent.latest_departure_minute:
        return False
    if candidate.return_offset_minute < incumbent.return_offset_minute:
        return True
    if candidate.return_offset_minute > incumbent.return_offset_minute:
        return False
    return candidate.delivery_sequence < incumbent.delivery_sequence


def _dominates_evaluation(candidate: BatchEvaluation, incumbent: BatchEvaluation) -> bool:
    """Return True when candidate is at least as safe and no slower in all useful dimensions."""
    if candidate.latest_departure_minute + EPSILON < incumbent.latest_departure_minute:
        return False
    if candidate.return_offset_minute > incumbent.return_offset_minute + EPSILON:
        return False
    for order_id in incumbent.order_ids:
        if (
            candidate.delivery_offsets_minute[order_id]
            > incumbent.delivery_offsets_minute[order_id] + EPSILON
        ):
            return False

    return (
        candidate.latest_departure_minute > incumbent.latest_departure_minute + EPSILON
        or candidate.return_offset_minute < incumbent.return_offset_minute - EPSILON
        or any(
            candidate.delivery_offsets_minute[order_id]
            < incumbent.delivery_offsets_minute[order_id] - EPSILON
            for order_id in incumbent.order_ids
        )
        or candidate.delivery_sequence < incumbent.delivery_sequence
    )


def _pareto_insert_evaluation(
    evaluations: List[BatchEvaluation],
    candidate: BatchEvaluation,
) -> None:
    for incumbent in evaluations:
        if _dominates_evaluation(incumbent, candidate):
            return
    evaluations[:] = [
        incumbent
        for incumbent in evaluations
        if not _dominates_evaluation(candidate, incumbent)
    ]
    evaluations.append(candidate)


def select_batch_evaluations(campus: CampusMap, orders: Sequence[Order]) -> Tuple[BatchEvaluation, ...]:
    cache_key = (
        campus.name,
        tuple(sorted(_order_signature(order) for order in orders)),
    )
    cached = _BATCH_EVALUATIONS_CACHE.get(cache_key)
    if cached is not None:
        return cached

    evaluations: List[BatchEvaluation] = []
    for perm in permutations(orders):
        evaluation = _evaluate_sequence(campus, perm)
        if evaluation is None:
            continue
        _pareto_insert_evaluation(evaluations, evaluation)
    evaluations.sort(
        key=lambda item: (
            -item.latest_departure_minute,
            item.return_offset_minute,
            item.delivery_sequence,
        )
    )
    result = tuple(evaluations)
    _BATCH_EVALUATIONS_CACHE[cache_key] = result
    return result


def select_best_batch_evaluation(campus: CampusMap, orders: Sequence[Order]) -> BatchEvaluation | None:
    evaluations = select_batch_evaluations(campus, orders)
    if not evaluations:
        return None
    best = evaluations[0]
    for evaluation in evaluations[1:]:
        if _is_better_evaluation(evaluation, best):
            best = evaluation
    return best


def generate_feasible_batches(
    campus: CampusMap,
    pending_orders: Iterable[Order],
    max_batch_size: int = 4,
) -> List[BatchEvaluation]:
    orders = list(pending_orders)
    if max_batch_size < 1:
        raise ValueError("max_batch_size must be positive")

    evaluations: List[BatchEvaluation] = []
    upper_size = min(max_batch_size, len(orders))
    for batch_size in range(1, upper_size + 1):
        for order_group in combinations(orders, batch_size):
            if sum(order.weight_kg for order in order_group) > MAX_LOAD_KG:
                continue
            evaluations.extend(select_batch_evaluations(campus, order_group))

    evaluations.sort(
        key=lambda item: (
            item.latest_departure_minute,
            -len(item.order_ids),
            item.return_offset_minute,
            item.delivery_sequence,
        )
    )
    return evaluations


def _singleton_latest_departure(campus: CampusMap, order: Order) -> float:
    evaluation = select_best_batch_evaluation(campus, [order])
    if evaluation is None:
        return -inf
    return evaluation.latest_departure_minute


def _urgency_score(latest_departure: float, current_time: float) -> float:
    slack = max(0.0, latest_departure - current_time)
    horizon = max(1.0, TIGHT_RESCUE_WINDOW_MINUTES * 2.0)
    return max(0.0, min(1.0, (horizon - slack) / horizon))


def _time_window_overlap_score(
    seed_order: Order,
    order: Order,
    seed_latest: float,
    order_latest: float,
) -> float:
    overlap_start = max(seed_order.arrival_minute, order.arrival_minute)
    overlap_end = min(seed_latest, order_latest)
    overlap = max(0.0, overlap_end - overlap_start)
    seed_window = max(1.0, seed_latest - seed_order.arrival_minute)
    order_window = max(1.0, order_latest - order.arrival_minute)
    return max(0.0, min(1.0, overlap / min(seed_window, order_window)))


def _pair_spatial_fit_score(campus: CampusMap, seed_order: Order, order: Order) -> float:
    if seed_order.destination == order.destination:
        return 1.0

    seed_roundtrip = (
        _shortest_distance(campus, campus.gate, seed_order.destination)
        + _shortest_distance(campus, seed_order.destination, campus.gate)
    )
    order_roundtrip = (
        _shortest_distance(campus, campus.gate, order.destination)
        + _shortest_distance(campus, order.destination, campus.gate)
    )
    separate_distance = seed_roundtrip + order_roundtrip
    if separate_distance <= EPSILON:
        return 0.0

    pair_distance = min(
        _shortest_distance(campus, campus.gate, seed_order.destination)
        + _shortest_distance(campus, seed_order.destination, order.destination)
        + _shortest_distance(campus, order.destination, campus.gate),
        _shortest_distance(campus, campus.gate, order.destination)
        + _shortest_distance(campus, order.destination, seed_order.destination)
        + _shortest_distance(campus, seed_order.destination, campus.gate),
    )
    return max(0.0, min(1.0, (separate_distance - pair_distance) / separate_distance))


def _load_fit_score(total_weight_kg: float) -> float:
    utilization = total_weight_kg / MAX_LOAD_KG
    target = 0.75
    return max(0.0, min(1.0, 1.0 - abs(utilization - target) / target))


def _seed_pair_fit_score(
    campus: CampusMap,
    seed_order: Order,
    order: Order,
    singleton_latest_cache: Dict[str, float],
    current_time: float,
) -> float:
    if order.order_id == seed_order.order_id:
        return inf

    seed_latest = singleton_latest_cache[seed_order.order_id]
    order_latest = singleton_latest_cache[order.order_id]
    return (
        FIT_SPACE_WEIGHT * _pair_spatial_fit_score(campus, seed_order, order)
        + FIT_TIME_WEIGHT
        * _time_window_overlap_score(seed_order, order, seed_latest, order_latest)
        + FIT_URGENCY_WEIGHT * _urgency_score(order_latest, current_time)
        + FIT_LOAD_WEIGHT * _load_fit_score(seed_order.weight_kg + order.weight_kg)
    )


def _batch_spatial_gain_score(
    campus: CampusMap,
    batch: BatchEvaluation,
    orders_by_id: Dict[str, Order],
) -> float:
    separate_distance = 0.0
    for order_id in batch.order_ids:
        order = orders_by_id[order_id]
        separate_distance += (
            _shortest_distance(campus, campus.gate, order.destination)
            + _shortest_distance(campus, order.destination, campus.gate)
        )
    if separate_distance <= EPSILON:
        return 0.0

    batch_travel_distance = max(
        0.0,
        (batch.return_offset_minute - len(batch.order_ids) * SERVICE_MINUTES_PER_ORDER)
        * COURIER_SPEED_M_PER_MIN,
    )
    return max(0.0, min(1.0, (separate_distance - batch_travel_distance) / separate_distance))


def _return_efficiency_score(batch: BatchEvaluation) -> float:
    return 1.0 / (1.0 + batch.return_offset_minute / 10.0)


def _candidate_orders_for_dispatch(
    pending_orders: Sequence[Order],
    pool_size: int,
    singleton_latest_cache: Dict[str, float],
) -> List[Order]:
    return sorted(
        pending_orders,
        key=lambda order: (
            singleton_latest_cache[order.order_id],
            order.deadline_minute,
            order.arrival_minute,
            order.order_id,
        ),
    )[:pool_size]


def _candidate_orders_for_seed(
    campus: CampusMap,
    pending_orders: Sequence[Order],
    seed_order: Order,
    base_pool_orders: Sequence[Order],
    singleton_latest_cache: Dict[str, float],
    pool_size: int,
    current_time: float,
) -> List[Order]:
    expanded_limit = min(len(pending_orders), max(pool_size, min(pool_size + 4, SEED_POOL_CAP)))
    by_id: Dict[str, Order] = {seed_order.order_id: seed_order}
    for order in base_pool_orders:
        by_id[order.order_id] = order

    urgent_orders = sorted(
        pending_orders,
        key=lambda order: (
            singleton_latest_cache[order.order_id],
            order.deadline_minute,
            order.arrival_minute,
            order.order_id,
        ),
    )[: max(2, pool_size // 2)]
    for order in urgent_orders:
        by_id[order.order_id] = order

    nearby_orders = sorted(
        (order for order in pending_orders if order.order_id != seed_order.order_id),
        key=lambda order: (
            _shortest_distance(campus, seed_order.destination, order.destination),
            singleton_latest_cache[order.order_id],
            order.deadline_minute,
            order.order_id,
        ),
    )[: max(2, pool_size // 2)]
    for order in nearby_orders:
        by_id[order.order_id] = order

    fit_orders = sorted(
        (order for order in pending_orders if order.order_id != seed_order.order_id),
        key=lambda order: (
            -_seed_pair_fit_score(
                campus=campus,
                seed_order=seed_order,
                order=order,
                singleton_latest_cache=singleton_latest_cache,
                current_time=current_time,
            ),
            singleton_latest_cache[order.order_id],
            order.deadline_minute,
            order.order_id,
        ),
    )[: max(2, pool_size)]
    for order in fit_orders:
        by_id[order.order_id] = order

    return sorted(
        by_id.values(),
        key=lambda order: (
            order.order_id != seed_order.order_id,
            -_seed_pair_fit_score(
                campus=campus,
                seed_order=seed_order,
                order=order,
                singleton_latest_cache=singleton_latest_cache,
                current_time=current_time,
            ),
            singleton_latest_cache[order.order_id],
            _shortest_distance(campus, seed_order.destination, order.destination)
            if order.order_id != seed_order.order_id
            else 0.0,
            order.deadline_minute,
            order.order_id,
        ),
    )[:expanded_limit]


def _generate_batches_with_seed(
    campus: CampusMap,
    current_time: float,
    seed_order: Order,
    pool_orders: Sequence[Order],
    max_batch_size: int,
) -> List[BatchEvaluation]:
    other_orders = [order for order in pool_orders if order.order_id != seed_order.order_id]
    evaluations: List[BatchEvaluation] = []
    max_extra = min(max_batch_size - 1, len(other_orders))
    for extra_count in range(0, max_extra + 1):
        for extra_group in combinations(other_orders, extra_count):
            order_group = (seed_order, *extra_group)
            if sum(order.weight_kg for order in order_group) > MAX_LOAD_KG:
                continue
            for evaluation in select_batch_evaluations(campus, order_group):
                if (
                    evaluation.earliest_departure_minute <= current_time
                    and current_time <= evaluation.latest_departure_minute + EPSILON
                ):
                    evaluations.append(evaluation)
    evaluations.sort(
        key=lambda item: (
            -len(item.order_ids),
            item.return_offset_minute,
            -item.latest_departure_minute,
            item.delivery_sequence,
        )
    )
    return evaluations


def _candidate_seed_orders(
    pending_orders: Sequence[Order],
    singleton_latest_cache: Dict[str, float],
    seed_limit: int,
) -> List[Order]:
    return sorted(
        pending_orders,
        key=lambda order: (
            singleton_latest_cache[order.order_id],
            order.deadline_minute,
            order.arrival_minute,
            order.order_id,
        ),
    )[:seed_limit]


def _collect_dispatch_candidates(
    campus: CampusMap,
    pending_orders: Sequence[Order],
    current_time: float,
    max_batch_size: int,
    candidate_pool_size: int,
    singleton_latest_cache: Dict[str, float],
    seed_limit: int,
    expand_candidate_pool: bool,
) -> List[BatchEvaluation]:
    if not pending_orders:
        return []

    pool_orders = _candidate_orders_for_dispatch(
        pending_orders,
        candidate_pool_size,
        singleton_latest_cache,
    )
    dedup: Dict[Tuple[Tuple[str, ...], Tuple[str, ...]], BatchEvaluation] = {}
    for seed_order in _candidate_seed_orders(pending_orders, singleton_latest_cache, seed_limit):
        if expand_candidate_pool:
            seed_pool_orders = _candidate_orders_for_seed(
                campus=campus,
                pending_orders=pending_orders,
                seed_order=seed_order,
                base_pool_orders=pool_orders,
                singleton_latest_cache=singleton_latest_cache,
                pool_size=candidate_pool_size,
                current_time=current_time,
            )
        else:
            seed_pool_orders = pool_orders if seed_order in pool_orders else [seed_order, *pool_orders]
        candidate_batches = _generate_batches_with_seed(
            campus=campus,
            current_time=current_time,
            seed_order=seed_order,
            pool_orders=seed_pool_orders,
            max_batch_size=max_batch_size,
        )
        if candidate_batches:
            for batch in candidate_batches:
                dedup[(batch.order_ids, batch.delivery_sequence)] = batch
        else:
            singleton = select_best_batch_evaluation(campus, [seed_order])
            if (
                singleton is not None
                and singleton.earliest_departure_minute <= current_time
                and current_time <= singleton.latest_departure_minute + EPSILON
            ):
                dedup[(singleton.order_ids, singleton.delivery_sequence)] = singleton

    return list(dedup.values())


def _dispatch_priority_key(
    campus: CampusMap,
    batch: BatchEvaluation,
    orders_by_id: Dict[str, Order],
    singleton_latest_cache: Dict[str, float],
    next_arrival: float,
    current_time: float,
    protect_tight_orders: bool,
    max_batch_size: int,
    focus_order_ids: set[str] | None,
) -> Tuple[Any, ...]:
    urgent_orders_covered = sum(
        1
        for order_id in batch.order_ids
        if singleton_latest_cache[order_id] <= next_arrival + EPSILON
    )
    if not protect_tight_orders:
        tight_orders_covered = 0
    else:
        tight_orders_covered = sum(
            1
            for order_id in batch.order_ids
            if singleton_latest_cache[order_id] - current_time
            <= TIGHT_RESCUE_WINDOW_MINUTES + EPSILON
        )

    focus_cover = (
        sum(1 for order_id in batch.order_ids if order_id in focus_order_ids)
        if focus_order_ids is not None
        else len(batch.order_ids)
    )
    earliest_covered_latest = min(singleton_latest_cache[order_id] for order_id in batch.order_ids)
    spatial_gain = _batch_spatial_gain_score(campus, batch, orders_by_id)
    load_utilization = min(1.0, batch.total_weight_kg / MAX_LOAD_KG)
    return_efficiency = _return_efficiency_score(batch)
    batch_fullness = len(batch.order_ids) / max_batch_size
    value_score = (
        2.8 * urgent_orders_covered
        + (1.8 * tight_orders_covered if protect_tight_orders else 0.0)
        + 1.5 * focus_cover
        + 1.1 * batch_fullness
        + 1.0 * spatial_gain
        + 0.45 * load_utilization
        + 0.35 * return_efficiency
    )
    return (
        value_score,
        urgent_orders_covered,
        tight_orders_covered,
        focus_cover,
        len(batch.order_ids),
        -earliest_covered_latest,
        spatial_gain,
        load_utilization,
        -batch.return_offset_minute,
        batch.latest_departure_minute,
        tuple(reversed(batch.delivery_sequence)),
    )


def _select_dispatch_batch(
    campus: CampusMap,
    pending_orders: Sequence[Order],
    current_time: float,
    max_batch_size: int,
    candidate_pool_size: int,
    singleton_latest_cache: Dict[str, float],
    next_arrival: float,
    seed_limit: int,
    expand_candidate_pool: bool,
    protect_tight_orders: bool,
    focus_order_ids: set[str] | None = None,
) -> BatchEvaluation | None:
    candidates = _collect_dispatch_candidates(
        campus=campus,
        pending_orders=pending_orders,
        current_time=current_time,
        max_batch_size=max_batch_size,
        candidate_pool_size=candidate_pool_size,
        singleton_latest_cache=singleton_latest_cache,
        seed_limit=seed_limit,
        expand_candidate_pool=expand_candidate_pool,
    )
    if not candidates:
        return None
    orders_by_id = {order.order_id: order for order in pending_orders}
    candidates.sort(
        key=lambda batch: _dispatch_priority_key(
            campus,
            batch,
            orders_by_id,
            singleton_latest_cache,
            next_arrival,
            current_time,
            protect_tight_orders,
            max_batch_size,
            focus_order_ids,
        ),
        reverse=True,
    )
    return candidates[0]


def _visible_orders_with_future(
    pending_orders: Sequence[Order],
    future_orders: Sequence[Order],
    next_index: int,
    candidate_time: float,
    lookahead_order_limit: int = LOOKAHEAD_ORDER_LIMIT,
) -> List[Order]:
    visible_orders = list(pending_orders)
    future_visible: List[Order] = []
    scan_index = next_index
    while scan_index < len(future_orders) and future_orders[scan_index].arrival_minute <= candidate_time + 1e-9:
        future_visible.append(future_orders[scan_index])
        scan_index += 1
    future_slots = max(0, lookahead_order_limit - len(visible_orders))
    visible_orders.extend(future_visible[:future_slots])
    return visible_orders


def _lookahead_times(
    current_time: float,
    future_orders: Sequence[Order],
    next_index: int,
    wait_limit: float,
    lookahead_window_minutes: float = LOOKAHEAD_WINDOW_MINUTES,
    lookahead_order_limit: int = LOOKAHEAD_ORDER_LIMIT,
) -> List[float]:
    times = [current_time]
    seen = {round(current_time, 9)}
    scanned_future_orders = 0
    scan_index = next_index
    horizon = min(wait_limit, current_time + lookahead_window_minutes)
    while scan_index < len(future_orders):
        arrival = float(future_orders[scan_index].arrival_minute)
        if arrival > horizon + 1e-9:
            break
        scanned_future_orders += 1
        key = round(arrival, 9)
        if arrival > current_time + 1e-9 and key not in seen:
            times.append(arrival)
            seen.add(key)
        if scanned_future_orders >= lookahead_order_limit:
            break
        scan_index += 1
    return times


def _future_dominance_key(
    batch: BatchEvaluation,
    current_pending_ids: set[str],
) -> Tuple[int, int, float]:
    current_pending_covered = sum(1 for order_id in batch.order_ids if order_id in current_pending_ids)
    return (
        current_pending_covered,
        len(batch.order_ids),
        -batch.return_offset_minute,
    )


def _future_wait_score(
    campus: CampusMap,
    batch: BatchEvaluation,
    visible_orders: Sequence[Order],
    current_pending_ids: set[str],
) -> float:
    orders_by_id = {order.order_id: order for order in visible_orders}
    pending_cover = sum(1 for order_id in batch.order_ids if order_id in current_pending_ids)
    spatial_gain = _batch_spatial_gain_score(campus, batch, orders_by_id)
    load_utilization = min(1.0, batch.total_weight_kg / MAX_LOAD_KG)
    return_efficiency = _return_efficiency_score(batch)
    return (
        2.0 * pending_cover
        + 0.9 * len(batch.order_ids)
        + 0.8 * spatial_gain
        + 0.35 * load_utilization
        + 0.25 * return_efficiency
    )


def _dispatch_pressure_score(
    batch: BatchEvaluation,
    current_pending_orders: Sequence[Order],
    current_time: float,
    singleton_latest_cache: Dict[str, float],
    max_batch_size: int,
    idle_count: int,
    future_gain: float,
) -> float:
    min_slack = min(
        singleton_latest_cache[order.order_id] - current_time
        for order in current_pending_orders
    )
    urgency_pressure = max(
        0.0,
        min(1.0, (TIGHT_RESCUE_WINDOW_MINUTES * 2.0 - min_slack) / (TIGHT_RESCUE_WINDOW_MINUTES * 2.0)),
    )
    batch_fullness = len(batch.order_ids) / max_batch_size
    queue_capacity = max(1, idle_count * max_batch_size)
    queue_pressure = max(0.0, min(1.0, len(current_pending_orders) / queue_capacity))
    future_no_gain = 1.0 if future_gain < WAIT_GAIN_THRESHOLD else 0.0
    return (
        0.42 * urgency_pressure
        + 0.24 * batch_fullness
        + 0.22 * queue_pressure
        + 0.12 * future_no_gain
    )


def _tight_rescue_priority_key(
    batch: BatchEvaluation,
    singleton_latest_cache: Dict[str, float],
    current_time: float,
) -> Tuple[int, float, int, float, Tuple[str, ...]]:
    critical_covered = sum(
        1
        for order_id in batch.order_ids
        if singleton_latest_cache[order_id] - current_time <= TIGHT_RESCUE_WINDOW_MINUTES + 1e-9
    )
    earliest_latest = min(singleton_latest_cache[order_id] for order_id in batch.order_ids)
    return (
        critical_covered,
        -earliest_latest,
        len(batch.order_ids),
        -batch.return_offset_minute,
        tuple(reversed(batch.delivery_sequence)),
    )


def _select_tight_rescue_batch(
    campus: CampusMap,
    pending_orders: Sequence[Order],
    current_time: float,
    singleton_latest_cache: Dict[str, float],
    max_batch_size: int,
    candidate_pool_size: int,
    seed_limit: int,
    expand_candidate_pool: bool,
) -> BatchEvaluation | None:
    candidates = _collect_dispatch_candidates(
        campus=campus,
        pending_orders=pending_orders,
        current_time=current_time,
        max_batch_size=max_batch_size,
        candidate_pool_size=candidate_pool_size,
        singleton_latest_cache=singleton_latest_cache,
        seed_limit=seed_limit,
        expand_candidate_pool=expand_candidate_pool,
    )
    if not candidates:
        return None
    candidates.sort(
        key=lambda batch: _tight_rescue_priority_key(batch, singleton_latest_cache, current_time),
        reverse=True,
    )
    return candidates[0]


def _plan_lookahead_dispatch(
    campus: CampusMap,
    current_pending_orders: Sequence[Order],
    future_orders: Sequence[Order],
    next_index: int,
    current_time: float,
    max_batch_size: int,
    candidate_pool_size: int,
    singleton_latest_cache: Dict[str, float],
    seed_limit: int,
    expand_candidate_pool: bool,
    protect_tight_orders: bool,
    idle_count: int,
) -> Tuple[float, BatchEvaluation | None]:
    if not current_pending_orders:
        return current_time, None

    current_pending_ids = {order.order_id for order in current_pending_orders}
    wait_limit = min(singleton_latest_cache[order.order_id] for order in current_pending_orders)
    current_batch = _select_dispatch_batch(
        campus=campus,
        pending_orders=current_pending_orders,
        current_time=current_time,
        max_batch_size=max_batch_size,
        candidate_pool_size=candidate_pool_size,
        singleton_latest_cache=singleton_latest_cache,
        next_arrival=(
            float(future_orders[next_index].arrival_minute)
            if next_index < len(future_orders)
            else inf
        ),
        seed_limit=seed_limit,
        expand_candidate_pool=expand_candidate_pool,
        protect_tight_orders=protect_tight_orders,
        focus_order_ids=current_pending_ids,
    )
    if current_batch is None:
        return current_time, None

    current_key = _future_dominance_key(current_batch, current_pending_ids)
    current_score = _future_wait_score(
        campus,
        current_batch,
        current_pending_orders,
        current_pending_ids,
    )
    best_future_time = current_time
    best_future_batch = current_batch
    best_future_key = current_key
    best_future_score = current_score

    candidate_times = _lookahead_times(
        current_time=current_time,
        future_orders=future_orders,
        next_index=next_index,
        wait_limit=wait_limit,
    )

    for candidate_time in candidate_times[1:]:
        visible_orders = _visible_orders_with_future(
            pending_orders=current_pending_orders,
            future_orders=future_orders,
            next_index=next_index,
            candidate_time=candidate_time,
        )
        visible_singleton_latest: Dict[str, float] = {}
        for order in visible_orders:
            cached = singleton_latest_cache.get(order.order_id)
            if cached is None:
                cached = _singleton_latest_departure(campus, order)
                singleton_latest_cache[order.order_id] = cached
            visible_singleton_latest[order.order_id] = cached

        future_batch = _select_dispatch_batch(
            campus=campus,
            pending_orders=visible_orders,
            current_time=candidate_time,
            max_batch_size=max_batch_size,
            candidate_pool_size=candidate_pool_size,
            singleton_latest_cache=visible_singleton_latest,
            next_arrival=(
                next(
                    (
                        float(order.arrival_minute)
                        for order in future_orders[next_index:]
                        if order.arrival_minute > candidate_time + 1e-9
                    ),
                    inf,
                )
            ),
            seed_limit=seed_limit,
            expand_candidate_pool=expand_candidate_pool,
            protect_tight_orders=protect_tight_orders,
            focus_order_ids=current_pending_ids,
        )
        if future_batch is None:
            continue

        future_key = _future_dominance_key(future_batch, current_pending_ids)
        future_score = _future_wait_score(
            campus,
            future_batch,
            visible_orders,
            current_pending_ids,
        )
        if future_score > best_future_score + EPSILON:
            best_future_key = future_key
            best_future_time = candidate_time
            best_future_batch = future_batch
            best_future_score = future_score

    min_slack = wait_limit - current_time
    future_gain = best_future_score - current_score
    pressure = _dispatch_pressure_score(
        batch=current_batch,
        current_pending_orders=current_pending_orders,
        current_time=current_time,
        singleton_latest_cache=singleton_latest_cache,
        max_batch_size=max_batch_size,
        idle_count=idle_count,
        future_gain=future_gain,
    )

    if min_slack <= HARD_DISPATCH_SLACK_MINUTES + EPSILON:
        return current_time, current_batch
    if len(current_batch.order_ids) >= max_batch_size:
        return current_time, current_batch
    if pressure >= DISPATCH_PRESSURE_THRESHOLD:
        return current_time, current_batch
    if (
        best_future_time > current_time + EPSILON
        and future_gain >= WAIT_GAIN_THRESHOLD
        and best_future_key[0] >= current_key[0]
    ):
        return best_future_time, best_future_batch
    return current_time, current_batch


def _simulate_courier_count_feasible(
    campus: CampusMap,
    orders: Sequence[Order],
    courier_count: int,
    max_batch_size: int = 4,
    candidate_pool_size: int = 8,
    seed_limit: int = 4,
    expand_candidate_pool: bool = True,
    protect_tight_orders: bool = True,
) -> SimulationResult:
    if courier_count < 1:
        raise ValueError("courier_count must be positive")

    future_orders = sorted(
        orders,
        key=lambda order: (order.arrival_minute, order.order_id),
    )
    pending: Dict[str, Order] = {}
    busy_heap: List[Tuple[float, int]] = []
    idle_couriers = list(range(1, courier_count + 1))
    assignments: List[CourierAssignment] = []
    singleton_latest_cache: Dict[str, float] = {}
    next_index = 0

    if not future_orders:
        return SimulationResult(feasible=True, courier_count=courier_count, assignments=tuple())

    current_time = float(future_orders[0].arrival_minute)

    while True:
        while next_index < len(future_orders) and future_orders[next_index].arrival_minute <= current_time + 1e-9:
            order = future_orders[next_index]
            pending[order.order_id] = order
            next_index += 1

        while busy_heap and busy_heap[0][0] <= current_time + 1e-9:
            _, courier_id = heapq.heappop(busy_heap)
            idle_couriers.append(courier_id)

        if not pending and next_index >= len(future_orders):
            return SimulationResult(
                feasible=True,
                courier_count=courier_count,
                assignments=tuple(assignments),
            )

        next_arrival = (
            float(future_orders[next_index].arrival_minute)
            if next_index < len(future_orders)
            else inf
        )
        next_free = busy_heap[0][0] if busy_heap else inf

        if pending:
            singleton_latest = {}
            for order_id, order in pending.items():
                cached = singleton_latest_cache.get(order_id)
                if cached is None:
                    cached = _singleton_latest_departure(campus, order)
                    singleton_latest_cache[order_id] = cached
                singleton_latest[order_id] = cached
            min_latest_departure = min(singleton_latest.values())

            if not idle_couriers:
                if next_free > min_latest_departure + 1e-9:
                    heuristic_failure = SimulationResult(
                        feasible=False,
                        courier_count=courier_count,
                        assignments=tuple(assignments),
                        failure_reason=(
                            "No courier becomes available before the next pending order loses singleton feasibility."
                        ),
                    )
                    return heuristic_failure
                current_time = min(next_arrival, next_free)
                continue

            planned_time, preview_batch = _plan_lookahead_dispatch(
                campus=campus,
                current_pending_orders=list(pending.values()),
                future_orders=future_orders,
                next_index=next_index,
                current_time=current_time,
                max_batch_size=max_batch_size,
                candidate_pool_size=candidate_pool_size,
                singleton_latest_cache=singleton_latest,
                seed_limit=seed_limit,
                expand_candidate_pool=expand_candidate_pool,
                protect_tight_orders=protect_tight_orders,
                idle_count=len(idle_couriers),
            )
            if preview_batch is None:
                return SimulationResult(
                    feasible=False,
                    courier_count=courier_count,
                    assignments=tuple(assignments),
                    failure_reason="No feasible lookahead batch can be planned from the current state.",
                )

            if (
                len(idle_couriers) == 1
                and len(pending) <= candidate_pool_size
                and min_latest_departure - current_time <= TIGHT_RESCUE_WINDOW_MINUTES + 1e-9
            ):
                rescue_batch = _select_tight_rescue_batch(
                    campus=campus,
                    pending_orders=list(pending.values()),
                    current_time=current_time,
                    singleton_latest_cache=singleton_latest,
                    max_batch_size=max_batch_size,
                    candidate_pool_size=candidate_pool_size,
                    seed_limit=seed_limit,
                    expand_candidate_pool=expand_candidate_pool,
                )
                if rescue_batch is not None:
                    planned_time = current_time
                    preview_batch = rescue_batch

            if planned_time > current_time + 1e-9:
                current_time = next_arrival
                continue

            batch = preview_batch
            if batch is None or current_time + 1e-9 < batch.earliest_departure_minute or current_time > batch.latest_departure_minute + 1e-9:
                return SimulationResult(
                    feasible=False,
                    courier_count=courier_count,
                    assignments=tuple(assignments),
                    failure_reason="No feasible batch can be dispatched at the current event time.",
                )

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
            for order_id in batch.order_ids:
                pending.pop(order_id, None)
                singleton_latest_cache.pop(order_id, None)
            continue

        current_time = min(next_arrival, next_free)


def check_courier_count_feasible(
    campus: CampusMap,
    orders: Sequence[Order],
    courier_count: int,
    max_batch_size: int = 4,
    candidate_pool_size: int = 8,
    seed_limit: int = 4,
    expand_candidate_pool: bool = True,
    protect_tight_orders: bool = True,
    try_alternative_strategies: bool = True,
) -> SimulationResult:
    primary_result = _simulate_courier_count_feasible(
        campus=campus,
        orders=orders,
        courier_count=courier_count,
        max_batch_size=max_batch_size,
        candidate_pool_size=candidate_pool_size,
        seed_limit=seed_limit,
        expand_candidate_pool=expand_candidate_pool,
        protect_tight_orders=protect_tight_orders,
    )
    if primary_result.feasible or not try_alternative_strategies:
        return primary_result

    feasible_results: List[SimulationResult] = []
    strategy_variants = (
        (False, False),
        (True, False),
        (False, True),
    )
    for variant_expand_candidate_pool, variant_protect_tight_orders in strategy_variants:
        if (
            variant_expand_candidate_pool == expand_candidate_pool
            and variant_protect_tight_orders == protect_tight_orders
        ):
            continue
        result = _simulate_courier_count_feasible(
            campus=campus,
            orders=orders,
            courier_count=courier_count,
            max_batch_size=max_batch_size,
            candidate_pool_size=candidate_pool_size,
            seed_limit=seed_limit,
            expand_candidate_pool=variant_expand_candidate_pool,
            protect_tight_orders=variant_protect_tight_orders,
        )
        if result.feasible:
            feasible_results.append(result)

    expanded_candidate_pool_size = min(max(candidate_pool_size + 4, candidate_pool_size), 14)
    expanded_seed_limit = min(max(seed_limit + 2, seed_limit), 6)
    if (
        expanded_candidate_pool_size,
        expanded_seed_limit,
    ) != (candidate_pool_size, seed_limit):
        result = _simulate_courier_count_feasible(
            campus=campus,
            orders=orders,
            courier_count=courier_count,
            max_batch_size=max_batch_size,
            candidate_pool_size=expanded_candidate_pool_size,
            seed_limit=expanded_seed_limit,
            expand_candidate_pool=True,
            protect_tight_orders=True,
        )
        if result.feasible:
            feasible_results.append(result)

    if not feasible_results:
        from . import offline_baseline

        baseline_witness = offline_baseline.check_courier_count_feasible(
            campus=campus,
            orders=orders,
            courier_count=courier_count,
            max_batch_size=max_batch_size,
            candidate_pool_size=candidate_pool_size,
            seed_limit=min(seed_limit, 3),
        )
        if baseline_witness.feasible:
            feasible_results.append(
                SimulationResult(
                    feasible=True,
                    courier_count=courier_count,
                    assignments=baseline_witness.assignments,
                )
            )

    if not feasible_results:
        # A full-information offline dispatcher may always mimic a feasible
        # online dispatch policy.  Use that schedule as a witness when the
        # offline heuristic search paints itself into a corner.
        from .online import OnlineStrategyConfig, check_online_dispatch_feasible

        online_witness = check_online_dispatch_feasible(
            campus=campus,
            orders=orders,
            courier_count=courier_count,
            config=OnlineStrategyConfig(
                max_batch_size=max_batch_size,
                candidate_pool_size=candidate_pool_size,
            ),
        )
        if online_witness.feasible:
            feasible_results.append(
                SimulationResult(
                    feasible=True,
                    courier_count=courier_count,
                    assignments=online_witness.assignments,
                )
            )

    if not feasible_results:
        return primary_result

    return min(
        feasible_results,
        key=lambda result: (
            len(result.assignments),
            sum(
                assignment.return_minute - assignment.departure_minute
                for assignment in result.assignments
            ),
        ),
    )


def find_minimum_courier_count(
    campus: CampusMap,
    orders: Sequence[Order],
    max_batch_size: int = 4,
    candidate_pool_size: int = 8,
    seed_limit: int = 4,
) -> SimulationResult:
    if not orders:
        return SimulationResult(feasible=True, courier_count=0, assignments=tuple())

    left, right = 1, len(orders)
    best_result: SimulationResult | None = None
    while left <= right:
        courier_count = (left + right) // 2
        result = check_courier_count_feasible(
            campus=campus,
            orders=orders,
            courier_count=courier_count,
            max_batch_size=max_batch_size,
            candidate_pool_size=candidate_pool_size,
            seed_limit=seed_limit,
        )
        if result.feasible:
            best_result = result
            right = courier_count - 1
        else:
            left = courier_count + 1

    if best_result is None:
        raise RuntimeError("failed to find a feasible courier count")
    return best_result
