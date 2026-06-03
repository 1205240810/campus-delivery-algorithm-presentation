from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

from .graph import WeightedGraph


@dataclass(frozen=True)
class CampusMap:
    name: str
    gate: str
    dorms: List[str]
    graph: WeightedGraph
    node_positions: Dict[str, Tuple[float, float]]

    def shortest_distance(self, source: str, target: str) -> float:
        distance, _ = self.graph.shortest_path(source, target)
        return distance

    def shortest_path(self, source: str, target: str) -> List[str]:
        _, path = self.graph.shortest_path(source, target)
        return path

    def all_relevant_nodes(self) -> List[str]:
        return [self.gate, *self.dorms]


def _add_branch(graph: WeightedGraph, junction: str, dorm: str, distance: float = 20) -> None:
    graph.add_edge(junction, dorm, distance)


def _build_npu_map() -> CampusMap:
    # The graph is a manual abstraction of the NPU map in the assignment.
    graph = WeightedGraph()

    graph.add_path(["x_left_base", "center", "y_base", "gate"], [300, 300, 300])

    graph.add_path(["center", "x6_j", "x4_j", "x2_j", "x1_j"], [50, 50, 50, 50])
    for junction, dorm in [("x6_j", "x6"), ("x4_j", "x4"), ("x2_j", "x2"), ("x1_j", "x1")]:
        _add_branch(graph, junction, dorm)

    graph.add_path(["x_left_base", "x7_j", "x5_j", "x3_j"], [50, 50, 50])
    for junction, dorm in [("x7_j", "x7"), ("x5_j", "x5"), ("x3_j", "x3")]:
        _add_branch(graph, junction, dorm)

    graph.add_path(["y_base", "y56_mid", "y34_mid", "y12_mid"], [50, 50, 50])
    for junction, dorms in [
        ("y56_mid", ("y5", "y6")),
        ("y34_mid", ("y3", "y4")),
        ("y12_mid", ("y1", "y2")),
    ]:
        for dorm in dorms:
            _add_branch(graph, junction, dorm)

    graph.add_path(["center", "h1_j", "h_turn", "h_top", "h2_j", "h3_j", "h4_j", "h5_j"], [800, 100, 50, 50, 50, 50, 50])
    _add_branch(graph, "h1_j", "h1")
    for junction, dorm in [("h2_j", "h2"), ("h3_j", "h3"), ("h4_j", "h4"), ("h5_j", "h5")]:
        _add_branch(graph, junction, dorm)

    dorms = [
        "x1", "x2", "x3", "x4", "x5", "x6", "x7",
        "y1", "y2", "y3", "y4", "y5", "y6",
        "h1", "h2", "h3", "h4", "h5",
    ]
    positions = {
        "gate": (760, 110),
        "y_base": (560, 110),
        "center": (360, 110),
        "x_left_base": (160, 110),
        "x6_j": (360, 70),
        "x4_j": (360, 30),
        "x2_j": (360, -10),
        "x1_j": (360, -50),
        "x6": (320, 70),
        "x4": (320, 30),
        "x2": (320, -10),
        "x1": (320, -50),
        "x7_j": (160, 70),
        "x5_j": (160, 30),
        "x3_j": (160, -10),
        "x7": (120, 70),
        "x5": (120, 30),
        "x3": (120, -10),
        "y56_mid": (560, 70),
        "y34_mid": (560, 30),
        "y12_mid": (560, -10),
        "y5": (520, 70),
        "y6": (600, 70),
        "y3": (520, 30),
        "y4": (600, 30),
        "y1": (520, -10),
        "y2": (600, -10),
        "h1_j": (360, 340),
        "h_turn": (360, 390),
        "h_top": (310, 390),
        "h2_j": (310, 440),
        "h3_j": (310, 490),
        "h4_j": (360, 540),
        "h5_j": (310, 590),
        "h1": (320, 340),
        "h2": (270, 440),
        "h3": (270, 490),
        "h4": (400, 540),
        "h5": (310, 630),
    }
    return CampusMap(name="npu", gate="gate", dorms=dorms, graph=graph, node_positions=positions)


