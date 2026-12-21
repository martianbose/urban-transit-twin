import json
from pathlib import Path

from contracts.schemas import ScenarioContract
from engine.graph.builder import TransitGraph
from engine.routing.router import shortest_path
from engine.sim.runner import run_simulation


def test_step_free_routing_and_conservation():
    data = json.loads(Path("contracts/fixtures/w0_baseline_tiny.json").read_text(encoding="utf-8"))
    scenario = ScenarioContract.model_validate(data)
    graph = TransitGraph.from_scenario(scenario)

    route = shortest_path(graph, "hub_airport_t1", "stn_rail_central", require_step_free=True)
    assert route is not None
    assert route.path_edge_ids == ["e_rail_air_rail"]

    summary = run_simulation(scenario)
    assert summary.passed_conservation is True
    assert summary.conservation_max_err <= scenario.conservation_eps
