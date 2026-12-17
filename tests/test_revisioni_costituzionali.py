"""Test per lab_tools.revisioni_costituzionali e i contratti mart IC."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pyarrow.parquet as pq
import pytest
from lab_tools.revisioni_costituzionali import (
    _classifica,
    _estrai_dal_testo,
    _estrai_dal_titolo,
    estrai_revisioni,
    scrivi_parquet,
    scrivi_revisioni,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
CORPUS_DIR = REPO_ROOT / "collezioni" / "Leggi costituzionali"


def _fixture_md(tmp_path: Path, name: str, body: str, titolo: str, code: str) -> Path:
    p = tmp_path / name
    p.write_text(
        "---\n"
        "tipo: LEGGE COSTITUZIONALE\n"
        f'titolo: "{titolo}"\n'
        f"urn: urn:nir:stato:legge.costituzionale:{code};1\n"
        f"codice_redazionale: {code}\n"
        "data: 1963-02-09\n"
        "---\n\n"
        + body,
        encoding="utf-8",
    )
    return p


def test_estrai_dal_titolo():
    assert _estrai_dal_titolo(
        "Modificazioni agli articoli 56, 57 e 60 della Costituzione."
    ) == [56, 57, 60]
    assert _estrai_dal_titolo(
        "Modifica all'articolo 48 della Costituzione concernente il voto."
    ) == [48]
    assert _estrai_dal_titolo(
        "Revisione dell'articolo 79 della Costituzione in materia di amnistia."
    ) == [79]
    assert _estrai_dal_titolo(
        "Modifiche al titolo V della parte seconda della Costituzione."
    ) == list(range(114, 134))


def test_estrai_dal_titolo_senza_esplicito():
    """Titoli generici non espongono articoli: serve il fallback sul corpo."""
    assert _estrai_dal_titolo(
        "Modifica dell'articolo 88, secondo comma, della Costituzione."
    ) == []
    assert _estrai_dal_titolo(
        "Introduzione del principio del pareggio di bilancio nella Carta costituzionale."
    ) == []


def test_estrai_dal_testo_link_costituzione():
    body = (
        "---\ntipo: LEGGE COSTITUZIONALE\n---\n\n"
        "## Art. 1.\n"
        "L'articolo 88 della Costituzione è modificato: "
        "[articolo 88 della Costituzione](https://www.normattiva.it/x#art_88).\n"
    )
    assert _estrai_dal_testo(body) == [88]


def test_estrai_dal_testo_esclude_note_e_senza_keyword():
    body = (
        "## Art. 1.\n"
        "Il testo dell'[articolo 26 della Costituzione](x#art_26) resta invariato.\n\n"
        "## Art. 2.\n"
        "Modificato l'[articolo 51 della Costituzione](x#art_51).\n\n"
        "Note all'art. 2: si cita l'[articolo 100 della Costituzione](x#art_100).\n"
    )
    assert _estrai_dal_testo(body) == [51]


def test_estrazione_intestazione_articolo_unico_non_matcha():
    """Limite storico dichiarato: `## Articolo unico` non è un header Art. N."""
    body = (
        "## Articolo unico\n"
        "L'ultimo comma dell'[articolo 26 della Costituzione](x#art_26) "
        "non si applica ai delitti di genocidio.\n"
    )
    assert _estrai_dal_testo(body) == []


def test_classifica_tipi():
    assert _classifica("Statuto speciale per la Sardegna.", []) == "statuto_speciale"
    assert _classifica("Proroga del termine di otto mesi.", []) == "altra_legge_costituzionale"
    assert _classifica("Modifica dell'articolo 51 della Costituzione.", [51]) == (
        "modifica_costituzione"
    )


def test_scrivi_revisioni_su_fixture(tmp_path):
    corpus = tmp_path / "Leggi costituzionali"
    corpus.mkdir()
    _fixture_md(
        corpus,
        "1963-02-09_063C0002_ORIGINALE_V0.md",
        "## Art. 1.\nTesto di modifica.\n",
        "Modificazioni agli articoli 56, 57 e 60 della Costituzione.",
        "063C0002",
    )
    _fixture_md(
        corpus,
        "1948-02-26_048C0003_VIGENZA_V0.md",
        "## Art. 1.\nTesto.\n",
        "Statuto speciale per la Sardegna.",
        "048C0003",
    )

    revisioni = scrivi_revisioni(tmp_path / "out", collezione_dir=corpus)
    assert len(revisioni) == 2
    out = tmp_path / "out" / "revisioni_costituzionali.parquet"
    assert out.exists()
    table = pq.read_table(out)
    assert table.column_names == [
        "urn", "codice_redazionale", "data", "titolo",
        "articoli_modificati", "n_articoli", "tipo",
    ]
    rows = table.to_pylist()
    by_code = {r["codice_redazionale"]: r for r in rows}
    rev = by_code["063C0002"]
    assert rev["articoli_modificati"] == [56, 57, 60]
    assert rev["n_articoli"] == 3
    assert rev["tipo"] == "modifica_costituzione"
    stat = by_code["048C0003"]
    assert stat["articoli_modificati"] == []
    assert stat["tipo"] == "statuto_speciale"


def test_config_revisioni_dichiara_mart():
    import yaml

    cfg = yaml.safe_load(
        (REPO_ROOT / "datasets/revisioni-costituzionali/dataset.yml").read_text(
            encoding="utf-8"
        )
    )
    assert cfg["dataset"]["name"] == "revisioni_costituzionali"
    assert cfg["dataset"]["time_coverage"] == {"start_year": 1947, "end_year": 2026}
    tables = [t["name"] for t in cfg["mart"]["tables"]]
    assert tables == ["mart_revisioni_costituzionali"]
    rule = cfg["mart"]["validate"]["table_rules"]["mart_revisioni_costituzionali"]
    assert rule["primary_key"] == ["urn"]
    assert rule["not_null"] == ["urn"]


def test_extract_testi_only_genera_anche_revisioni(tmp_path, monkeypatch):
    from lab_tools import extract as mod

    corpus = tmp_path / "Leggi costituzionali"
    corpus.mkdir()
    _fixture_md(
        corpus,
        "1963-02-09_063C0002_ORIGINALE_V0.md",
        "## Art. 1.\nTesto di modifica.\n",
        "Modificazioni agli articoli 56, 57 e 60 della Costituzione.",
        "063C0002",
    )
    out = tmp_path / "out"
    monkeypatch.setattr(mod, "OUTDIR", out)
    monkeypatch.setattr(mod, "collezioni_legislative", lambda: [corpus])

    assert mod.main(["--testi-only"]) == 0
    assert (out / "testi.parquet").exists()
    assert (out / "revisioni_costituzionali.parquet").exists()
    assert not (out / "normativa.parquet").exists()


def test_estrazione_corpus_reale():
    if not CORPUS_DIR.is_dir():
        pytest.skip("checkout sparso: collezione Leggi costituzionali assente")
    revisioni = estrai_revisioni(CORPUS_DIR)
    assert len(revisioni) == 50
    by_tipo: dict[str, int] = {}
    for r in revisioni:
        by_tipo[r["tipo"]] = by_tipo.get(r["tipo"], 0) + 1
    assert by_tipo == {
        "modifica_costituzione": 20,
        "statuto_speciale": 17,
        "altra_legge_costituzionale": 13,
    }
    by_code = {r["codice_redazionale"]: r for r in revisioni}
    assert by_code["001G0430"]["articoli_modificati"] == list(range(114, 134))
    assert by_code["099G0559"]["articoli_modificati"] == [121, 122, 123, 126]
    assert by_code["012G0064"]["articoli_modificati"] == [81, 97, 117, 119]
    assert by_code["067C0001"]["tipo"] == "altra_legge_costituzionale"


def test_mart_revisioni_costituzionali_sql(tmp_path):
    raw = tmp_path / "raw.parquet"
    revis = [
        {
            "urn": "urn:nir:stato:legge.costituzionale:1963-02-09;2",
            "codice_redazionale": "063C0002",
            "data": "1963-02-09",
            "titolo": "Modificazioni agli articoli 56, 57 e 60.",
            "articoli_modificati": [56, 57, 60],
            "n_articoli": 3,
            "tipo": "modifica_costituzione",
        },
        {
            "urn": "urn:nir:stato:legge.costituzionale:1948-02-26;3",
            "codice_redazionale": "048C0003",
            "data": "1948-02-26",
            "titolo": "Statuto speciale per la Sardegna.",
            "articoli_modificati": [],
            "n_articoli": 0,
            "tipo": "statuto_speciale",
        },
    ]
    scrivi_parquet(revis, raw)

    con = duckdb.connect()
    con.execute(
        "CREATE OR REPLACE MACRO normalize_string(val) AS NULLIF(TRIM(val::VARCHAR), '')"
    )
    clean_sql = (REPO_ROOT / "datasets/revisioni-costituzionali/sql/clean.sql").read_text(
        encoding="utf-8"
    )
    mart_sql = (
        REPO_ROOT / "datasets/revisioni-costituzionali/sql/mart_revisioni_costituzionali.sql"
    ).read_text(encoding="utf-8")
    con.execute(f"CREATE VIEW raw_input AS SELECT * FROM read_parquet('{raw.as_posix()}')")
    clean = con.execute(clean_sql).fetchdf()
    con.execute("CREATE VIEW clean_input AS SELECT * FROM clean")
    mart = con.execute(mart_sql).fetchdf()

    assert list(clean.columns) == [
        "urn", "codice_redazionale", "data", "titolo",
        "articoli_modificati", "n_articoli", "tipo",
    ]
    assert str(clean.loc[0, "data"])[:10] == "1963-02-09"
    assert list(clean.loc[0, "articoli_modificati"]) == [56, 57, 60]
    assert list(mart.columns) == list(clean.columns)
    assert len(mart) == 2
