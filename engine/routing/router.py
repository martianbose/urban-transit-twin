from __future__ import annotations

import heapq
from dataclasses import dataclass

from contracts.schemas import EdgeContract, ScoringWeights
from engine.graph.builder import TransitGraph, is_edge_accessible


@dataclass(frozen=True)
class RouteResult:
    path_node_ids: list[str]
    path_edge_ids: list[str]
    generalized_cost_sec: float
    transfer_count: int


def edge_cost_sec(edge: EdgeContract, weights: ScoringWeights) -> float:
    if edge.mode in {"walk", "xfer"}:
        base = edge.free_flow_sec * weights.w_walk
    else:
        base = edge.free_flow_sec * weights.w_in_vehicle
    transfer = weights.w_transfer_sec if edge.mode == "xfer" else edge.transfer_penalty_sec
    return base + transfer


def shortest_path(
    graph: TransitGraph,
    origin_id: str,
    dest_id: str,
    *,
    require_step_free: bool = False,
    weights: ScoringWeights | None = None,
) -> RouteResult | None:
    if origin_id not in graph.nodes or dest_id not in graph.nodes:
        return None
    if origin_id == dest_id:
        return RouteResult([origin_id], [], 0.0, 0)

    w = weights or ScoringWeights()
    pq: list[tuple[float, str, list[str], list[str], int]] = [(0.0, origin_id, [origin_id], [], 0)]
    best_cost: dict[str, float] = {origin_id: 0.0}

    while pq:
        cost, node_id, nodes_path, edges_path, xfers = heapq.heappop(pq)
        if node_id == dest_id:
            return RouteResult(nodes_path, edges_path, cost, xfers)
        if cost > best_cost.get(node_id, float("inf")):
            continue

        for edge in graph.adjacency.get(node_id, []):
            if require_step_free and not is_edge_accessible(edge):
                continue
            nxt_cost = cost + edge_cost_sec(edge, w)
            if nxt_cost < best_cost.get(edge.dst, float("inf")):
                best_cost[edge.dst] = nxt_cost
                nxt_xfers = xfers + (1 if edge.mode == "xfer" else 0)
                heapq.heappush(
                    pq,
                    (
                        nxt_cost,
                        edge.dst,
                        nodes_path + [edge.dst],
                        edges_path + [edge.edge_id],
                        nxt_xfers,
                    ),
                )
    return None
