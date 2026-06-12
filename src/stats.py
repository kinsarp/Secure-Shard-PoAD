from __future__ import annotations
from typing import Dict
import itertools
import numpy as np
import pandas as pd
from .config import write_csv


def anova_oneway(groups: Dict[str, np.ndarray]) -> Dict[str, float]:
    all_values = np.concatenate(list(groups.values()))
    grand = all_values.mean()
    k = len(groups)
    n = len(all_values)
    ss_between = sum(len(v) * (v.mean() - grand) ** 2 for v in groups.values())
    ss_within = sum(((v - v.mean()) ** 2).sum() for v in groups.values())
    df_between = k - 1
    df_within = n - k
    ms_between = ss_between / df_between if df_between else 0
    ms_within = ss_within / df_within if df_within else 0
    f_value = ms_between / ms_within if ms_within else float('inf')
    eta_sq = ss_between / (ss_between + ss_within) if (ss_between + ss_within) else 0
    return {'F_value': f_value, 'df_between': df_between, 'df_within': df_within, 'eta_squared': eta_sq}


def cliffs_delta(a: np.ndarray, b: np.ndarray) -> float:
    gt = sum(x > y for x in a for y in b)
    lt = sum(x < y for x in a for y in b)
    return (gt - lt) / (len(a) * len(b))


def cpu_overhead_validation(cs_raw: pd.DataFrame) -> pd.DataFrame:
    df = cs_raw[cs_raw['cross_shard_ratio'].isin([0.1, 0.3, 0.5])]
    groups = {p: g['cpu_cycles_per_block'].to_numpy() for p, g in df.groupby('protocol')}
    base = anova_oneway(groups)
    rows = [{'test': 'one_way_anova_cpu_cycles', **base}]
    for a, b in itertools.combinations(groups.keys(), 2):
        rows.append({
            'test': f'cliffs_delta_{a}_vs_{b}',
            'F_value': np.nan,
            'df_between': np.nan,
            'df_within': np.nan,
            'eta_squared': np.nan,
            'cliffs_delta': cliffs_delta(groups[a], groups[b])
        })
    out = pd.DataFrame(rows)
    write_csv(out, 'outputs/stats/cpu_overhead_statistical_validation.csv')
    return out
