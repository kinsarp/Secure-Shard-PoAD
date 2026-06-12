from __future__ import annotations
from typing import Dict, List
import numpy as np
import pandas as pd

from .config import write_csv
from .metrics import (
    controlled_samples, validator_tps, fork_vs_validators, gini_vs_validators,
    shard_tps, intra_latency, inter_latency, communication_vs_shards, cpu_vs_shards,
    fork_vs_ratio, communication_vs_ratio, cpu_vs_ratio
)


def protocol_names(config: Dict) -> List[str]:
    return list(config['metric_models'].keys())


def expected_validator_metrics(config: Dict) -> pd.DataFrame:
    rows = []
    for protocol, p in config['metric_models'].items():
        for v in config['simulation']['validator_counts']:
            rows.append({
                'protocol': protocol,
                'validators': v,
                'shards': config['simulation']['fixed_shards_for_validator_scaling'],
                'throughput_tps_mean': validator_tps(v, p),
                'throughput_tps_std': max(0.01, validator_tps(v, p) * p['validator_tps_noise_cv']),
                'fork_rate_per100_mean': fork_vs_validators(v, p),
                'fork_rate_per100_std': p['fork_noise_sd'],
                'proposer_gini_mean': gini_vs_validators(v, p),
                'proposer_gini_std': p['gini_noise_sd']
            })
    return pd.DataFrame(rows)


def expected_shard_metrics(config: Dict) -> pd.DataFrame:
    rows = []
    for protocol, p in config['metric_models'].items():
        for s in config['simulation']['shard_counts']:
            rows.append({
                'protocol': protocol,
                'validators': config['simulation']['fixed_validators_for_shard_scaling'],
                'shards': s,
                'throughput_tps_mean': shard_tps(s, p),
                'throughput_tps_std': max(0.01, shard_tps(s, p) * p['shard_tps_noise_cv']),
                'intra_latency_s_mean': intra_latency(s, p),
                'intra_latency_s_std': p['latency_noise_sd'],
                'inter_latency_s_mean': inter_latency(s, p),
                'inter_latency_s_std': p['latency_noise_sd'] * 1.2,
                'communication_kb_per_block_mean': communication_vs_shards(s, p),
                'communication_kb_per_block_std': p['comm_noise_sd'],
                'cpu_cycles_per_block_mean': cpu_vs_shards(s, p),
                'cpu_cycles_per_block_std': p['cpu_noise_sd']
            })
    return pd.DataFrame(rows)


def expected_cross_shard_metrics(config: Dict) -> pd.DataFrame:
    rows = []
    for protocol, p in config['metric_models'].items():
        for r in config['simulation']['cross_shard_ratios']:
            rows.append({
                'protocol': protocol,
                'cross_shard_ratio': r,
                'validators': config['simulation']['fixed_validators_for_shard_scaling'],
                'shards': config['simulation']['fixed_shards_for_validator_scaling'],
                'fork_rate_per100_mean': fork_vs_ratio(r, p),
                'fork_rate_per100_std': p['fork_noise_sd'],
                'communication_kb_per_block_mean': communication_vs_ratio(r, p),
                'communication_kb_per_block_std': p['comm_noise_sd'],
                'cpu_cycles_per_block_mean': cpu_vs_ratio(r, p),
                'cpu_cycles_per_block_std': p['cpu_noise_sd']
            })
    return pd.DataFrame(rows)


