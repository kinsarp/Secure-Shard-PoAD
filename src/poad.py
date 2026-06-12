from __future__ import annotations
from dataclasses import dataclass
import hashlib
import math
from typing import Dict, Iterable, List


def quorum_size(n_validators: int, fraction: float = 2/3) -> int:
    return math.floor(n_validators * fraction) + 1


def finality_reached(votes: int, n_validators: int, fraction: float = 2/3) -> bool:
    return votes >= quorum_size(n_validators, fraction)


@dataclass
class Validator:
    validator_id: str
    proposer_frequency: float
    validation_votes: float
    uptime: float
    delegated_stake: float


def activity_score(v: Validator, weights: Dict[str, float]) -> float:
    """Section 4.2 intra-shard activity score."""
    score = (
        weights['activity_weight'] * v.proposer_frequency +
        weights['delegation_weight'] * v.validation_votes +
        weights['uptime_weight'] * v.uptime
    )
    return max(0.0, min(1.0, score))


def deterministic_entropy(seed: int, round_id: int, validator_id: str) -> float:
    """VRF-like deterministic entropy used for reproducible proposer selection."""
    digest = hashlib.sha256(f'{seed}|{round_id}|{validator_id}'.encode()).hexdigest()
    return int(digest[:12], 16) / float(16**12 - 1)


def eligibility_score(v: Validator, config: Dict, seed: int, round_id: int, total_delegated: float) -> float:
    """PoAD eligibility: activity + delegated stake + entropy."""
    weights = config['poad_consensus']
    a = activity_score(v, weights)
    ds = 0.0 if total_delegated <= 0 else v.delegated_stake / total_delegated
    ei = deterministic_entropy(seed, round_id, v.validator_id)
    return (weights['eligibility_activity_weight'] * a +
            weights['eligibility_delegation_weight'] * ds +
            weights['eligibility_entropy_weight'] * ei)


def select_proposer(validators: Iterable[Validator], config: Dict, seed: int, round_id: int) -> Validator:
    vals = list(validators)
    total = sum(v.delegated_stake for v in vals)
    return max(vals, key=lambda v: eligibility_score(v, config, seed, round_id, total))