def _build_cdut_map() -> CampusMap:
    # The graph is a manual abstraction of the CDUT map in the assignment.
    graph = WeightedGraph()

    graph.add_edge("center", "y_attach", 600)
    graph.add_edge("center", "s_top", 200)
    graph.add_edge("s_top", "x_base", 500)
    graph.add_edge("x_base", "gate", 600)
    graph.add_edge("center", "gate", 1100)
    graph.add_edge("center", "f_base", 900)
    graph.add_edge("f_base", "gate", 1300)

    graph.add_path(["f_base", "f1_j", "f2_j", "f3_j"], [50, 50, 50])
    for junction, dorm in [("f1_j", "f1"), ("f2_j", "f2"), ("f3_j", "f3")]:
        _add_branch(graph, junction, dorm)

    graph.add_path(["y_attach", "y1_j", "y3_j", "y2_mid"], [50, 50, 20])
    _add_branch(graph, "y1_j", "y1")
    _add_branch(graph, "y3_j", "y3")
    _add_branch(graph, "y2_mid", "y2")

    graph.add_path(["center", "h_row1", "h_row2", "h_row3"], [50, 50, 50])
    for junction, dorms in [
        ("h_row1", ("h1", "h2")),
        ("h_row2", ("h3", "h4")),
        ("h_row3", ("h5", "h6")),
    ]:
        for dorm in dorms:
            _add_branch(graph, junction, dorm)

    graph.add_path(["s_top", "s1_j", "s2_j"], [50, 100])
    _add_branch(graph, "s1_j", "s1")
    _add_branch(graph, "s2_j", "s2")

    graph.add_path(["x_base", "x4_j", "x_mid", "x_left_j"], [50, 50, 50])
    _add_branch(graph, "x4_j", "x4")
    for dorm in ("x5", "x6"):
        _add_branch(graph, "x_left_j", dorm)

    graph.add_path(["x_mid", "x2_j", "x1_j"], [50, 50])
    _add_branch(graph, "x2_j", "x2")
    _add_branch(graph, "x1_j", "x1")

    graph.add_path(["x2_j", "x3_j"], [50])
    _add_branch(graph, "x3_j", "x3")

    dorms = [
        "f1", "f2", "f3",
        "h1", "h2", "h3", "h4", "h5", "h6",
        "s1", "s2",
        "x1", "x2", "x3", "x4", "x5", "x6",
        "y1", "y2", "y3",
    ]
    positions = {
        "gate": (760, 140),
        "center": (360, 300),
        "f_base": (250, 60),
        "f1_j": (250, 20),
        "f2_j": (250, -20),
        "f3_j": (250, -60),
        "f1": (290, 20),
        "f2": (290, -20),
        "f3": (290, -60),
        "y_attach": (110, 300),
        "y1_j": (110, 260),
        "y3_j": (110, 310),
        "y2_mid": (70, 310),
        "y1": (150, 260),
        "y3": (150, 310),
        "y2": (30, 310),
        "h_row1": (360, 340),
        "h_row2": (360, 390),
        "h_row3": (360, 440),
        "h1": (320, 340),
        "h2": (400, 340),
        "h3": (320, 390),
        "h4": (400, 390),
        "h5": (320, 440),
        "h6": (400, 440),
        "s_top": (500, 300),
        "s1_j": (500, 340),
        "s2_j": (500, 440),
        "s1": (540, 340),
        "s2": (540, 440),
        "x_base": (760, 300),
        "x4_j": (760, 260),
        "x_mid": (760, 340),
        "x_left_j": (660, 340),
        "x1_j": (840, 340),
        "x2_j": (840, 390),
        "x3_j": (920, 390),
        "x4": (720, 240),
        "x5": (620, 390),
        "x6": (700, 390),
        "x1": (880, 340),
        "x2": (880, 390),
        "x3": (960, 390),
    }
    return CampusMap(name="cdut", gate="gate", dorms=dorms, graph=graph, node_positions=positions)


_CAMPUS_BUILDERS = {
    "npu": _build_npu_map,
    "cdut": _build_cdut_map,
}


def get_campus_map(name: str) -> CampusMap:
    try:
        return _CAMPUS_BUILDERS[name.lower()]()
    except KeyError as exc:
        available = ", ".join(sorted(_CAMPUS_BUILDERS))
        raise KeyError(f"unknown campus {name!r}; expected one of: {available}") from exc


def get_all_campuses() -> Dict[str, CampusMap]:
    return {name: builder() for name, builder in _CAMPUS_BUILDERS.items()}
