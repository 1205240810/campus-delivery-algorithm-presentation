"""Core graph utilities for the campus delivery project."""

from .campus_maps import CampusMap, get_all_campuses, get_campus_map
from .graph import WeightedGraph
from .offline import (
    BatchEvaluation,
    CourierAssignment,
    SimulationResult,
    check_courier_count_feasible,
    find_minimum_courier_count,
    generate_feasible_batches,
    select_batch_evaluations,
    select_best_batch_evaluation,
)
from .online import (
    OnlineDecision,
    OnlineSimulationResult,
    OnlineStrategyConfig,
    check_online_dispatch_feasible,
    find_minimum_online_courier_count,
    simulate_online_dispatch,
)
from .orders import Order, load_orders, minutes_to_hhmm, parse_hhmm_to_minutes

__all__ = [
    "BatchEvaluation",
    "CampusMap",
    "OnlineDecision",
    "OnlineSimulationResult",
    "OnlineStrategyConfig",
    "CourierAssignment",
    "Order",
    "SimulationResult",
    "WeightedGraph",
    "check_courier_count_feasible",
    "check_online_dispatch_feasible",
    "find_minimum_courier_count",
    "find_minimum_online_courier_count",
    "generate_feasible_batches",
    "get_all_campuses",
    "get_campus_map",
    "load_orders",
    "minutes_to_hhmm",
    "parse_hhmm_to_minutes",
    "select_batch_evaluations",
    "select_best_batch_evaluation",
    "simulate_online_dispatch",
]
