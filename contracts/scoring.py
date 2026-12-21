from __future__ import annotations

from contracts.schemas import ScoringWeights


def compute_scenario_score(
    *,
    avg_generalized_sec: float,
    avg_step_free_generalized_sec: float,
    unserved_pax: float,
    total_demand_pax: float,
    weights: ScoringWeights,
) -> float:
    equity_detour = weights.w_detour_equity * max(
        0.0, avg_step_free_generalized_sec - avg_generalized_sec
    )
    unserved_ratio = unserved_pax / max(1.0, total_demand_pax)
    unserved_penalty = weights.w_unserved_penalty_sec * unserved_ratio
    return avg_generalized_sec + equity_detour + unserved_penalty