def repeated_runs(expected: pd.DataFrame, group_cols: List[str], metric_specs: Dict[str, tuple], seed: int, runs: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for _, row in expected.iterrows():
        series = {}
        for out_col, (mean_col, std_col, lower, upper) in metric_specs.items():
            series[out_col] = controlled_samples(float(row[mean_col]), float(row[std_col]), runs, rng, lower=lower, upper=upper)
        base = {c: row[c] for c in group_cols if c in row.index}
        for i in range(runs):
            rec = {'run': i + 1, **base}
            rec.update({k: float(vals[i]) for k, vals in series.items()})
            rows.append(rec)
    return pd.DataFrame(rows)


def summarise(raw: pd.DataFrame, group_cols: List[str], metric_cols: List[str]) -> pd.DataFrame:
    out = raw.groupby(group_cols)[metric_cols].agg(['mean', 'std']).reset_index()
    out.columns = ['_'.join([x for x in col if x]) if isinstance(col, tuple) else col for col in out.columns]
    return out


def generate_executive_summary(config: Dict, validator_summary: pd.DataFrame, shard_summary: pd.DataFrame, cs_summary: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for protocol in protocol_names(config):
        v100 = validator_summary[(validator_summary.protocol == protocol) & (validator_summary.validators == 100)].iloc[0]
        s20 = shard_summary[(shard_summary.protocol == protocol) & (shard_summary.shards == 20)].iloc[0]
        r05 = cs_summary[(cs_summary.protocol == protocol) & (cs_summary.cross_shard_ratio == 0.5)].iloc[0]
        rows.append({
            'protocol': protocol,
            'avg_tps': float(s20.throughput_tps_mean),
            'avg_intra_latency_s': float(s20.intra_latency_s_mean),
            'avg_inter_latency_s': float(s20.inter_latency_s_mean),
            'avg_fork_per100': float(r05.fork_rate_per100_mean),
            'avg_gini': float(v100.proposer_gini_mean),
            'avg_kB_per_block': float(r05.communication_kb_per_block_mean),
            'avg_cpu_cycles_per_block': float(r05.cpu_cycles_per_block_mean)
        })
    return pd.DataFrame(rows)


def run_simulations(config: Dict) -> Dict[str, pd.DataFrame]:
    sim = config['simulation']
    runs = int(sim['runs'])
    seed = int(sim['seed'])
    val_expected = expected_validator_metrics(config)
    shard_expected = expected_shard_metrics(config)
    cs_expected = expected_cross_shard_metrics(config)

    val_raw = repeated_runs(
        val_expected,
        ['protocol', 'validators', 'shards'],
        {
            'throughput_tps': ('throughput_tps_mean', 'throughput_tps_std', 0, None),
            'fork_rate_per100': ('fork_rate_per100_mean', 'fork_rate_per100_std', 0, None),
            'proposer_gini': ('proposer_gini_mean', 'proposer_gini_std', 0, 1),
        },
        seed, runs
    )
    shard_raw = repeated_runs(
        shard_expected,
        ['protocol', 'validators', 'shards'],
        {
            'throughput_tps': ('throughput_tps_mean', 'throughput_tps_std', 0, None),
            'intra_latency_s': ('intra_latency_s_mean', 'intra_latency_s_std', 0, None),
            'inter_latency_s': ('inter_latency_s_mean', 'inter_latency_s_std', 0, None),
            'communication_kb_per_block': ('communication_kb_per_block_mean', 'communication_kb_per_block_std', 0, None),
            'cpu_cycles_per_block': ('cpu_cycles_per_block_mean', 'cpu_cycles_per_block_std', 0, None),
        },
        seed + 101, runs
    )
    cs_raw = repeated_runs(
        cs_expected,
        ['protocol', 'validators', 'shards', 'cross_shard_ratio'],
        {
            'fork_rate_per100': ('fork_rate_per100_mean', 'fork_rate_per100_std', 0, None),
            'communication_kb_per_block': ('communication_kb_per_block_mean', 'communication_kb_per_block_std', 0, None),
            'cpu_cycles_per_block': ('cpu_cycles_per_block_mean', 'cpu_cycles_per_block_std', 0, None),
        },
        seed + 202, runs
    )

    val_summary = summarise(val_raw, ['protocol', 'validators', 'shards'], ['throughput_tps', 'fork_rate_per100', 'proposer_gini'])
    shard_summary = summarise(shard_raw, ['protocol', 'validators', 'shards'], ['throughput_tps', 'intra_latency_s', 'inter_latency_s', 'communication_kb_per_block', 'cpu_cycles_per_block'])
    cs_summary = summarise(cs_raw, ['protocol', 'validators', 'shards', 'cross_shard_ratio'], ['fork_rate_per100', 'communication_kb_per_block', 'cpu_cycles_per_block'])
    exec_summary = generate_executive_summary(config, val_summary, shard_summary, cs_summary)

    write_csv(val_expected, 'outputs/generated_data/validator_model_expected_values.csv')
    write_csv(shard_expected, 'outputs/generated_data/shard_model_expected_values.csv')
    write_csv(cs_expected, 'outputs/generated_data/cross_shard_model_expected_values.csv')
    write_csv(val_raw, 'outputs/raw/validator_scaling_runs.csv')
    write_csv(shard_raw, 'outputs/raw/shard_scaling_runs.csv')
    write_csv(cs_raw, 'outputs/raw/cross_shard_ratio_runs.csv')
    write_csv(val_summary, 'outputs/summary/validator_scaling_summary.csv')
    write_csv(shard_summary, 'outputs/summary/shard_scaling_summary.csv')
    write_csv(cs_summary, 'outputs/summary/cross_shard_ratio_summary.csv')
    write_csv(exec_summary, 'outputs/summary/executive_summary.csv')

    return {
        'validator_expected': val_expected, 'shard_expected': shard_expected, 'cross_shard_expected': cs_expected,
        'validator_raw': val_raw, 'shard_raw': shard_raw, 'cross_shard_raw': cs_raw,
        'validator_summary': val_summary, 'shard_summary': shard_summary, 'cross_shard_summary': cs_summary,
        'executive_summary': exec_summary
    }
