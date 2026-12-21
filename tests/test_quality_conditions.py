import json
from pathlib import Path

import pytest

from contracts.schemas import ScenarioContract
from engine.graph.builder import TransitGraph
from engine.quality.conditions import (
    QualityProfile,
    apply_quality_intervention,
    default_edge_quality,
    default_node_quality,
    quality_penalty_sec,
    score_with_quality,
)


def test_quality_penalties_increase_when_conditions_degrade():
    good = QualityProfile(safety=0.95, security=0.95, cleanliness=0.95)
    degraded = QualityProfile(safety=0.35, security=0.40, cleanliness=0.30)

    assert quality_penalty_sec(degraded) > quality_penalty_sec(good)
    assert score_with_quality(500.0, [degraded]) > score_with_quality(500.0, [good])


def test_quality_bounds_enforced():
    with pytest.raises(ValueError):
        QualityProfile(safety=1.2, security=0.8, cleanliness=0.8)

    updated = apply_quality_intervention(
        QualityProfile(0.5, 0.5, 0.5),
        metric="cleanliness",
        value=0.9,
    )
    assert updated.cleanliness == 0.9


def test_fixture_defaults_produce_profiles():
    data = json.loads(Path("contracts/fixtures/w0_baseline_tiny.json").read_text(encoding="utf-8"))
    scenario = ScenarioContract.model_validate(data)
    graph = TransitGraph.from_scenario(scenario)

    edge_profiles = [default_edge_quality(e) for e in graph.edges_by_id.values()]
    node_profiles = [default_node_quality(n) for n in graph.nodes.values()]
    assert len(edge_profiles) == len(scenario.edges)
    assert len(node_profiles) == len(scenario.nodes)
