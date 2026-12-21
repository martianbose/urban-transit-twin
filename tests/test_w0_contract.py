import json
from pathlib import Path

from contracts.schemas import ScenarioContract


def test_fixture_validates_against_contract():
    fixture_path = Path("contracts/fixtures/w0_baseline_tiny.json")
    data = json.loads(fixture_path.read_text(encoding="utf-8"))
    scenario = ScenarioContract.model_validate(data)
    assert scenario.scenario_id == "scn_w0_baseline_tiny"
    assert len(scenario.nodes) == 3
    assert len(scenario.edges) == 3
