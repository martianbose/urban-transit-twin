from __future__ import annotations

from dataclasses import dataclass

from contracts.schemas import EdgeContract, InterventionPatch, ScenarioContract, ScoringWeights
from contracts.scoring import compute_scenario_score
from engine.graph.builder import TransitGraph
from engine.quality.conditions import (
    QualityWeights,
    default_edge_quality,
    quality_penalty_sec,
)
from engine.routing.router import shortest_path
from engine.sim.runner import SimSummary, run_simulation


@dataclass(frozen=True)
class QualitySnapshot:
    avg_safety: float
    avg_security: float
    avg_cleanliness: float
    avg_penalty_sec: float


@dataclass(frozen=True)
class ScenarioDiffReport:
    baseline_scenario_id: str
    candidate_scenario_id: str
    weights_version: str
    quality_version: str
    applied_interventions: int
    baseline_summary: SimSummary
    candidate_summary: SimSummary
    baseline_quality: QualitySnapshot
    candidate_quality: QualitySnapshot
    baseline_score: float
    candidate_score: float
    score_delta: float
    unserved_delta: float
    queued_delta: float
    safety_delta: float
    security_delta: float
    cleanliness_delta: float
    improved: bool


def apply_interventions(
    scenario: ScenarioContract,
    patches: list[InterventionPatch] | None = None,
) -> ScenarioContract:
    active_patches = scenario.interventions if patches is None else patches
    if not active_patches:
        return scenario

    edges_by_id: dict[str, dict] = {
        e.edge_id: e.model_dump(mode="python") for e in scenario.edges
    }

    for patch in active_patches:
        if patch.op == "add_edge":
            candidate_edge = EdgeContract.model_validate(patch.payload)
            edges_by_id[candidate_edge.edge_id] = candidate_edge.model_dump(mode="python")
            continue

        edge_data = edges_by_id.get(patch.target_id)
        if edge_data is None:
            raise ValueError(f"Intervention {patch.intervention_id} targets unknown edge {patch.target_id}")

        if patch.op == "modify_edge":
            for key in ("capacity_per_hr", "free_flow_sec", "length_m", "transfer_penalty_sec"):
                if key in patch.payload:
                    edge_data[key] = patch.payload[key]
        elif patch.op == "disable_edge":
            edge_data["capacity_per_hr"] = 1.0
            edge_data["accessibility"]["elevator_operational"] = False
        elif patch.op == "set_elevator_status":
            if "elevator_operational" not in patch.payload:
                raise ValueError(
                    f"Intervention {patch.intervention_id} requires elevator_operational in payload"
                )
            edge_data["accessibility"]["elevator_operational"] = bool(
                patch.payload["elevator_operational"]
            )

    return scenario.model_copy(
        update={"edges": [EdgeContract.model_validate(v) for v in edges_by_id.values()]}
    )


def _quality_snapshot(
    scenario: ScenarioContract,
    q_weights: QualityWeights,
) -> QualitySnapshot:
    if not scenario.edges:
        return QualitySnapshot(1.0, 1.0, 1.0, 0.0)

    profiles = [default_edge_quality(edge) for edge in scenario.edges]
    count = float(len(profiles))
    avg_safety = sum(p.safety for p in profiles) / count
    avg_security = sum(p.security for p in profiles) / count
    avg_cleanliness = sum(p.cleanliness for p in profiles) / count
    avg_penalty = sum(quality_penalty_sec(p, q_weights) for p in profiles) / count
    return QualitySnapshot(
        avg_safety=avg_safety,
        avg_security=avg_security,
        avg_cleanliness=avg_cleanliness,
        avg_penalty_sec=avg_penalty,
    )


def _avg_generalized_sec(scenario: ScenarioContract, weights: ScoringWeights) -> tuple[float, float]:
    if not scenario.demand:
        return 0.0, 0.0

    graph = TransitGraph.from_scenario(scenario)
    all_weighted = 0.0
    step_free_weighted = 0.0
    total_pax = 0.0

    for item in scenario.demand:
        route_any = shortest_path(
            graph, item.origin_node_id, item.dest_node_id, require_step_free=False, weights=weights
        )
        route_sf = shortest_path(
            graph, item.origin_node_id, item.dest_node_id, require_step_free=True, weights=weights
        )
        cost_any = route_any.generalized_cost_sec if route_any else weights.w_unserved_penalty_sec
        cost_sf = route_sf.generalized_cost_sec if route_sf else weights.w_unserved_penalty_sec

        all_weighted += item.pax_count * cost_any
        step_free_weighted += item.pax_count * cost_sf
        total_pax += item.pax_count

    denom = max(1.0, total_pax)
    return all_weighted / denom, step_free_weighted / denom


def diff_scenarios(
    baseline: ScenarioContract,
    candidate: ScenarioContract | None = None,
    *,
    weights: ScoringWeights | None = None,
    quality_weights: QualityWeights | None = None,
) -> ScenarioDiffReport:
    w = weights or ScoringWeights()
    qw = quality_weights or QualityWeights()
    cand = candidate if candidate is not None else apply_interventions(baseline)

    base_summary = run_simulation(baseline)
    cand_summary = run_simulation(cand)

    base_q = _quality_snapshot(baseline, qw)
    cand_q = _quality_snapshot(cand, qw)

    base_avg, base_sf_avg = _avg_generalized_sec(baseline, w)
    cand_avg, cand_sf_avg = _avg_generalized_sec(cand, w)

    base_score = compute_scenario_score(
        avg_generalized_sec=base_avg,
        avg_step_free_generalized_sec=base_sf_avg,
        unserved_pax=base_summary.unserved_pax,
        total_demand_pax=max(1.0, base_summary.total_spawned),
        weights=w,
    ) + base_q.avg_penalty_sec

    cand_score = compute_scenario_score(
        avg_generalized_sec=cand_avg,
        avg_step_free_generalized_sec=cand_sf_avg,
        unserved_pax=cand_summary.unserved_pax,
        total_demand_pax=max(1.0, cand_summary.total_spawned),
        weights=w,
    ) + cand_q.avg_penalty_sec

    score_delta = cand_score - base_score
    return ScenarioDiffReport(
        baseline_scenario_id=baseline.scenario_id,
        candidate_scenario_id=cand.scenario_id,
        weights_version=w.weights_version,
        quality_version=qw.quality_version,
        applied_interventions=len(baseline.interventions) if candidate is None else 0,
        baseline_summary=base_summary,
        candidate_summary=cand_summary,
        baseline_quality=base_q,
        candidate_quality=cand_q,
        baseline_score=base_score,
        candidate_score=cand_score,
        score_delta=score_delta,
        unserved_delta=cand_summary.unserved_pax - base_summary.unserved_pax,
        queued_delta=cand_summary.total_queued - base_summary.total_queued,
        safety_delta=cand_q.avg_safety - base_q.avg_safety,
        security_delta=cand_q.avg_security - base_q.avg_security,
        cleanliness_delta=cand_q.avg_cleanliness - base_q.avg_cleanliness,
        improved=score_delta < 0.0,
    )
