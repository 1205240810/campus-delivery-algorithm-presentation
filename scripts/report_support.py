from __future__ import annotations

from pathlib import Path
import sys
from typing import Any, Dict, Iterable, List


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from campus_delivery import minutes_to_hhmm  # noqa: E402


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
            "timeline": [],
        }

    change_points = sorted(
        {float(item["departure_minute"]) for item in assignments}
        | {float(item["return_minute"]) for item in assignments}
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

    full_intervals = [item for item in intervals if item["active_count"] == courier_count]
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

    timeline = [
        {
            "start_minute": item["start_minute"],
            "end_minute": item["end_minute"],
            "active_count": item["active_count"],
            "start_hhmm": item["start_hhmm"],
            "end_hhmm": item["end_hhmm"],
        }
        for item in intervals
    ]
    return {
        "max_active_couriers": max_active,
        "full_utilization_interval_count": len(full_intervals),
        "snapshots": snapshots,
        "timeline": timeline,
    }


def serialize_orders(orders: Iterable[Any]) -> List[Dict[str, Any]]:
    return [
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


def serialize_assignments(
    result_assignments: Iterable[Any],
    orders_by_id: Dict[str, Dict[str, Any]],
    peak_order_ids: set[str],
) -> List[Dict[str, Any]]:
    assignments: List[Dict[str, Any]] = []
    for index, assignment in enumerate(result_assignments, start=1):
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
    return assignments


def build_campus_view(campus: Any) -> Dict[str, Any]:
    return {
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
