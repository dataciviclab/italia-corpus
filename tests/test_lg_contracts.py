"""Contratti consumer legal-graph: mart_lg_atti/relazioni/catalogo/direttive."""

from __future__ import annotations

from pathlib import Path

import duckdb
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent


def _sql(rel: str) -> str:
    return (REPO_ROOT / rel).read_text("utf-8")


def _yml(rel: str) -> dict:
    return yaml.safe_load((REPO_ROOT / rel).read_text("utf-8"))


def _copy(con, path: Path, sql: str, params: list | None = None) -> None:
    con.execute(f"COPY ({sql}) TO '{path}' (FORMAT PARQUET)", params or [])


def test_config_dichiara_i_quattro_mart_lg():
    checks = {
        "datasets/normativa/dataset.yml": ("mart_lg_atti", ["urn"]),
        "datasets/riferimenti/dataset.yml": (
            "mart_lg_relazioni",
            ["fonte_urn", "bersaglio_urn", "bersaglio_id", "bersaglio_celex",
             "rel_type", "rel_type_fonte", "origine"],
        ),
        "datasets/atti-index/dataset.yml": ("mart_lg_catalogo", ["urn"]),
        "datasets/direttive-ue/dataset.yml": ("mart_lg_direttive", ["celex"]),
    }
    for path, (table, pk) in checks.items():
        cfg = _yml(path)
        names = [t["name"] for t in cfg["mart"]["tables"]]
        assert table in names, path
        assert cfg["mart"]["validate"]["table_rules"][table]["primary_key"] == pk
    # support dataset del produttore per gli atti API e le relazioni AKN
    norm = {s["name"] for s in _yml("datasets/normativa/dataset.yml")["support"]}
    rif = {s["name"] for s in _yml("datasets/riferimenti/dataset.yml")["support"]}
    assert "atti_api" in norm
    assert "akn_relations" in rif


def test_mart_lg_atti_union_e_dedup(tmp_path):
    con = duckdb.connect()
    api = tmp_path / "atti_api.parquet"
    con.execute(
        f"""COPY (
          SELECT 'urn:legge:1' AS urn, 'Api 1' AS titolo, 'LEGGE1' AS tipo_descrizione,
                 1 AS numero, 2020 AS anno, DATE '2020-02-01' AS vigenza_inizio,
                 NULL::DATE AS vigenza_fine, 'vigente' AS stato, 'fiscale' AS materia
          UNION ALL
          SELECT 'urn:legge:2', 'Api 2', 'LEGGE2', 2, 2021, DATE '2021-02-01',
                 DATE '2024-01-01', 'abrogato', NULL
        ) TO '{api}' (FORMAT PARQUET)"""
    )
    con.execute(
        """CREATE VIEW clean_input AS SELECT
            'urn:legge:1' AS urn, 'LEGGE' AS tipo, DATE '2020-01-01' AS data,
            '1' AS numero, 'Corpus 1' AS oggetto, '' AS celex, 2020 AS anno_atto,
            '001G0001' AS codice_redazionale, 'vigente' AS stato,
            'esclusione' AS vigenza_fonte, 'fiscale' AS materia,
            80::BIGINT AS qualita_score, 1::BIGINT AS sunsetting_score,
            5::BIGINT AS eta_anni, 1::BIGINT AS anni_senza_citazioni,
            DATE '2020-01-10' AS ingresso_in_vigore, 'f.md' AS filename,
            'DL e leggi di conversione' AS collezione,
            1234::BIGINT AS lunghezza_caratteri, 200::BIGINT AS lunghezza_parole,
            3::BIGINT AS n_citazioni, false AS orfano, 10::BIGINT AS akn_n_refs,
            2::BIGINT AS akn_n_active_mods, 1::BIGINT AS akn_n_passive_ref,
            0::BIGINT AS akn_n_repeal_events, NULL::VARCHAR AS abrogato_da,
            0::BIGINT AS n_abrogazioni, true AS is_current, true AS in_corpus"""
    )
    sql = _sql("datasets/normativa/sql/mart_lg_atti.sql").replace(
        "'{support.atti_api.clean}'", f"'{api}'"
    )
    out = con.execute(sql).fetchdf()
    assert len(out) == 2
    assert out["urn"].is_unique
    r1 = out.set_index("urn").loc["urn:legge:1"]
    assert r1.origine_fonte == "corpus" and r1.in_corpus
    assert r1.collezione == "DL e leggi di conversione"
    assert r1.lunghezza_caratteri == 1234 and r1.lunghezza_parole == 200
    r2 = out.set_index("urn").loc["urn:legge:2"]
    assert r2.origine_fonte == "atti_api" and not r2.in_corpus
    assert str(r2.vigenza_fine)[:10] == "2024-01-01"


