from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from campus_delivery import (  # noqa: E402
    check_courier_count_feasible,
    check_online_dispatch_feasible,
    get_campus_map,
    load_orders,
    find_minimum_courier_count,
    find_minimum_online_courier_count,
    select_batch_evaluations,
)
from campus_delivery.constants import DELIVERY_DEADLINE_MINUTES  # noqa: E402


DATA_DIR = ROOT / "data" / "raw" / "orders"


class DispatchRegressionTest(unittest.TestCase):
    def test_deadline_uses_shared_constant(self) -> None:
        order = load_orders(DATA_DIR / "npu-monday.txt")[0]
        self.assertEqual(order.deadline_minute, order.arrival_minute + DELIVERY_DEADLINE_MINUTES)

    def test_batch_keeps_non_dominated_sequences(self) -> None:
        campus = get_campus_map("npu")
        orders_by_id = {order.order_id: order for order in load_orders(DATA_DIR / "npu-monday.txt")}
        evaluations = select_batch_evaluations(campus, [orders_by_id["12"], orders_by_id["14"]])
        sequences = {evaluation.delivery_sequence for evaluation in evaluations}
        self.assertIn(("12", "14"), sequences)
        self.assertIn(("14", "12"), sequences)

    def test_cdut_tuesday_minimum_regression(self) -> None:
        campus = get_campus_map("cdut")
        orders = load_orders(DATA_DIR / "cdut-tuesday.txt")
        result = find_minimum_courier_count(campus, orders)
        self.assertTrue(result.feasible)
        self.assertEqual(result.courier_count, 24)

    def test_cdut_tuesday_check_is_monotone_near_boundary(self) -> None:
        campus = get_campus_map("cdut")
        orders = load_orders(DATA_DIR / "cdut-tuesday.txt")
        feasibility = [
            check_courier_count_feasible(campus, orders, courier_count).feasible
            for courier_count in range(22, 29)
        ]
        self.assertEqual(feasibility, [False, False, True, True, True, True, True])

    def test_offline_can_match_online_witness_on_npu_tuesday(self) -> None:
        campus = get_campus_map("npu")
        orders = load_orders(DATA_DIR / "npu-tuesday.txt")
        offline = find_minimum_courier_count(campus, orders)
        online = find_minimum_online_courier_count(campus, orders)
        self.assertTrue(offline.feasible)
        self.assertTrue(online.feasible)
        self.assertLessEqual(offline.courier_count, online.courier_count)
        self.assertEqual(offline.courier_count, 19)

    def test_scored_offline_improves_npu_boundaries(self) -> None:
        campus = get_campus_map("npu")
        monday = find_minimum_courier_count(campus, load_orders(DATA_DIR / "npu-monday.txt"))
        wednesday = find_minimum_courier_count(campus, load_orders(DATA_DIR / "npu-Wednesday.txt"))
        self.assertEqual(monday.courier_count, 21)
        self.assertEqual(wednesday.courier_count, 19)

    def test_online_npu_wednesday_minimum_regression(self) -> None:
        campus = get_campus_map("npu")
        orders = load_orders(DATA_DIR / "npu-Wednesday.txt")
        result = find_minimum_online_courier_count(campus, orders)
        self.assertTrue(result.feasible)
        self.assertEqual(result.courier_count, 20)
        feasibility = [
            check_online_dispatch_feasible(campus, orders, courier_count).feasible
            for courier_count in range(18, 24)
        ]
        self.assertEqual(feasibility, [False, False, True, True, True, True])


if __name__ == "__main__":
    unittest.main()
