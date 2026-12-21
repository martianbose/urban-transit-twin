from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict

from contracts.schemas import ScenarioContract
from engine.optimizer.diff import apply_interventions, diff_scenarios
from engine.sim.runner import SimSummary, run_simulation

app = FastAPI(title="Urban Transit Twin API", version="0.2.0")
FIXTURE_PATH = Path("contracts/fixtures/w0_baseline_tiny.json")


class DiffRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    baseline: ScenarioContract
    candidate: ScenarioContract | None = None


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/simulate", response_model=SimSummary)
def simulate_baseline() -> SimSummary:
    if not FIXTURE_PATH.exists():
        raise HTTPException(status_code=404, detail="Baseline fixture not found")
    data = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    scenario = ScenarioContract.model_validate(data)
    return run_simulation(scenario)


@app.post("/diff")
def diff_endpoint(request: DiffRequest) -> dict[str, Any]:
    candidate = (
        request.candidate
        if request.candidate is not None
        else apply_interventions(request.baseline)
    )
    report = diff_scenarios(request.baseline, candidate)
    return asdict(report)
