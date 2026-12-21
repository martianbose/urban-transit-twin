import json
from pathlib import Path


def test_fixture_exists_and_is_valid_json():
    fixture_path = Path("contracts/fixtures/w0_baseline_tiny.json")
    data = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert data["scenario_id"] == "scn_w0_baseline_tiny"
    assert len(data["nodes"]) == 3
    assert len(data["edges"]) == 3
