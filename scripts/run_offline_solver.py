from __future__ import annotations

import argparse
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from campus_delivery import (  # noqa: E402
    find_minimum_courier_count,
    get_campus_map,
    load_orders,
    minutes_to_hhmm,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the offline courier minimization solver.")
    parser.add_argument("--campus", choices=["npu", "cdut"], required=True)
    parser.add_argument("--orders", required=True, help="path to one order file")
    parser.add_argument("--max-batch-size", type=int, default=4)
    parser.add_argument("--candidate-pool-size", type=int, default=8)
    parser.add_argument("--seed-limit", type=int, default=4)
    parser.add_argument("--show-assignments", type=int, default=10, help="number of assignments to print")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    campus = get_campus_map(args.campus)
    orders = load_orders(args.orders)
    result = find_minimum_courier_count(
        campus=campus,
        orders=orders,
        max_batch_size=args.max_batch_size,
        candidate_pool_size=args.candidate_pool_size,
        seed_limit=args.seed_limit,
    )

    print(f"campus={campus.name}")
    print(f"orders_file={Path(args.orders).name}")
    print(f"minimum_couriers={result.courier_count}")
    print(f"assignments={len(result.assignments)}")

    for assignment in result.assignments[: args.show_assignments]:
        batch = assignment.batch
        print(
            "courier={courier} depart={depart} return={return_} orders={orders} seq={seq} latest_depart={latest:.2f}".format(
                courier=assignment.courier_id,
                depart=minutes_to_hhmm(assignment.departure_minute),
                return_=minutes_to_hhmm(assignment.return_minute),
                orders=list(batch.order_ids),
                seq=list(batch.delivery_sequence),
                latest=batch.latest_departure_minute,
            )
        )


if __name__ == "__main__":
    main()
