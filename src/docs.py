from __future__ import annotations
from typing import Dict
from .config import write_text


def write_docs(config: Dict) -> None:
    write_text('docs/PARAMETER_GUIDE.md', f"""# Parameter Guide

The code base is controlled by `configs/parameters.json`. The `parameters.json` file is the main place where another researcher can change assumptions.

## Main editable groups

- `simulation`: run count, seed, validator counts, shard counts and cross-shard ratios.
- `poad_consensus`: activity, delegation, uptime, and entropy weights, quorum fraction, activity-window length, epoch length.
- `metric_models`: protocol-level parameters that determine throughput, latency, fork rate, proposer fairness, communication overhead, and CPU cost curves.

## Recommended workflow if researcher wants to make changes.

1. Edit `configs/parameters.json`.
2. Run `python run_all.py --config configs/parameters.json`.
3. Check `docs/` and `outputs/`
               
""")

    write_text('docs/SCAP_PROTOCOL_GUIDE.md', f"""# SCAP Protocol Guide

This guide maps the SCAP Protocol, Algorithms 1 and 2 to executable code.

## Protocol interpretation

SCAP is implemented as a PoAD-compatible adaptation of two-phase cross-shard coordination. The implementation preserve; prepare/lock, quorum-certified commit, rollback on timeout or abort, nonce-based replay prevention, and finality acknowledgement.

## Code mapping

- `CrossShardTransaction` in implements the transaction tuple.
- `ShardState` stores `locked`, `committed`, `aborted`, and `nonces` sets from Appendix A.
- `SCAPProtocol.run()` implements Algorithm 1 and Algorithm 2.
- `outputs/protocol_traces/example_scap_trace.csv` records an executable trace of PREPARE, CERTIFY, and FINALIZE phases.
""")

    write_text('docs/SOURCE_FILES.md', """# Protocol Source files

- Transaction Model: `CrossShardTransaction` in `src/scap.py`.
- Intra-Shard Consensus: `src/poad.py` implements activity scoring, eligibility, proposer selection, and quorum finality.
- SCAP: `src/scap.py` implements prepare, lock, commit, rollback, and finality acknowledgement.
- Formal Security Reasoning: `src/formal_checks.py` generates quorum-intersection, atomicity, and timeout-rollback checks.
- Simulation Environment: `configs/parameters.json` stores workload, network, validator, shard, and IoT constraints.
- Results: `src/simulation.py` and `src/figures.py` regenerate scalability and baseline-comparison results.
- Statistical Validation: `src/stats.py` computes CPU-overhead statistical summaries.
- Reproducibility Package: this package provides scripts, parameters, generated data points, figures and validation reports.
- Attack and Failure-Mode Simulation Analysis: `src/attacks.py` generates the adversarial-condition summary.

""")

    write_text('docs/WORKFLOW.md', """# Workflow

Run the complete package from the root directory:

```bash
python run_all.py --config configs/parameters.json
```

The workflow performs the following steps:

1. Loads editable parameters.
2. Generates repeated-run simulation outputs.
3. Computes model-expected values and summaries.
4. Runs SCAP traces and Appendix A consistency checks.
5. Runs attack/failure-mode simulations.
6. Computes CPU-overhead statistical validation.
7. Generates relevant outputs.

Primary outputs:

- `outputs/generated_data/`: model-generated data points.
- `outputs/raw/`: repeated-run simulation logs.
- `outputs/summary/`: grouped mean and standard deviation values.
- `outputs/figures/`: Figures.
- `outputs/appendix/`: formal-model consistency checks.
- `outputs/attack/`: attack and failure-mode simulation results.
""")
