# Secure Sharded PoAD 

This package regenerates the simulation artefacts for the manuscript **“Secure Sharding in PoAD: Enhancing Scalability Without Security Trade-offs.”** It is designed for independent reproduction of the models and SCAP protocol behaviour.

## How to reproduce the manuscript artefacts

```bash
pip install -r requirements.txt
python run_all.py --config configs/parameters.json
```

The command regenerates:

- Figures in `outputs/figures/`
- Figure data points in `outputs/generated_data/`
- Repeated-run logs in `outputs/raw/`
- Aggregated summaries in `outputs/summary/`
- SCAP protocol trace in `outputs/protocol_traces/`
- Appendix A consistency checks in `outputs/appendix/`
- Attack/failure-mode simulation results in `outputs/attack/`

## What users can tweak

All main parameters are in `configs/parameters.json`:

- validator counts and shard counts
- number of repeated simulation runs
- cross-shard transaction ratios
- IoT device and network assumptions
- PoAD activity/delegation/entropy weights
- SCAP timeout, quorum, retry, and message-size parameters
- protocol-level throughput, latency, fork-rate, fairness, communication, and CPU-cost parameters
- attack/failure-mode scenario parameters

Changing these parameters and rerunning `run_all.py` regenerates the data points and figures

## SCAP clarity

The cross-shard protocol is implemented in `src/scap.py`. The guide `docs/SCAP_PROTOCOL_GUIDE.md` explains how Algorithm 1 and Algorithm 2 map to the code.
