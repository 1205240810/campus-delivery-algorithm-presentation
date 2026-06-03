from __future__ import annotations

from dataclasses import dataclass
import heapq
from math import inf
from typing import Dict, Iterable, List, Tuple


@dataclass(frozen=True)
class ShortestPathResult:
    distances: Dict[str, float]
    previous: Dict[str, str | None]


class WeightedGraph:
    """Small undirected weighted graph with Dijkstra shortest paths."""

    def __init__(self) -> None:
        self._adjacency: Dict[str, Dict[str, float]] = {}

    @property
    def nodes(self) -> List[str]:
        return sorted(self._adjacency)

    @property
    def edges(self) -> List[Tuple[str, str, float]]:
        unique_edges: List[Tuple[str, str, float]] = []
        for u, neighbors in self._adjacency.items():
            for v, weight in neighbors.items():
                if u < v:
                    unique_edges.append((u, v, weight))
        unique_edges.sort()
        return unique_edges

    def add_edge(self, u: str, v: str, weight: float) -> None:
        if weight <= 0:
            raise ValueError("edge weight must be positive")
        self._adjacency.setdefault(u, {})
        self._adjacency.setdefault(v, {})
        self._adjacency[u][v] = weight
        self._adjacency[v][u] = weight

    def add_path(self, nodes: Iterable[str], weights: Iterable[float]) -> None:
        path_nodes = list(nodes)
        path_weights = list(weights)
        if len(path_nodes) < 2:
            raise ValueError("path must contain at least two nodes")
        if len(path_weights) != len(path_nodes) - 1:
            raise ValueError("weights length must equal len(nodes) - 1")
        for idx, weight in enumerate(path_weights):
            self.add_edge(path_nodes[idx], path_nodes[idx + 1], weight)

    def neighbors(self, node: str) -> Dict[str, float]:
        return dict(self._adjacency[node])

    def dijkstra(self, source: str) -> ShortestPathResult:
        if source not in self._adjacency:
            raise KeyError(f"unknown source node: {source}")

        distances = {node: inf for node in self._adjacency}
        previous: Dict[str, str | None] = {node: None for node in self._adjacency}
        distances[source] = 0.0

        heap: List[Tuple[float, str]] = [(0.0, source)]
        while heap:
            current_dist, node = heapq.heappop(heap)
            if current_dist > distances[node]:
                continue
            for neighbor, weight in self._adjacency[node].items():
                candidate = current_dist + weight
                if candidate < distances[neighbor]:
                    distances[neighbor] = candidate
                    previous[neighbor] = node
                    heapq.heappush(heap, (candidate, neighbor))

        return ShortestPathResult(distances=distances, previous=previous)

    def shortest_path(self, source: str, target: str) -> Tuple[float, List[str]]:
        result = self.dijkstra(source)
        distance = result.distances[target]
        if distance == inf:
            raise ValueError(f"no path from {source} to {target}")

        path = [target]
        node = target
        while node != source:
            prev = result.previous[node]
            if prev is None:
                raise ValueError(f"no path from {source} to {target}")
            path.append(prev)
            node = prev
        path.reverse()
        return distance, path
