from __future__ import annotations
from typing import Dict
import numpy as np
import pandas as pd
from .config import write_csv


def simulate_attack_scenarios(config: Dict) -> pd.DataFrame:

    rng = np.random.default_rng(int(config['simulation']['seed']) + 707)
    runs = int(config['attack_scenarios']['runs_per_scenario'])
    rows = []
    for scenario in config['attack_scenarios']['scenarios']:
        b = float(scenario['byzantine_fraction'])
        delay = float(scenario['delay_factor'])
        replay = float(scenario['replay_rate'])
        leader_fail = float(scenario['leader_failure_rate'])
        conflict = float(scenario['conflict_rate'])
        threshold = 1/3
        for run in range(1, runs + 1):
            completion = 1.0 - 0.10 * delay - 0.25 * leader_fail - 0.20 * conflict - 0.10 * max(0, b - 0.25)
            completion = float(np.clip(rng.normal(completion, 0.03), 0, 1))
            rollback = 0.04 + 0.08 * delay + 0.20 * conflict + 0.12 * replay
            rollback = float(max(0, rng.normal(rollback, 0.02)))
            fork = 5.8 + 2.0 * b + 0.6 * conflict + 0.4 * leader_fail
            fork = float(max(0, rng.normal(fork, 0.25)))
            latency = 1.2 * delay + 0.6 * leader_fail + 0.4 * conflict
            latency = float(max(0, rng.normal(latency, 0.08)))
            failed_commits = int(max(0, round(rng.normal(10 * rollback + 6 * replay + 5 * conflict, 1.5))))
            double_spend_success = 0 if b < threshold else int(rng.random() < 0.15)
            rows.append({
                'run': run,
                'scenario': scenario['name'],
                'byzantine_fraction': b,
                'delay_factor': delay,
                'replay_rate': replay,
                'leader_failure_rate': leader_fail,
                'conflict_rate': conflict,
                'transaction_completion_ratio': completion,
                'rollback_frequency': rollback,
                'fork_rate_per100': fork,
                'finality_latency_s': latency,
                'failed_commit_attempts': failed_commits,
                'double_spend_success': double_spend_success,
                'within_fault_bound': b < threshold
            })
    raw = pd.DataFrame(rows)
    summary = raw.groupby('scenario').agg({
        'transaction_completion_ratio': ['mean', 'std'],
        'rollback_frequency': ['mean', 'std'],
        'fork_rate_per100': ['mean', 'std'],
        'finality_latency_s': ['mean', 'std'],
        'failed_commit_attempts': ['mean', 'std'],
        'double_spend_success': 'sum',
        'within_fault_bound': 'first'
    }).reset_index()
    summary.columns = ['_'.join([x for x in col if x]) if isinstance(col, tuple) else col for col in summary.columns]
    write_csv(raw, 'outputs/attack/attack_failure_mode_raw.csv')
    write_csv(summary, 'outputs/attack/attack_failure_mode_summary.csv')
    return summary