def test_mart_lg_relazioni_provenienza_e_union(tmp_path):
    con = duckdb.connect()
    akn = tmp_path / "akn_relations.parquet"
    _copy(
        con,
        akn,
        """SELECT * FROM (VALUES
            ('urn:a', 'urn:b', 'citation', 'ref', 'detail', 'art_2', 'art_2', ''),
            ('urn:a', 'urn:c', 'insertion', 'activeModification', '', 'art_3', 'art_3', 'contesto modifica'),
            ('urn:a', 'urn:d', 'substitution', 'activeModification', '', '', '', 'Note all''art. 1: si riporta')
        ) t(fonte_urn, target_urn, rel_type, origin, detail, locator, articolo, contesto)""",
    )
    con.execute(
        """CREATE VIEW clean_input AS SELECT * FROM (VALUES
            ('urn:a', 'urn:b', '', '', 'citation', 'akn', 1, 2020, 2020, 2010, 'nir',
             'in_corpus', 'ha disposto (con l''art. 1) l''abrogazione', '', false),
            ('urn:a', 'urn:e', '', '', 'abroga', 'regex', 1, 2020, 2020, 2010, 'nir',
             'in_corpus', 'ha disposto (con l''art. 2) l''abrogazione', '', false),
            ('urn:a', '', 'costituzione:art:3', '', 'cita_costituzione', 'costituzione', 1,
             2020, 2020, NULL, '', '', 'ricevuto il testo', '', false),
            ('urn:a', 'urn:f', '', '', 'citation', 'regex', 1, 2020, 2020, 2010, 'nir',
             'in_corpus', 'corredata delle relative note, ai sensi dell''art. 10', '', false),
            ('urn:a', 'urn:g', '', '', 'citation', 'regex', 1, 2020, 2020, 2010, 'nir',
             'in_corpus', 'Note all''art. 1: si riporta il testo', '', false),
            ('urn:a', 'urn:h', '', '', 'citation', 'regex', 1, 2020, 2020, 2010, 'nir',
             'in_corpus', 'Note alle premesse — articolo 17 della legge 400/1988', '', false),
            ('urn:a', 'urn:i', '', '', 'citation', 'regex', 1, 2020, 2020, 2010, 'nir',
             'in_corpus', 'Nota dell''art. 6: si riporta il testo', '', false),
            ('urn:a', 'urn:j', '', '', 'citation', 'regex', 1, 2020, 2020, 2010, 'nir',
             'in_corpus', 'Vista la comunicazione con nota dell''8 novembre 1989, a norma dell''art. 17', '', false),
            ('urn:a', 'urn:k', '', '', 'citation', 'regex', 1, 2020, 2020, 2010, 'nir',
             'in_corpus', 'allega alla nota informativa di cui all''articolo 179', '', false),
            ('urn:a', 'urn:l', '', '', 'citation', 'regex', 1, 2020, 2020, 2010, 'nir',
             'in_corpus', 'NOTA BENE: il certificato medico', '', false)
        ) t(fonte_urn, bersaglio_urn, bersaglio_id, bersaglio_celex, rel_type, origine,
            peso, fonte_anno, fonte_anno_espressione, bersaglio_anno, dominio_bersaglio,
            esito, contesto, articolo, clausola_lettura)"""
    )
    sql = _sql("datasets/riferimenti/sql/mart_lg_relazioni.sql").replace(
        "'{support.akn_relations.clean}'", f"'{akn}'"
    )
    out = con.execute(sql).fetchdf()
    pk = ["fonte_urn", "bersaglio_urn", "bersaglio_id", "bersaglio_celex",
          "rel_type", "rel_type_fonte", "origine"]
    assert not out.duplicated(pk).any()
    by_rel = out.set_index("rel_type")
    assert by_rel.loc["aggiornamento", "in_nota"] is not None
    # Il join a `akn_relations` riporta articolo/locator/detail sulle citation AKN.
    agg = out[out["rel_type"] == "aggiornamento"].iloc[0]
    assert agg["articolo"] == "art_2"
    assert agg["locator"] == "art_2"
    assert agg["detail"] == "detail"
    assert "aggiornamento" in set(out.rel_type)
    assert "modifica" in set(out.rel_type) and "sostituisce" in set(out.rel_type)
    assert by_rel.loc["cita_costituzione", "target_id"] == "costituzione:art:3"
    assert by_rel.loc["cita_costituzione", "bersaglio_id"] == "costituzione:art:3"
    assert bool(by_rel.loc["sostituisce", "in_nota"]) is True
    # aggiornamento vale solo per le citation: abroga/cita_costituzione restano tali
    abroga = out[out["rel_type"] == "abroga"]
    assert len(abroga) == 1
    assert abroga.iloc[0]["contesto"].startswith("ha disposto")
    # in_nota non scatta su «relative note» ordinarie, ma sul marcatore di nota
    ordinary = out[out["contesto"].str.contains("relative note")]
    assert len(ordinary) == 1 and not bool(ordinary.iloc[0]["in_nota"])
    note = out[out["contesto"].str.contains("Note all'art")]
    assert len(note) >= 1 and bool(note["in_nota"].all()) is True
    # intestazione strutturale (prefissata da grafo_riferimenti) -> in_nota
    premesse = out[out["bersaglio_urn"] == "urn:h"].iloc[0]
    assert bool(premesse["in_nota"]) is True
    nota_dell_art = out[out["bersaglio_urn"] == "urn:i"].iloc[0]
    assert bool(nota_dell_art["in_nota"]) is True
    # Falsi positivi da testo ordinario: nota dell'8/11/1989, nota informativa, NOTA BENE
    for urn_falso in ("urn:j", "urn:k", "urn:l"):
        falso = out[out["bersaglio_urn"] == urn_falso].iloc[0]
        assert bool(falso["in_nota"]) is False, urn_falso
    # le relazioni AKN tipizzate espongono origine canonica 'akn'
    akn_typed = out[out["rel_type"].isin(["modifica", "sostituisce"])]
    assert set(akn_typed["origine"]) == {"akn"}


