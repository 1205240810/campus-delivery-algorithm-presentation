from __future__ import annotations

import argparse
import time
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from campus_delivery import get_campus_map, load_orders  # noqa: E402
from campus_delivery import offline  # noqa: E402


DATA_DIR = ROOT / "data" / "raw" / "orders"
CASES = (
    ("npu", "npu-monday.txt"),
    ("npu", "npu-tuesday.txt"),
    ("npu", "npu-Wednesday.txt"),
    ("cdut", "cdut-monday.txt"),
    ("cdut", "cdut-tuesday.txt"),
    ("cdut", "cdut-Wednesday.txt"),
)


CONFIGS = (
    {
        "name": "balanced",
        "candidate_pool_size": 8,
        "seed_limit": 3,
        "lookahead_window": 3.0,
        "lookahead_limit": 28,
        "seed_pool_cap": 14,
        "wait_gain": 0.12,
        "pressure": 0.68,
        "hard_slack": 1.2,
    },
    {
        "name": "larger-fit-pool",
        "candidate_pool_size": 10,
        "seed_limit": 4,
        "lookahead_window": 3.0,
        "lookahead_limit": 32,
        "seed_pool_cap": 16,
        "wait_gain": 0.12,
        "pressure": 0.70,
        "hard_slack": 1.2,
    },
    {
        "name": "decisive-dispatch",
        "candidate_pool_size": 8,
        "seed_limit": 4,
        "lookahead_window": 2.5,
        "lookahead_limit": 24,
        "seed_pool_cap": 14,
        "wait_gain": 0.18,
        "pressure": 0.62,
        "hard_slack": 1.5,
    },
    {
        "name": "patient-spatial",
        "candidate_pool_size": 10,
        "seed_limit": 4,
        "lookahead_window": 4.0,
        "lookahead_limit": 36,
        "seed_pool_cap": 16,
        "wait_gain": 0.08,
        "pressure": 0.74,
        "hard_slack": 1.0,
    },
)


def apply_config(config: dict) -> None:
    offline.LOOKAHEAD_WINDOW_MINUTES = config["lookahead_window"]
    offline.LOOKAHEAD_ORDER_LIMIT = config["lookahead_limit"]
    offline.SEED_POOL_CAP = config["seed_pool_cap"]
    offline.WAIT_GAIN_THRESHOLD = config["wait_gain"]
    offline.DISPATCH_PRESSURE_THRESHOLD = config["pressure"]
    offline.HARD_DISPATCH_SLACK_MINUTES = config["hard_slack"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Tune offline dispatch scoring parameters.")
    parser.add_argument("--config", choices=[item["name"] for item in CONFIGS])
    parser.add_argument("--case", help="single order file, e.g. npu-tuesday.txt")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    configs = [item for item in CONFIGS if args.config in (None, item["name"])]
    cases = [item for item in CASES if args.case in (None, item[1])]

    for config in configs:
        apply_config(config)
        print(f"CONFIG {config['name']}")
        total_couriers = 0
        total_seconds = 0.0
        for campus_name, filename in cases:
            campus = get_campus_map(campus_name)
            orders = load_orders(DATA_DIR / filename)
            start = time.perf_counter()
            result = offline.find_minimum_courier_count(
                campus=campus,
                orders=orders,
                candidate_pool_size=config["candidate_pool_size"],
                seed_limit=config["seed_limit"],
            )
            elapsed = time.perf_counter() - start
            total_couriers += result.courier_count
            total_seconds += elapsed
            print(
                f"  {filename:<18} couriers={result.courier_count:<2} "
                f"assignments={len(result.assignments):<4} seconds={elapsed:.2f}",
                flush=True,
            )
        print(f"  total_couriers={total_couriers} total_seconds={total_seconds:.2f}")


if __name__ == "__main__":
    main()
