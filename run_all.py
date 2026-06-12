#!/usr/bin/env python3
from __future__ import annotations
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.config import load_config, ensure_output_dirs
from src.simulation import run_simulations
from src.formal_checks import run_formal_checks
from src.attacks import simulate_attack_scenarios
from src.stats import cpu_overhead_validation
from src.figures import generate_figures
from src.docs import write_docs


def main() -> None:
    parser = argparse.ArgumentParser(description='Regenerate Secure Sharded PoAD manuscript figures and simulation artefacts.')
    parser.add_argument('--config', default='configs/parameters.json', help='Editable parameter file')
    args = parser.parse_args()
    ensure_output_dirs()
    config = load_config(args.config)
    results = run_simulations(config)
    run_formal_checks(config)
    simulate_attack_scenarios(config)
    cpu_overhead_validation(results['cross_shard_raw'])
    generate_figures(results)
    write_docs(config)
    print('Secure Sharded PoAD reproducibility workflow completed.')
    print('Generated outputs are available under outputs/ and catalogues under docs/.')


if __name__ == '__main__':
    main()
