from __future__ import annotations

from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

Mode = Literal["metro", "rail", "bus", "hwy", "walk", "xfer"]
IdStr = Annotated[str, Field(min_length=3, max_length=128)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class AccessibilitySpec(StrictModel):
    step_free: bool
    elevator_operational: bool = True
    max_grade_pct: float = Field(ge=0.0, le=30.0, default=0.0)
    tactile_paving: bool = False


class NodeContract(StrictModel):
    node_id: IdStr
    kind: Literal["hub", "stn", "stop", "junc", "wp"]
    name: str
    lat: float = Field(ge=-90.0, le=90.0)
    lon: float = Field(ge=-180.0, le=180.0)
    is_accessible_hub: bool = True
    concourse_area_m2: float = Field(gt=0.0, default=500.0)


class EdgeContract(StrictModel):
    edge_id: IdStr
    src: IdStr
    dst: IdStr
    mode: Mode
    length_m: float = Field(gt=0.0)
    free_flow_sec: float = Field(gt=0.0)
    capacity_per_hr: float = Field(gt=0.0)
    transfer_penalty_sec: float = Field(ge=0.0, default=0.0)
    accessibility: AccessibilitySpec

    @model_validator(mode="after")
    def validate_distinct_endpoints(self) -> "EdgeContract":
        if self.src == self.dst:
            raise ValueError(f"Edge {self.edge_id} cannot have src == dst ({self.src})")
        return self


class DemandBucket(StrictModel):
    bucket_idx: int = Field(ge=0)
    origin_node_id: IdStr
    dest_node_id: IdStr
    pax_count: float = Field(ge=0.0)
    require_step_free: bool = False


class InterventionPatch(StrictModel):
    intervention_id: IdStr
    op: Literal["add_edge", "modify_edge", "disable_edge", "set_elevator_status"]
    target_id: IdStr
    payload: dict[str, float | int | bool | str]


class ScenarioContract(StrictModel):
    schema_version: Literal["0.1.0"] = "0.1.0"
    scenario_id: IdStr
    anchor_utc: str
    bucket_seconds: int = Field(gt=0, default=300)
    horizon_buckets: int = Field(gt=0, default=24)
    conservation_eps: float = Field(gt=0.0, default=1e-6)
    nodes: list[NodeContract]
    edges: list[EdgeContract]
    demand: list[DemandBucket]
    interventions: list[InterventionPatch] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_node_references(self) -> "ScenarioContract":
        node_ids = {n.node_id for n in self.nodes}
        for e in self.edges:
            if e.src not in node_ids or e.dst not in node_ids:
                raise ValueError(f"Edge {e.edge_id} references unknown node")
        for d in self.demand:
            if d.origin_node_id not in node_ids or d.dest_node_id not in node_ids:
                raise ValueError(f"Demand bucket references unknown origin/dest node")
        return self


class ScoringWeights(StrictModel):
    weights_version: str = "0.1.0"
    w_in_vehicle: float = 1.0
    w_wait: float = 1.5
    w_walk: float = 1.8
    w_transfer_sec: float = 300.0
    w_detour_equity: float = 0.35
    w_unserved_penalty_sec: float = 3600.0
