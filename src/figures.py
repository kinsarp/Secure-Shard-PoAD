from __future__ import annotations
from pathlib import Path
from typing import Dict, List
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from .config import ROOT, write_csv

FIGDIR = ROOT / 'outputs' / 'figures'
DATADIR = ROOT / 'outputs' / 'generated_data'


def _save(fig, number: int, title: str, catalog: List[Dict], data: pd.DataFrame | None = None) -> None:
    FIGDIR.mkdir(parents=True, exist_ok=True)
    fname = f'figure_{number:02d}.png'
    fig.tight_layout()
    fig.savefig(FIGDIR / fname, dpi=300, bbox_inches='tight')
    plt.close(fig)
    if data is not None:
        write_csv(data, f'outputs/generated_data/figure_{number:02d}_data.csv')
    catalog.append({'figure': number, 'title': title, 'generated_file': f'outputs/figures/{fname}', 'data_file': f'outputs/generated_data/figure_{number:02d}_data.csv' if data is not None else ''})


def _line_with_error(
        df: pd.DataFrame, x: str, y: str, yerr: str, 
        title: str, xlabel: str, ylabel: str, number: int, 
        catalog: List[Dict], protocol: str | None = None) -> None:
    fig, ax = plt.subplots(figsize=(8, 5))
    plot_df = df.copy()
    if protocol:
        plot_df = plot_df[plot_df.protocol == protocol]
        ax.errorbar(plot_df[x], plot_df[y], yerr=plot_df[yerr], marker='o', capsize=3)
    else:
        for prot, g in plot_df.groupby('protocol'):
            ax.errorbar(g[x], g[y], yerr=g[yerr], marker='o', capsize=3, label=prot)
        ax.legend()
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(True, alpha=0.25)
    _save(fig, number, title, catalog, plot_df)


def _normalise(s: pd.Series, invert: bool = False) -> pd.Series:
    mn, mx = float(s.min()), float(s.max())
    out = (s - mn) / (mx - mn) if mx > mn else s * 0
    return 1 - out if invert else out


