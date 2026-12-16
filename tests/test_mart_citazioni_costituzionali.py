"""Contratto del mart citazioni costituzionali (consumer costituzione-italiana)."""

from __future__ import annotations

from pathlib import Path

import duckdb
from lab_tools.asserts import _carica_macro_toolkit

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_mart_citazioni_costituzionali_espone_contesto_e_collezione():
    con = duckdb.connect()
    assert _carica_macro_toolkit(con)
    con.execute(
        """CREATE VIEW clean_input AS SELECT * FROM (VALUES
            ('Leggi/2020-01-02_20G00001_V0.md', 2020, 'LEGGE', 'costituzione:art:117',
             'Visto l''articolo 117 della Costituzione', 2, 'costituzione', 'Costituzione'),
            ('Leggi/2020-01-02_20G00001_V0.md', 2020, 'LEGGE', 'costituzione:art:3',
             'Visto l''articolo 3 della Costituzione', 1, 'costituzione', 'Costituzione'),
            ('Leggi/2020-01-02_20G00001_V0.md', 2020, 'LEGGE', 'urn:nir:stato:legge:2000;1',
             'altra citazione', 1, 'regex', 'Regione')
        ) t(fonte_source_path, fonte_anno, fonte_tipo, bersaglio_id,
            contesto, peso, origine, fonte_collezione)"""
    )
    sql = (
        REPO_ROOT / "datasets/riferimenti/sql/mart_citazioni_costituzionali.sql"
    ).read_text(encoding="utf-8")
    out = con.execute(sql).fetchdf()

    assert list(out.columns) == [
        "fonte_filename", "fonte_collezione", "fonte_anno", "fonte_tipo",
        "articolo", "contesto", "peso",
    ]
    assert len(out) == 2
    assert set(out["fonte_collezione"]) == {"Leggi"}
    assert set(out["articolo"]) == {3, 117}
    assert out.set_index("articolo").loc[117, "contesto"].startswith("Visto l'articolo 117")
    assert int(out.set_index("articolo").loc[117, "peso"]) == 2
