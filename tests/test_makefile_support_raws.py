"""Guardia: `make run-batch` deve scaricare anche i raw delle support.

Un dataset con `support` (es. riferimenti → akn_relations, normativa →
atti_api) sul runner fresco fallisce con «Local file not found» se il batch
scarica solo il raw del dataset principale. Il batch selettivo del post-merge
legge `batch.txt` e mappa dataset → raw nel blocco `run-batch` del Makefile.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent


def _raw_da_support(dataset_yml: Path) -> set[str]:
    """Nomi dei raw `data/derived/<nome>.parquet` richiesti dalle support."""
    cfg = yaml.safe_load(dataset_yml.read_text("utf-8"))
    raws: set[str] = set()
    for support in cfg.get("support") or []:
        config = support.get("config")
        if not config:
            continue
        sup_path = (dataset_yml.parent / config).resolve()
        sup = yaml.safe_load(sup_path.read_text("utf-8"))
        for source in (sup.get("raw") or {}).get("sources") or []:
            path = (source.get("args") or {}).get("path", "")
            if "/data/derived/" in path:
                raws.add(Path(path).stem)
    return raws


def test_run_batch_scarica_i_raw_delle_support():
    makefile = (REPO_ROOT / "Makefile").read_text("utf-8")
    blocco = makefile.split("run-batch:", 1)[1].split("\n\n", 1)[0]
    verificati = 0
    for dataset_yml in sorted((REPO_ROOT / "datasets").glob("*/dataset.yml")):
        support_raws = _raw_da_support(dataset_yml)
        if not support_raws:
            continue
        nome = dataset_yml.parent.name
        match = re.search(
            rf"^\s*\*{re.escape(nome)}\*\)\s*raws=\"\$\$raws ([^\"]+)\"",
            blocco,
            re.MULTILINE,
        )
        assert match, f"run-batch non mappa {nome} ({dataset_yml})"
        mappati = set(match.group(1).split())
        mancanti = support_raws - mappati
        assert not mancanti, (
            f"run-batch per {nome} non scarica le support raw: {sorted(mancanti)}"
        )
        verificati += 1
    assert verificati >= 2, "attesi almeno i dataset con support raw (normativa, riferimenti)"
