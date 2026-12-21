import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from api.main import app
from contracts.schemas import ScenarioContract


def test_rejects_extra_fields_under_forbid():
    data = json.loads(Path("contracts/fixtures/w0_baseline_tiny.json").read_text(encoding="utf-8"))
    data["unexpected_field"] = "nope"
    with pytest.raises(ValidationError):
        ScenarioContract.model_validate(data)


def test_rejects_unknown_demand_node():
    data = json.loads(Path("contracts/fixtures/w0_baseline_tiny.json").read_text(encoding="utf-8"))
    data["demand"][0]["origin_node_id"] = "nonexistent_node"
    with pytest.raises(ValidationError):
        ScenarioContract.model_validate(data)


def test_api_diff_endpoint_returns_quality_deltas():
    surge_path = Path("data/scenarios/hub_surge.json")
    if not surge_path.exists():
        pytest.skip("hub_surge.json not yet written on disk")

    baseline = json.loads(surge_path.read_text(encoding="utf-8"))
    client = TestClient(app)

    resp = client.post("/diff", json={"baseline": baseline})
    assert resp.status_code == 200
    body = resp.json()
    for key in (
        "baseline_score",
        "candidate_score",
        "score_delta",
        "safety_delta",
        "security_delta",
        "cleanliness_delta",
        "improved",
    ):
        assert key in body
    assert body["candidate_summary"]["passed_conservation"] is True
