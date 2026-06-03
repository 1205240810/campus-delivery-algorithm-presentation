from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List

from .constants import DELIVERY_DEADLINE_MINUTES


@dataclass(frozen=True)
class Order:
    order_id: str
    arrival_minute: int
    weight_kg: float
    destination: str
    source_file: str | None = None

    @property
    def deadline_minute(self) -> int:
        return self.arrival_minute + DELIVERY_DEADLINE_MINUTES


def parse_hhmm_to_minutes(value: str) -> int:
    hour, minute = value.strip().split(":")
    return int(hour) * 60 + int(minute)


def minutes_to_hhmm(value: float) -> str:
    total_minutes = int(round(value))
    hour = total_minutes // 60
    minute = total_minutes % 60
    return f"{hour:02d}:{minute:02d}"


def _normalize_row(row: list[str]) -> list[str]:
    return [item.strip() for item in row]


def load_orders(path: str | Path) -> List[Order]:
    path = Path(path)
    orders: List[Order] = []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        for row in reader:
            row = _normalize_row(row)
            if not row:
                continue
            if row[0] == "订单编号":
                continue
            if len(row) < 4:
                raise ValueError(f"invalid order row in {path}: {row}")
            orders.append(
                Order(
                    order_id=row[0],
                    arrival_minute=parse_hhmm_to_minutes(row[1]),
                    weight_kg=float(row[2]),
                    destination=row[3],
                    source_file=path.name,
                )
            )
    return orders


def load_orders_from_paths(paths: Iterable[str | Path]) -> List[Order]:
    orders: List[Order] = []
    for path in paths:
        orders.extend(load_orders(path))
    return orders