def test_mart_lg_catalogo_e_direttive(tmp_path):
    con = duckdb.connect()
    con.execute(
        """CREATE VIEW clean_input AS SELECT * FROM (VALUES
            ('26G00001', DATE '2026-01-01', '1', 'non_abrogato', 'LEGGE', 2026, '1',
             'Titolo 1', 'Descrizione 1', false, 'urn:legge:1', 'fiscale'),
            ('26G00002', DATE '2026-01-02', '3', 'abrogato', 'DECRETO', 2026, '2',
             '', 'Descrizione 2', true, 'urn:legge:2', 'fiscale')
        ) t(codice_redazionale, data_gu, classe, stato, denominazione, anno, numero,
            titolo, descrizione, in_corpus, urn, materia)"""
    )
    out = con.execute(_sql("datasets/atti-index/sql/mart_lg_catalogo.sql")).fetchdf()
    assert list(out.columns) == [
        "urn", "tipo", "numero", "titolo", "anno", "codice_redazionale",
        "data_gu", "stato", "materia",
    ]
    assert len(out) == 1 and out.iloc[0]["urn"] == "urn:legge:1"

    con.execute("DROP VIEW clean_input")
    con.execute(
        """CREATE VIEW clean_input AS SELECT * FROM (VALUES
            ('31989L0391', 'Direttiva', DATE '1989-06-12', true, 'risolto'),
            ('x', 'Non risolta', NULL, NULL, 'non_risolto')
        ) t(celex, titolo, data, in_vigore, stato)"""
    )
    out = con.execute(_sql("datasets/direttive-ue/sql/mart_lg_direttive.sql")).fetchdf()
    assert len(out) == 1
    assert out.iloc[0]["celex"] == "31989L0391"
    assert out.iloc[0]["stato"] == "vigente"

def test_mart_lg_catalogo_dedup_urn_regola_documentata():
    con = duckdb.connect()
    con.execute(
        """CREATE VIEW clean_input AS SELECT * FROM (VALUES
            ('26G00010', DATE '1901-01-01', '3', 'abrogato', 'LEGGE', 1901, '10',
             'Titolo vecchio', 'Descrizione vecchia', false, 'urn:dup', 'fiscale'),
            ('26G00011', DATE '1902-01-01', '1', 'vigente', 'LEGGE', 1902, '11',
             'Titolo recente', 'Descrizione recente', false, 'urn:dup', 'fiscale'),
            ('26G00020', DATE '1900-01-01', '1', 'vigente', 'LEGGE', 1900, '20',
             'Titolo B', 'Descrizione B', false, 'urn:tie', 'lavoro'),
            ('26G00021', DATE '1900-01-01', '1', 'vigente', 'LEGGE', 1900, '21',
             'Titolo A', 'Descrizione A', false, 'urn:tie', 'lavoro')
        ) t(codice_redazionale, data_gu, classe, stato, denominazione, anno, numero,
            titolo, descrizione, in_corpus, urn, materia)"""
    )
    out = con.execute(_sql("datasets/atti-index/sql/mart_lg_catalogo.sql")).fetchdf()
    by_urn = out.set_index("urn")
    assert set(out["urn"]) == {"urn:dup", "urn:tie"}
    # data più recente vince; a parità di data vince il codice_redazionale minore
    assert by_urn.loc["urn:dup", "titolo"] == "Titolo recente"
    assert by_urn.loc["urn:dup", "stato"] == "vigente"
    assert by_urn.loc["urn:tie", "codice_redazionale"] == "26G00020"
    assert by_urn.loc["urn:tie", "titolo"] == "Titolo B"

