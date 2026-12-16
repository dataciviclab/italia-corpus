"""Estrae metadati da tutte le collezioni legislative del corpus.
Dedup per filename: ogni atto appare una volta con campo 'collezioni' multiplo.

Produce Parquet in data/derived/.

Uso: python -m lab_tools.extract
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from lab_tools._frontmatter import parse_frontmatter
from lab_tools._paths import OUTDIR, collezioni_legislative
from lab_tools.identity import versione_da_filename as _versione_da_filename

# Atti UE: singolari e plurali, con/senza (UE), n., delegato/di esecuzione
# Cattura 3 gruppi: (tipo_parola, anno, numero)
# L'anno è il primo gruppo di 4 cifre prima dello slash; in formato
# "n. 1025/2012" l'anno è DOPO lo slash e viene scambiato in _estrai_riferimento_ue.
RE_DOC_UE = re.compile(
    r'(?:direttiva|regolamento|decisione|direttive|regolamenti|decisioni)\s*'
    r'(?:delegat[oa]\s*|di\s+esecuzione\s*)?'
    r'(?:\(?\s*UE\s*\)?\s*)?'
    r'(?:n\.?\s*)?'
    r'\(?(\d{4})\)?\s*[/-]\s*(\d+)',
    re.IGNORECASE,
)
_TIPO_CELEX = {"direttiva": "L", "regolamento": "R", "decisione": "D",
               "direttive": "L", "regolamenti": "R", "decisioni": "D"}


def _estrai_riferimento_ue(oggetto: str) -> tuple[str | None, int | None]:
    """Estrae tipo, anno e numero del PRIMO riferimento UE non secondario.

      'direttiva 2019/944' -> (32019L0944, 2019)
      'regolamento (UE) n. 1025/2012' -> (32012R1025, 2012)

    Riferimenti secondari (preceduti da 'abroga', 'modifica', ecc.)
    vengono saltati in favore del primo match principale.
    Se anno catturato non è nel range 1950-2030 (es. formato
    'n. 1025/2012'), anno e numero vengono scambiati.
    """
    matches = list(RE_DOC_UE.finditer(oggetto or ""))
    if not matches:
        return "", None

    parole_secondarie = frozenset(['abroga', 'abrogata', 'sostituisce',
        'sostituita', 'modifica', 'deroga', 'derogata'])

    def _e_principale(m) -> bool:
        """True se il match NON è preceduto da parole secondarie."""
        start = max(0, m.start() - 60)
        prefix = (oggetto or "")[start:m.start()].lower()
        return not any(w in prefix for w in parole_secondarie)

    # Cerca il primo match principale
    target = None
    for m in matches:
        if _e_principale(m):
            target = m
            break
    if target is None:
        target = matches[0]  # fallback: primo match assoluto

    # Identifica il tipo (direttiva/regolamento/decisione) dalla parola matchata
    full_text = target.group(0).lower()
    tipo = None
    for t in _TIPO_CELEX:
        if full_text.startswith(t):
            tipo = t
            break
    if not tipo:
        return "", None

    anno_candidato = int(target.group(1))
    num = target.group(2)

    # Se l'anno candidato non è valido, swap (formato 'n. 1025/2012')
    if not (1950 <= anno_candidato <= 2030):
        anno_valido = int(num)
        if not (1950 <= anno_valido <= 2030):
            return "", None
        celex = f"3{anno_valido:04d}{_TIPO_CELEX.get(tipo, 'X')}{anno_candidato:04d}"
        return celex, anno_valido

    anno = anno_candidato
    codice = _TIPO_CELEX.get(tipo, "X")
    celex = f"3{anno:04d}{codice}{int(num):04d}"
    return celex, anno


def _get_body(raw: str) -> str:
    """Estrae il body dal testo markdown, saltando il frontmatter YAML."""
    if raw.startswith("---"):
        end = raw.find("---", 3)
        if end >= 0:
            return raw[end + 3:].strip()
    return raw.strip()


# Marker tombstone nel body (Normattiva sostituisce il testo degli atti
# abrogati/decaduti con questi segnaposto).
RE_ABROGATO = re.compile(r"PROVVEDIMENTO\s+ABROGATO", re.IGNORECASE)
RE_DECADUTO = re.compile(r"DECRETO\s+DECADUTO", re.IGNORECASE)


def _detect_stato(body: str) -> str:
    """Rileva lo stato normativo dell'atto dal body.

    - 'abrogato': contiene marker 'PROVVEDIMENTO ABROGATO'
    - 'decaduto': contiene marker 'DECRETO DECADUTO'
    - 'vigente': nessun marker trovato
    """
    if RE_ABROGATO.search(body):
        return "abrogato"
    if RE_DECADUTO.search(body):
        return "decaduto"
    return "vigente"


def _body_metrics(body: str) -> dict:
    """Calcola metriche testuali dal body di un atto normativo.

    Restituisce lunghezza_caratteri, lunghezza_parole, riferimenti_interni.
    """
    return {
        "lunghezza_caratteri": len(body),
        "lunghezza_parole": len(body.split()) if body else 0,
        "riferimenti_interni": body.count("../"),
    }


def extract(filepath: Path, collezione: str = "") -> dict | None:
    """Estrae metadati da un file .md del corpus.

    Tutti i file hanno frontmatter YAML con tipo, numero, data, titolo, urn,
    codice_redazionale, vigente.
    """
    raw = filepath.read_text("utf-8", errors="replace")
    body = _get_body(raw)
    metrics = _body_metrics(body)

    fm = parse_frontmatter(raw)
    if not fm or not fm.get("tipo"):
        return None

    tipo = str(fm["tipo"])
    numero = str(fm.get("numero", ""))
    data = str(fm.get("data", ""))
    oggetto = str(fm.get("titolo", "")) or filepath.name.replace(".md", "")[:500]
    urn = str(fm.get("urn", ""))
    codice_redazionale = str(fm.get("codice_redazionale", ""))
    anno_atto = int(data[:4]) if len(data) >= 4 and data[:4].isdigit() else 0
    celex, anno = _estrai_riferimento_ue(oggetto)
    ritardo = (anno_atto - anno) if anno and anno <= anno_atto < anno + 100 else None
    stato = _detect_stato(body)
    versione, snapshot_data = _versione_da_filename(filepath.name)

    return {
        "collezione": collezione, "filename": filepath.name,
        "tipo": tipo, "data": data, "numero": numero,
        "oggetto": oggetto[:500],
        "celex": celex or "", "anno_atto": anno_atto,
        "anno_dir": anno or 0, "ritardo": ritardo,
        "urn": urn, "codice_redazionale": codice_redazionale,
        "stato": stato,
        "versione": versione, "snapshot_data": snapshot_data,
        "vigente": stato == "vigente",
        # il testo viaggia nel record (è già in memoria): `main` lo scrive in
        # `testi.parquet` e lo toglie da `normativa.parquet`
        "testo": body,
        **metrics,
    }



def _marca_is_current(records: list[dict]) -> None:
    """Una sola riga `is_current=True` per URN (identità dell'atto).

    Regola: `VIGENZA` con `snapshot_data` più recente → altrimenti `ORIGINALE`
    → tie: `duplicato=false` → ordine lessicale del filename. Deterministica:
    non dipende dall'ordine dei file su disco.
    """
    per_urn: dict[str, list[dict]] = {}
    for r in records:
        r["is_current"] = True
        urn = (r.get("urn") or "").strip()
        if urn:
            per_urn.setdefault(urn, []).append(r)

    for gruppo in per_urn.values():
        if len(gruppo) == 1:
            continue
        # sort stabile: dall'ultimo criterio al primo
        ordinato = sorted(gruppo, key=lambda r: r["filename"])
        ordinato.sort(key=lambda r: bool(r.get("duplicato")))
        ordinato.sort(key=lambda r: r.get("snapshot_data") or "", reverse=True)
        ordinato.sort(key=lambda r: 0 if r.get("versione") == "VIGENZA" else 1)
        for r in gruppo:
            r["is_current"] = r is ordinato[0]


def _dedup(records: list[dict]) -> list[dict]:
    """Raggruppa per filename: merge collezioni, tiene primo record.

    Non marca i duplicati: le versioni dello stesso atto non sono duplicati.
    Vedi `_marca_duplicati`, chiamata dopo `_marca_is_current`.
    """
    by_file: dict[str, dict] = {}
    for r in records:
        fn = r["filename"]
        if fn in by_file:
            existing = by_file[fn]["collezione"]
            nuova = r["collezione"]
            if nuova and nuova not in existing:
                by_file[fn]["collezione"] = existing + ";" + nuova
        else:
            by_file[fn] = dict(r)

    return list(by_file.values())


def _marca_duplicati(records: list[dict]) -> None:
    """`duplicato` = più di una espressione **corrente** per lo stesso atto.

    Le versioni storiche (ORIGINALE + VIGENZA, snapshot successivi) non sono
    duplicati: sono la normalità. Un duplicato vero sarebbe due espressioni
    correnti per lo stesso URN — oggi 0, resta come guardia.

    Va chiamata DOPO `_marca_is_current`: prima non si sa quale riga è corrente.
    """
    from collections import Counter

    correnti = Counter(r["urn"] for r in records if r.get("is_current") and r.get("urn"))
    for r in records:
        urn = r.get("urn") or ""
        r["duplicato"] = bool(urn) and correnti.get(urn, 0) > 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Estrae metadati e testi dal corpus")
    parser.add_argument(
        "--testi-only",
        action="store_true",
        help="scrive solo data/derived/testi.parquet (non tocca normativa.parquet)",
    )
    args = parser.parse_args(argv)

    OUTDIR.mkdir(parents=True, exist_ok=True)
    # Side product: leggi costituzionali → revisioni (con articoli modificati).
    # Scritto anche in `--testi-only` perché il publish-on-merge lo rigenera
    # dalle collezioni del checkout senza passare dal build.
    from lab_tools.revisioni_costituzionali import scrivi_revisioni

    revisioni = scrivi_revisioni(
        OUTDIR,
        collezioni=collezioni_legislative(),
    )
    if revisioni:
        print(f"Revisioni costituzionali: {len(revisioni)} leggi")

    records: list[dict] = []
    for col_dir in collezioni_legislative():
        nome = col_dir.name
        for f in sorted(col_dir.glob("*.md")):
            r = extract(f, collezione=nome)
            if r:
                records.append(r)
    records = _dedup(records)
    _marca_is_current(records)
    _marca_duplicati(records)
    if not records:
        print("Nessun atto estratto.")
        return
    print(f"TOTALE: {len(records)} atti")
    print(f"Con CELEX: {sum(1 for r in records if r['celex'])}")
    print(f"Duplicati: {sum(1 for r in records if r.get('duplicato'))}")
    n_current = sum(1 for r in records if r["is_current"])
    n_urn = len({r["urn"] for r in records if r["urn"]})
    print(f"Atti correnti (is_current): {n_current} su {n_urn} URN distinti")
    ignote = [r["filename"] for r in records if not r["versione"]]
    if ignote:
        print(f"ATTENZIONE: {len(ignote)} file senza marker di versione (es. {ignote[:3]})")

    try:
        import pandas as pd
        df = pd.DataFrame(records)
        # testi: dataset separato (filename, urn, testo). Il testo NON va in
        # `normativa` (metadati) né in git: zstd ~98MB, rigenerato nel publish.
        testi = df[["filename", "urn", "testo"]].copy()
        tpq = OUTDIR / "testi.parquet"
        testi.to_parquet(tpq, index=False, compression="zstd")
        print(f"Testi: {tpq} ({len(testi)} righe, {testi['testo'].str.len().sum()/1e6:.0f} MB)")
        if args.testi_only:
            # nel publish-on-merge non c'è il derive completo: non toccare
            # `normativa.parquet` (senza materia/stato/qualità sarebbe un regressione)
            return 0
        pqt = OUTDIR / "normativa.parquet"
        df.drop(columns=["testo"]).to_parquet(pqt, index=False)
        print(f"Parquet: {pqt} ({len(df)} righe)")
    except ImportError:
        print("pandas non installato, parquet non generato.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
