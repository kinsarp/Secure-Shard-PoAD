from __future__ import annotations
import math
from typing import Dict
import numpy as np


def log_interp(x: float, x0: float, x1: float, y0: float, y1: float) -> float:
    """Log-space interpolation for scalability curves."""
    if x <= x0:
        return y0
    if x >= x1:
        return y1
    t = math.log(x / x0) / math.log(x1 / x0)
    return y0 + t * (y1 - y0)


def linear_interp(x: float, x0: float, x1: float, y0: float, y1: float) -> float:
    if x <= x0:
        return y0
    if x >= x1:
        return y1
    return y0 + (x - x0) * (y1 - y0) / (x1 - x0)


def validator_tps(v: int, p: Dict) -> float:
    """Throughput retention as validator coordination overhead increases.

    start is the throughput at 10 validators; floor is the asymptotic lower bound;
    decay controls sensitivity to validator growth.
    """
    return p['validator_tps_floor'] + (p['validator_tps_start'] - p['validator_tps_floor']) / (1.0 + p['validator_tps_decay'] * math.log(max(v, 10) / 10.0 + 1e-12))


def fork_vs_validators(v: int, p: Dict) -> float:
    return log_interp(v, 10, 1000, p['fork_validator_start'], p['fork_validator_end'])


def gini_vs_validators(v: int, p: Dict) -> float:
    return min(0.99, max(0.0, log_interp(v, 10, 1000, p['gini_validator_start'], p['gini_validator_end'])))


def shard_tps(s: int, p: Dict) -> float:
    loss = max(0.0, 1.0 - p.get('shard_tps_efficiency_loss', 0.0) * math.log2(max(s, 2) / 2.0))
    return p['shard_tps_per_shard'] * s * loss


def intra_latency(s: int, p: Dict) -> float:
    return log_interp(s, 2, 20, p['intra_latency_start_s'], p['intra_latency_end_s'])


def inter_latency(s: int, p: Dict) -> float:
    return log_interp(s, 2, 20, p['inter_latency_start_s'], p['inter_latency_end_s'])


def communication_vs_shards(s: int, p: Dict) -> float:
    return linear_interp(s, 2, 20, p['comm_shard_start_kb'], p['comm_shard_end_kb'])


def cpu_vs_shards(s: int, p: Dict) -> float:
    return linear_interp(s, 2, 20, p['cpu_shard_start_cycles'], p['cpu_shard_end_cycles'])


def fork_vs_ratio(r: float, p: Dict) -> float:
    return linear_interp(r, 0.1, 0.5, p['fork_ratio_start'], p['fork_ratio_end'])


def communication_vs_ratio(r: float, p: Dict) -> float:
    return linear_interp(r, 0.1, 0.5, p['comm_ratio_start_kb'], p['comm_ratio_end_kb'])


def cpu_vs_ratio(r: float, p: Dict) -> float:
    if r <= 0.3:
        return linear_interp(r, 0.1, 0.3, p['cpu_ratio_start_cycles'], p['cpu_ratio_mid_cycles'])
    return linear_interp(r, 0.3, 0.5, p['cpu_ratio_mid_cycles'], p['cpu_ratio_end_cycles'])


def controlled_samples(mean: float, sd: float, n: int, rng: np.random.Generator, lower: float = 0.0, upper: float | None = None) -> np.ndarray:
    """Generate reproducible samples and recenter them around the requested mean."""
    if n <= 1 or sd == 0:
        vals = np.repeat(mean, n)
    else:
        vals = rng.normal(mean, sd, n)
        vals = vals - vals.mean() + mean
    vals = np.maximum(vals, lower)
    if upper is not None:
        vals = np.minimum(vals, upper)
    return vals
