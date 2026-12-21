from __future__ import annotations

from dataclasses import dataclass
from contracts.schemas import EdgeContract, NodeContract, ScenarioContract


def is_edge_accessible(edge: EdgeContract) -> bool:
    acc = edge.accessibility
    return bool(acc.step_free and acc.elevator_operational and acc.max_grade_pct <= 8.0)


@dataclass(frozen=True)
class TransitGraph:
    nodes: dict[str, NodeContract]
    adjacency: dict[str, list[EdgeContract]]
    edges_by_id: dict[str, EdgeContract]

    @classmethod
    def from_scenario(cls, scenario: ScenarioContract) -> "TransitGraph":
        nodes = {n.node_id: n for n in scenario.nodes}
        adjacency: dict[str, list[EdgeContract]] = {n_id: [] for n_id in nodes}
        edges_by_id: dict[str, EdgeContract] = {}

        for edge in scenario.edges:
            adjacency.setdefault(edge.src, []).append(edge)
            edges_by_id[edge.edge_id] = edge

        return cls(nodes=nodes, adjacency=adjacency, edges_by_id=edges_by_id)
