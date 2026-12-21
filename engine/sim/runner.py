from __future__ import annotations

from dataclasses import dataclass

from contracts.schemas import ScenarioContract
from engine.graph.builder import TransitGraph
from engine.routing.router import shortest_path


@dataclass(frozen=True)
class SimSummary:
    scenario_id: str
    total_spawned: float
    total_arrived: float
    total_queued: float
    unserved_pax: float
    max_queue_pax: float
    conservation_max_err: float
    passed_conservation: bool


def bpr_travel_time_sec(free_flow_sec: float, flow_per_hr: float, capacity_per_hr: float) -> float:
    cap = max(1.0, capacity_per_hr)
    ratio = max(0.0, flow_per_hr) / cap
    return free_flow_sec * (1.0 + 0.15 * (ratio**4))


def run_simulation(scenario: ScenarioContract) -> SimSummary:
    graph = TransitGraph.from_scenario(scenario)
    bucket_hours = scenario.bucket_seconds / 3600.0
    queues: dict[str, float] = {n.node_id: 0.0 for n in scenario.nodes}

    demand_by_bucket: dict[int, list] = {}
    for item in scenario.demand:
        demand_by_bucket.setdefault(item.bucket_idx, []).append(item)

    total_spawned = 0.0
    total_arrived = 0.0
    unserved_pax = 0.0
    max_queue_pax = 0.0
    conservation_max_err = 0.0

    for t in range(scenario.horizon_buckets):
        spawned_t = 0.0
        arrived_t = 0.0
        outflow_t = 0.0
        queue_start_t = sum(queues.values())

        for item in demand_by_bucket.get(t, []):
            route = shortest_path(
                graph,
                item.origin_node_id,
                item.dest_node_id,
                require_step_free=item.require_step_free,
            )
            spawned_t += item.pax_count
            total_spawned += item.pax_count

            if route is None or len(route.path_edge_ids) == 0:
                unserved_pax += item.pax_count
                continue

            first_edge = graph.edges_by_id[route.path_edge_ids[0]]
            cap_this_bucket = first_edge.capacity_per_hr * bucket_hours
            available = queues[item.origin_node_id] + item.pax_count
            moved = min(available, cap_this_bucket)
            leftover = available - moved

            queues[item.origin_node_id] = leftover
            outflow_t += moved
            arrived_t += moved
            total_arrived += moved

        queue_end_t = sum(queues.values())
        max_queue_pax = max(max_queue_pax, queue_end_t)

        # Balance check for this time bucket (no created/destroyed passengers)
        bucket_err = abs((queue_start_t + spawned_t) - (queue_end_t + arrived_t))
        conservation_max_err = max(conservation_max_err, bucket_err)
        _ = outflow_t

    total_queued = sum(queues.values())
    run_err = abs(total_spawned - (total_arrived + total_queued + unserved_pax))
    conservation_max_err = max(conservation_max_err, run_err)

    return SimSummary(
        scenario_id=scenario.scenario_id,
        total_spawned=total_spawned,
        total_arrived=total_arrived,
        total_queued=total_queued,
        unserved_pax=unserved_pax,
        max_queue_pax=max_queue_pax,
        conservation_max_err=conservation_max_err,
        passed_conservation=conservation_max_err <= scenario.conservation_eps,
    )