def generate_result_figures(results: Dict[str, pd.DataFrame], catalog: List[Dict]) -> None:
    val = results['validator_summary']
    shard = results['shard_summary']
    cs = results['cross_shard_summary']
    exec_df = results['executive_summary']
    poad_val = val[val.protocol == 'PoAD']
    poad_shard = shard[shard.protocol == 'PoAD']
    poad_cs = cs[cs.protocol == 'PoAD']

    n = 1

    fig, ax = plt.subplots(figsize=(8,5))
    ax.scatter(poad_val['throughput_tps_mean'], poad_val['fork_rate_per100_mean'], s=60)
    for _, r in poad_val.iterrows():
        ax.annotate(str(int(r.validators)), (r.throughput_tps_mean, r.fork_rate_per100_mean), fontsize=8)
    ax.set_xlabel('Throughput (TPS)')
    ax.set_ylabel('Fork rate per 100 blocks')
    ax.set_title(f'Figure {n}. TPS vs. fork rate for Secure Sharded PoAD')
    ax.grid(True, alpha=.25)
    _save(fig, n, f'Figure {n}. TPS vs. Fork Rate for Secure Sharded PoAD with varying validator counts', catalog, poad_val)
    n += 1

    f8 = poad_val[['validators','throughput_tps_mean','fork_rate_per100_mean','proposer_gini_mean']].copy()
    f8['inverted_tps'] = _normalise(f8['throughput_tps_mean'], invert=True)
    f8['fork_rate_norm'] = _normalise(f8['fork_rate_per100_mean'])
    f8['gini_norm'] = _normalise(f8['proposer_gini_mean'])
    fig, ax = plt.subplots(figsize=(8,5))
    ax.plot(f8.validators, f8.inverted_tps, marker='o', label='Inverted TPS')
    ax.plot(f8.validators, f8.fork_rate_norm, marker='o', label='Fork rate')
    ax.plot(f8.validators, f8.gini_norm, marker='o', label='Gini fairness')
    ax.set_xlabel('Validators'); ax.set_ylabel('Normalised degradation'); ax.legend(); ax.grid(True, alpha=.25)
    ax.set_title(f'Figure {n}. Normalised degradation vs. validator count')
    _save(fig, n, f'Figure {n}. Normalised inverted TPS, fork rate, and Gini fairness vs. validator count', catalog, f8)
    n += 1

    _line_with_error(val, 'validators','proposer_gini_mean','proposer_gini_std',f'Figure {n}. Gini coefficient vs. validator count for Secure Sharded PoAD','Validators','Gini coefficient',n,catalog,protocol='PoAD')
    n += 1
    _line_with_error(val, 'validators','fork_rate_per100_mean','fork_rate_per100_std',f'Figure {n}. Fork rate vs. validator count for Secure Sharded PoAD','Validators','Fork rate per 100 blocks',n,catalog,protocol='PoAD')
    n += 1
    _line_with_error(val, 'validators','throughput_tps_mean','throughput_tps_std',f'Figure {n}. Throughput vs. validator count for Secure Sharded PoAD','Validators','Throughput (TPS)',n,catalog,protocol='PoAD')
    n += 1

    fig, ax1 = plt.subplots(figsize=(8,5))
    ax1.errorbar(poad_val.validators, poad_val.throughput_tps_mean, yerr=poad_val.throughput_tps_std, marker='o', label='TPS')
    ax1.set_xlabel('Validators'); ax1.set_ylabel('Throughput (TPS)')
    ax2 = ax1.twinx()
    ax2.plot(poad_val.validators, poad_val.fork_rate_per100_mean, marker='s', label='Fork rate')
    ax2.plot(poad_val.validators, poad_val.proposer_gini_mean * 20, marker='^', label='Gini x20')
    ax2.set_ylabel('Fork rate / scaled Gini')
    lines1, labels1 = ax1.get_legend_handles_labels(); lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2)
    ax1.set_title(f'Figure {n}. TPS, fork rate, and proposer fairness summary')
    ax1.grid(True, alpha=.25)
    _save(fig, n, f'Figure {n}. Summary of TPS, fork rate, and Gini fairness vs. validator count for Secure Sharded PoAD', catalog, poad_val)
    n += 1

    _line_with_error(shard, 'shards','communication_kb_per_block_mean','communication_kb_per_block_std',f'Figure {n}. Cross-shard communication overhead vs. shard count','Shards','KB per block',n,catalog,protocol='PoAD')
    n += 1
    _line_with_error(shard, 'shards','cpu_cycles_per_block_mean','cpu_cycles_per_block_std',f'Figure {n}. CPU usage per block vs. shard count','Shards','CPU cycles per block',n,catalog,protocol='PoAD')
    n += 1

    fig, ax = plt.subplots(figsize=(7,5))
    vals = [poad_shard['inter_latency_s_mean'].mean(), poad_shard['intra_latency_s_mean'].mean()]
    errs = [poad_shard['inter_latency_s_std'].mean(), poad_shard['intra_latency_s_std'].mean()]
    ax.bar(['Inter-shard','Intra-shard'], vals, yerr=errs, capsize=4)
    ax.set_ylabel('Latency (s)'); ax.set_title(f'Figure {n}. Mean inter-shard vs. intra-shard latency')
    ax.grid(True, axis='y', alpha=.25)
    _save(fig, n, f'Figure {n}. Mean inter-shard vs. intra-shard latency for Secure Sharded PoAD', catalog, pd.DataFrame({'latency_type':['Inter-shard','Intra-shard'],'mean':vals,'std':errs}))
    n += 1

    _line_with_error(shard, 'shards','throughput_tps_mean','throughput_tps_std',f'Figure {n}. Throughput vs. shard count for Secure Sharded PoAD','Shards','Throughput (TPS)',n,catalog,protocol='PoAD'); n += 1

    fig, ax = plt.subplots(figsize=(8,5))
    ax.errorbar(poad_shard.shards, poad_shard.intra_latency_s_mean, yerr=poad_shard.intra_latency_s_std, marker='o', capsize=3, label='Intra-shard')
    ax.errorbar(poad_shard.shards, poad_shard.inter_latency_s_mean, yerr=poad_shard.inter_latency_s_std, marker='s', capsize=3, label='Inter-shard')
    ax.set_xlabel('Shards'); ax.set_ylabel('Latency (s)'); ax.set_title(f'Figure {n}. Intra- and inter-shard latency vs. shard count'); ax.legend(); ax.grid(True, alpha=.25)
    _save(fig, n, f'Figure {n}. Intra-shard and inter-shard latency vs. shard count for Secure Sharded PoAD', catalog, poad_shard)
    n += 1

    _line_with_error(cs, 'cross_shard_ratio','fork_rate_per100_mean','fork_rate_per100_std',f'Figure {n}. Fork rate vs. cross-shard transaction ratio','Cross-shard ratio','Fork rate per 100 blocks',n,catalog,protocol='PoAD')
    n += 1

    fig, ax1 = plt.subplots(figsize=(8,5))
    ax1.errorbar(poad_cs.cross_shard_ratio, poad_cs.communication_kb_per_block_mean, yerr=poad_cs.communication_kb_per_block_std, marker='o', capsize=3, label='Communication')
    ax1.set_xlabel('Cross-shard transaction ratio'); ax1.set_ylabel('KB per block')
    ax2 = ax1.twinx()
    ax2.errorbar(poad_cs.cross_shard_ratio, poad_cs.cpu_cycles_per_block_mean, yerr=poad_cs.cpu_cycles_per_block_std, marker='s', capsize=3, label='CPU cycles')
    ax2.set_ylabel('CPU cycles per block')
    lines1, labels1 = ax1.get_legend_handles_labels(); lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1+lines2, labels1+labels2)
    ax1.set_title(f'Figure {n}. Communication and CPU overhead vs. cross-shard ratio'); ax1.grid(True, alpha=.25)
    _save(fig, n, f'Figure {n}. Communication and CPU overhead vs. cross-shard transaction ratio', catalog, poad_cs)
    n += 1

    metrics = ['avg_tps','avg_intra_latency_s','avg_inter_latency_s','avg_fork_per100','avg_gini','avg_kB_per_block','avg_cpu_cycles_per_block']
    norm = exec_df[['protocol']].copy()
    for m in metrics:
        norm[m] = _normalise(exec_df[m], invert=(m == 'avg_tps'))
    fig, ax = plt.subplots(figsize=(10,5))
    x = np.arange(len(metrics)); width = 0.18
    for i, (_, r) in enumerate(norm.iterrows()):
        ax.bar(x + (i - 1.5) * width, r[metrics], width, label=r.protocol)
    ax.set_xticks(x); ax.set_xticklabels(['TPS\n(inv)','Intra\nlat.','Inter\nlat.','Fork','Gini','KB','CPU'], fontsize=8)
    ax.set_ylabel('Normalised cost (lower is better)'); ax.legend(); ax.grid(True, axis='y', alpha=.25)
    ax.set_title(f'Figure {n}. Multi-metric performance comparison')
    _save(fig, n, f'Figure {n}. Performance comparison of Secure Sharded PoAD vs. PoBT, DPoS, and PoEWAL across key blockchain metrics', catalog, norm)
    n += 1

    fig, ax = plt.subplots(figsize=(7,5))
    ax.bar(exec_df.protocol, exec_df.avg_tps)
    ax.set_ylabel('Throughput (TPS)')
    ax.set_title(f'Figure {n}. Mean throughput comparison')
    ax.grid(True, axis='y', alpha=.25)
    _save(fig,n,f'Figure {n}. Mean throughput comparison of Secure Sharded PoAD vs. baseline protocols',catalog,exec_df[['protocol','avg_tps']])
    n += 1

    fig, ax = plt.subplots(figsize=(8,5))
    xx = np.arange(len(exec_df))
    ax.bar(xx-.18, exec_df.avg_intra_latency_s, .36, label='Intra-shard')
    ax.bar(xx+.18, exec_df.avg_inter_latency_s, .36, label='Inter-shard')
    ax.set_xticks(xx)
    ax.set_xticklabels(exec_df.protocol)
    ax.set_ylabel('Latency (s)')
    ax.legend()
    ax.grid(True, axis='y', alpha=.25)
    ax.set_title(f'Figure {n}. Intra- and inter-shard latency comparison')
    _save(fig,n,f'Figure {n}. Intra-shard and inter-shard latency comparison for PoAD and baseline protocols',catalog,exec_df[['protocol','avg_intra_latency_s','avg_inter_latency_s']])
    n += 1

    fig, ax = plt.subplots(figsize=(7,5))
    ax.scatter(exec_df.avg_cpu_cycles_per_block, exec_df.avg_tps, s=70)
    [ax.annotate(r.protocol, (r.avg_cpu_cycles_per_block, r.avg_tps), fontsize=8) for _,r in exec_df.iterrows()] 
    ax.set_xlabel('CPU cycles per block'); ax.set_ylabel('Throughput (TPS)')
    ax.set_title(f'Figure {n}. Throughput vs. CPU cycles per block')
    ax.grid(True, alpha=.25); _save(fig,n,f'Figure {n}. Throughput vs. CPU cycles per block for PoAD and baseline protocols',catalog,exec_df[['protocol','avg_cpu_cycles_per_block','avg_tps']])
    n += 1
    sorted_df = exec_df.sort_values('avg_tps', ascending=False)

    fig, ax1 = plt.subplots(figsize=(8,5))
    xx=np.arange(len(sorted_df))
    ax1.bar(xx-.18, sorted_df.avg_kB_per_block, .36, label='KB/block')
    ax2=ax1.twinx()
    ax2.bar(xx+.18, sorted_df.avg_fork_per100, .36, label='Fork rate')
    ax1.set_xticks(xx)
    ax1.set_xticklabels(sorted_df.protocol)
    ax1.set_ylabel('KB/block')
    ax2.set_ylabel('Fork rate per 100 blocks')
    lines1,labels1=ax1.get_legend_handles_labels()
    lines2,labels2=ax2.get_legend_handles_labels()
    ax1.legend(lines1+lines2, labels1+labels2)
    ax1.set_title(f'Figure {n}. Communication overhead and fork rate by protocol')
    ax1.grid(True, axis='y', alpha=.25)
    _save(fig,n,f'Figure {n}. Cross-shard communication overhead and fork rate by protocol, sorted by throughput',catalog,sorted_df); n += 1

    _line_with_error(val,'validators','throughput_tps_mean','throughput_tps_std',f'Figure {n}. Throughput vs. number of validators','Validators','Throughput (TPS)',n,catalog)
    n += 1
    _line_with_error(val,'validators','fork_rate_per100_mean','fork_rate_per100_std',f'Figure {n}. Fork rate vs. number of validators','Validators','Fork rate per 100 blocks',n,catalog)
    n += 1
    _line_with_error(val,'validators','proposer_gini_mean','proposer_gini_std',f'Figure {n}. Gini coefficient vs. number of validators','Validators','Gini coefficient',n,catalog)
    n += 1
    _line_with_error(shard,'shards','throughput_tps_mean','throughput_tps_std',f'Figure {n}. Throughput vs. number of shards','Shards','Throughput (TPS)',n,catalog)
    n += 1
    _line_with_error(shard,'shards','intra_latency_s_mean','intra_latency_s_std',f'Figure {n}. Intra-shard latency vs. number of shards','Shards','Latency (s)',n,catalog)
    n += 1
    _line_with_error(shard,'shards','inter_latency_s_mean','inter_latency_s_std',f'Figure {n}. Inter-shard latency vs. number of shards','Shards','Latency (s)',n,catalog)
    n += 1
    _line_with_error(shard,'shards','communication_kb_per_block_mean','communication_kb_per_block_std',f'Figure {n}. Cross-shard communication overhead vs. number of shards','Shards','KB/block',n,catalog)
    n += 1
    _line_with_error(shard,'shards','cpu_cycles_per_block_mean','cpu_cycles_per_block_std',f'Figure {n}. CPU overhead vs. number of shards','Shards','CPU cycles per block',n,catalog)
    n += 1
    _line_with_error(cs,'cross_shard_ratio','fork_rate_per100_mean','fork_rate_per100_std',f'Figure {n}. Fork rate vs. cross-shard transaction ratio','Cross-shard ratio','Fork rate per 100 blocks',n,catalog)
    n += 1
    _line_with_error(cs,'cross_shard_ratio','communication_kb_per_block_mean','communication_kb_per_block_std',f'Figure {n}. Communication overhead vs. cross-shard ratio','Cross-shard ratio','KB/block',n,catalog)
    n += 1
    _line_with_error(cs,'cross_shard_ratio','cpu_cycles_per_block_mean','cpu_cycles_per_block_std',f'Figure {n}. CPU cycles per block vs. cross-shard ratio','Cross-shard ratio','CPU cycles per block',n,catalog)
    n += 1

    fig, ax = plt.subplots(figsize=(7,5)); ax.bar(exec_df.protocol, exec_df.avg_cpu_cycles_per_block)
    ax.set_ylabel('CPU cycles per block')
    ax.set_title(f'Figure {n}. CPU Usage Comparison Across Protocols')
    ax.grid(True, axis='y', alpha=.25)
    _save(fig,n,f'Figure {n}. CPU Usage Comparison Across Protocols',catalog,exec_df[['protocol','avg_cpu_cycles_per_block']])


def generate_figures(results: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    catalog: List[Dict] = []
    generate_result_figures(results, catalog)
    cat = pd.DataFrame(catalog).sort_values('figure')
    write_csv(cat, 'docs/figure_catalog.csv')
    return cat