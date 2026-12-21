from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, HTTPException

from contracts.schemas import ScenarioContract
from engine.sim.runner import SimSummary, run_simulation

app = FastAPI(title="Urban Transit Twin API", version="0.1.0")
FIXTURE_PATH = Path("contracts/fixtures/w0_baseline_tiny.json")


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
