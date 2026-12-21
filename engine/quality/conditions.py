from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from contracts.schemas import EdgeContract, NodeContract, ScoringWeights


@dataclass(frozen=True)
class QualityProfile:
    safety: float = 0.85
    security: float = 0.85
    cleanliness: float = 0.85

    def __post_init__(self) -> None:
        for field_name in ("safety", "security", "cleanliness"):
            val = getattr(self, field_name)
            if not (0.0 <= val <= 1.0):
                raise ValueError(f"{field_name} must be in [0.0, 1.0], got {val}")

    @property
    def composite_score(self) -> float:
        return (self.safety + self.security + self.cleanliness) / 3.0


@dataclass(frozen=True)
class QualityWeights:
    w_safety_sec: float = 90.0
    w_security_sec: float = 90.0
    w_cleanliness_sec: float = 45.0
    quality_version: str = "q_v0.1"


def default_edge_quality(edge: EdgeContract) -> QualityProfile:
    mode_defaults: dict[str, QualityProfile] = {
        "rail": QualityProfile(0.92, 0.90, 0.88),
        "metro": QualityProfile(0.90, 0.88, 0.84),
        "bus": QualityProfile(0.84, 0.82, 0.82),
        "hwy": QualityProfile(0.78, 0.80, 0.85),
        "walk": QualityProfile(0.80, 0.76, 0.80),
        "xfer": QualityProfile(0.82, 0.78, 0.79),
    }
    profile = mode_defaults.get(edge.mode, QualityProfile())
    # Tie tactile paving & operational elevators gently to baseline perception
    if not edge.accessibility.tactile_paving:
        profile = QualityProfile(
            safety=max(0.0, profile.safety - 0.05),
            security=profile.security,
            cleanliness=profile.cleanliness,
        )
    if not edge.accessibility.elevator_operational:
        profile = QualityProfile(
            safety=profile.safety,
            security=max(0.0, profile.security - 0.05),
            cleanliness=profile.cleanliness,
        )
    return profile


def default_node_quality(node: NodeContract) -> QualityProfile:
    kind_defaults: dict[str, QualityProfile] = {
        "hub": QualityProfile(0.90, 0.90, 0.88),
        "stn": QualityProfile(0.86, 0.85, 0.83),
        "stop": QualityProfile(0.80, 0.78, 0.80),
        "wp": QualityProfile(0.76, 0.72, 0.75),
    }
    return kind_defaults.get(node.kind, QualityProfile())


def quality_penalty_sec(
    profile: QualityProfile,
    weights: QualityWeights | None = None,
) -> float:
    w = weights or QualityWeights()
    return (
        (1.0 - profile.safety) * w.w_safety_sec
        + (1.0 - profile.security) * w.w_security_sec
        + (1.0 - profile.cleanliness) * w.w_cleanliness_sec
    )


def apply_quality_intervention(
    current: QualityProfile,
    *,
    metric: Literal["safety", "security", "cleanliness"],
    value: float,
) -> QualityProfile:
    if not (0.0 <= value <= 1.0):
        raise ValueError(f"value must be in [0.0, 1.0], got {value}")
    data = {
        "safety": current.safety,
        "security": current.security,
        "cleanliness": current.cleanliness,
    }
    data[metric] = value
    return QualityProfile(**data)


def score_with_quality(
    base_score: float,
    profiles: list[QualityProfile],
    scoring_weights: ScoringWeights | None = None,
    quality_weights: QualityWeights | None = None,
) -> float:
    _ = scoring_weights
    if not profiles:
        return base_score
    avg_penalty = sum(quality_penalty_sec(p, quality_weights) for p in profiles) / len(profiles)
    return base_score + avg_penalty
