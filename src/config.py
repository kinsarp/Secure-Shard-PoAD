from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parents[1]


def load_config(path: str | Path) -> Dict[str, Any]:
    p = Path(path)
    if not p.is_absolute():
        p = ROOT / p
    with p.open('r', encoding='utf-8') as f:
        return json.load(f)


def ensure_output_dirs() -> None:
    for rel in [
        'outputs/raw', 'outputs/summary', 'outputs/generated_data', 'outputs/figures',
        'outputs/protocol_traces', 'docs'
    ]:
        (ROOT / rel).mkdir(parents=True, exist_ok=True)


def write_text(rel: str, text: str) -> None:
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding='utf-8')


def write_csv(df, rel: str) -> None:
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(p, index=False)
