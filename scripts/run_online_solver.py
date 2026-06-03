from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from campus_delivery import (  # noqa: E402
    OnlineStrategyConfig,
    find_minimum_online_courier_count,
    get_campus_map,
    load_orders,
    minutes_to_hhmm,
    simulate_online_dispatch,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the online courier dispatch simulator.")
    parser.add_argument("--campus", choices=["npu", "cdut"], required=True)
    parser.add_argument("--orders", required=True, help="path to one order file")
    parser.add_argument("--couriers", type=int, help="simulate with a fixed number of couriers")
    parser.add_argument("--max-batch-size", type=int, default=4)
    parser.add_argument("--candidate-pool-size", type=int, default=8)
    parser.add_argument("--wait-fraction", type=float, default=0.5)
    parser.add_argument("--urgency-buffer-minute", type=float, default=1.0)
    parser.add_argument("--min-dispatch-slack-minute", type=float, default=1.0)
    parser.add_argument("--backlog-trigger-gap", type=int, default=2)
    parser.add_argument("--max-wait-cap-minute", type=float, default=3.0)
    parser.add_argument("--show-assignments", type=int, default=10)
    parser.add_argument("--show-decisions", type=int, default=12)
    parser.add_argument(
        "--output-json",
        help="optional path for writing the simulation result as JSON",
    )
    return parser.parse_args()


def build_strategy(args: argparse.Namespace) -> OnlineStrategyConfig:
    return OnlineStrategyConfig(
        max_batch_size=args.max_batch_size,
        candidate_pool_size=args.candidate_pool_size,
        wait_fraction=args.wait_fraction,
        urgency_buffer_minute=args.urgency_buffer_minute,
        min_dispatch_slack_minute=args.min_dispatch_slack_minute,
        backlog_trigger_gap=args.backlog_trigger_gap,
        max_wait_cap_minute=args.max_wait_cap_minute,
    )


def serialize_result(result) -> dict:
    return {
        "feasible": result.feasible,
        "courier_count": result.courier_count,
        "failure_reason": result.failure_reason,
        "strategy": asdict(result.strategy),
        "assignments": [
            {
                "courier_id": assignment.courier_id,
                "departure_minute": assignment.departure_minute,
                "departure_hhmm": minutes_to_hhmm(assignment.departure_minute),
                "return_minute": assignment.return_minute,
                "return_hhmm": minutes_to_hhmm(assignment.return_minute),
                "order_ids": list(assignment.batch.order_ids),
                "delivery_sequence": list(assignment.batch.delivery_sequence),
                "latest_departure_minute": assignment.batch.latest_departure_minute,
                "path_nodes": list(assignment.batch.path_nodes),
            }
            for assignment in result.assignments
        ],
        "decisions": [
            {
                "decision_time": decision.decision_time,
                "decision_hhmm": minutes_to_hhmm(decision.decision_time),
                "action": decision.action,
                "courier_id": decision.courier_id,
                "pending_order_ids": list(decision.pending_order_ids),
                "selected_order_ids": list(decision.selected_order_ids),
                "selected_sequence": list(decision.selected_sequence),
                "planned_review_time": decision.planned_review_time,
                "planned_review_hhmm": (
                    minutes_to_hhmm(decision.planned_review_time)
                    if decision.planned_review_time is not None
                    else None
                ),
                "reason": decision.reason,
            }
            for decision in result.decisions
        ],
    }


def main() -> None:
    args = parse_args()
    strategy = build_strategy(args)
    campus = get_campus_map(args.campus)
    orders = load_orders(args.orders)

    if args.couriers is None:
        result = find_minimum_online_courier_count(
            campus=campus,
            orders=orders,
            config=strategy,
        )
    else:
        result = simulate_online_dispatch(
            campus=campus,
            orders=orders,
            courier_count=args.couriers,
            config=strategy,
        )

    print(f"campus={campus.name}")
    print(f"orders_file={Path(args.orders).name}")
    print(f"feasible={result.feasible}")
    print(f"couriers={result.courier_count}")
    print(f"assignments={len(result.assignments)}")
    print(f"decisions={len(result.decisions)}")
    if result.failure_reason:
        print(f"failure_reason={result.failure_reason}")

    print("sample_decisions:")
    for decision in result.decisions[: args.show_decisions]:
        review = (
            minutes_to_hhmm(decision.planned_review_time)
            if decision.planned_review_time is not None
            else "-"
        )
        print(
            "  time={time} action={action} courier={courier} orders={orders} seq={seq} review={review} reason={reason}".format(
                time=minutes_to_hhmm(decision.decision_time),
                action=decision.action,
                courier=decision.courier_id,
                orders=list(decision.selected_order_ids),
                seq=list(decision.selected_sequence),
                review=review,
                reason=decision.reason,
            )
        )

    print("sample_assignments:")
    for assignment in result.assignments[: args.show_assignments]:
        batch = assignment.batch
        print(
            "  courier={courier} depart={depart} return={return_} orders={orders} seq={seq} latest_depart={latest:.2f}".format(
                courier=assignment.courier_id,
                depart=minutes_to_hhmm(assignment.departure_minute),
                return_=minutes_to_hhmm(assignment.return_minute),
                orders=list(batch.order_ids),
                seq=list(batch.delivery_sequence),
                latest=batch.latest_departure_minute,
            )
        )

    if args.output_json:
        output_path = Path(args.output_json).resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(serialize_result(result), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"json_written={output_path}")


if __name__ == "__main__":
    main()
