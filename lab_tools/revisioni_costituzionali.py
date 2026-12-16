"""Estrae le leggi di revisione costituzionale dalla collezione `Leggi costituzionali`.

L'estrazione è logica di dominio di italia-corpus: gli articoli della
Costituzione modificati sono ricavati prima dal titolo e, se il titolo non li
esplicita, dai blocchi `## Art. N.` del testo (escludendo le sezioni NOTE).
Produce `data/derived/revisioni_costituzionali.parquet`, letto dal dataset
`revisioni_costituzionali`.
"""

from __future__ import annotations

import argparse
import csv
import logging
import re
from pathlib import Path
from typing import Any

from lab_tools._frontmatter import parse_frontmatter
from lab_tools._paths import OUTDIR, collezioni_legislative

logger = logging.getLogger("revisioni-costituzionali")

COLLEZIONE = "Leggi costituzionali"
OUTPUT_FILENAME = "revisioni_costituzionali.parquet"

# ---------------------------------------------------------------------------
# 1. Estrazione dal TITOLO
# ---------------------------------------------------------------------------

# "all'articolo N della Costituzione", "dell'articolo N della Costituzione"
RE_UNO = re.compile(
    r"(?:all['\u2019]|dell['\u2019])articolo\s+(\d+)\s+della\s+Costituzione",
    re.IGNORECASE,
)

# "Modifiche agli articoli N, M e O della Costituzione"
# "Modificazioni agli articoli N, M e O della Costituzione"
# "Modifiche degli articoli N, M e O della Costituzione"
RE_PIU = re.compile(
    r"(?:Modifica|Modifiche|Modificazioni|Modificazione)\s+"
    r"(?:all['\u2019]|degli|agli)\s+articol[oi]\s+"
    r"((?:\d+(?:,\s*|\s+e\s+)*)+)",
    re.IGNORECASE,
)

# "Revisione dell'articolo N della Costituzione"
RE_REV = re.compile(r"Revisione\s+dell['\u2019]articolo\s+(\d+)", re.IGNORECASE)

# "Modifiche al titolo V della parte seconda della Costituzione"
RE_TIT_V = re.compile(
    r"Modifiche\s+al\s+titolo\s+([VX]+)\s+della\s+parte\s+seconda",
    re.IGNORECASE,
)

NUM_RE = re.compile(r"\d+")

TITOLO_MAP: dict[str, list[int]] = {
    "V": list(range(114, 133 + 1)),
}


def _numeri(testo: str) -> list[int]:
    return [int(n) for n in NUM_RE.findall(testo)]


def _estrai_dal_titolo(titolo: str) -> list[int]:
    m = RE_PIU.search(titolo)
    if m:
        return _numeri(m.group(1))
    m = RE_UNO.search(titolo)
    if m:
        return [int(m.group(1))]
    m = RE_REV.search(titolo)
    if m:
        return _numeri(m.group(1))
    m = RE_TIT_V.search(titolo)
    if m:
        return TITOLO_MAP.get(m.group(1), [])
    return []


# ---------------------------------------------------------------------------
# 2. Estrazione dal TESTO (fallback)
# ---------------------------------------------------------------------------

# Keyword che indicano una modifica costituzionale
MOD_KW = [
    "sostituit", "modificat", "aggiunt", "soppress", "apportat",
    "inserit", "abrogat", "premesso",
]

# Header ## Art. N.
ART_HDR = re.compile(r"^##\s+Art\.\s+\d+[^\n]*", re.M)

# Inizio NOTE
NOTE_START = re.compile(r"^Note\s", re.M)

# Link markdown a un articolo della Costituzione: il testo del link
# deve contenere "della Costituzione" o "Costituzione"
ART_LINK = re.compile(
    r"\[([^\]]*(?:della\s+)?Costituzione[^\]]*)\]\([^)]*#art_(\d+)[^)]*\)",
    re.IGNORECASE,
)


def _estrai_dal_testo(testo_completo: str) -> list[int]:
    """Cerca articoli modificati nei blocchi ## Art. N. del testo.

    Esclude frontmatter e sezioni NOTE. Considera solo blocchi con keyword.
    """
    testo = re.sub(r"^---.*?---\n*", "", testo_completo, count=1, flags=re.DOTALL)

    headers = list(ART_HDR.finditer(testo))
    if not headers:
        return []

    articoli: set[int] = set()

    for i, h in enumerate(headers):
        start = h.start()
        end = headers[i + 1].start() if i + 1 < len(headers) else len(testo)
        blocco = testo[start:end]

        nm = NOTE_START.search(blocco)
        if nm:
            blocco = blocco[: nm.start()]

        blocco_lower = blocco.lower()
        if not any(kw in blocco_lower for kw in MOD_KW):
            continue

        for link_m in ART_LINK.finditer(blocco):
            articoli.add(int(link_m.group(2)))

    return sorted(articoli)


# ---------------------------------------------------------------------------
# 3. Classificazione
# ---------------------------------------------------------------------------


def _classifica(titolo: str, articoli_modificati: list[int]) -> str:
    if re.search(
        r"Statuto\s+speciale|statut[oi]\s+speciali|"
        r"Statuto\s+della\s+Regione\s+siciliana|"
        r"Conversione in legge costituzionale dello Statuto|"
        r"Modifica\s+dell['\u2019]articolo\s+\d+\s+dello\s+Statuto|"
        r"Modifiche\s+ed\s+integrazioni\s+agli\s+statuti",
        titolo, re.IGNORECASE,
    ):
        return "statuto_speciale"

    if re.search(
        r"referendum|Proroga del termine|Cessazione degli effetti|"
        r"Soppressione del Senato|Scadenza del termine|"
        r"Norme integrative|Norme sui giudizi|"
        r"Commissione parlamentare|Commissione per le riforme|"
        r"Assegnazione di tre Senatori|Indizione di un",
        titolo, re.IGNORECASE,
    ):
        return "altra_legge_costituzionale"

    if articoli_modificati:
        return "modifica_costituzione"

    return "altra_legge_costituzionale"


# ---------------------------------------------------------------------------
# 4. Estrazione e output
# ---------------------------------------------------------------------------


def _data_iso(value: Any) -> str:
    if value is None:
        return ""
    if hasattr(value, "isoformat"):
        return str(value.isoformat())
    return str(value)


def estrai_revisioni(corpus_dir: Path) -> list[dict[str, Any]]:
    if not corpus_dir.exists():
        logger.error("Directory non trovata: %s", corpus_dir)
        return []

    md_files = sorted(corpus_dir.glob("*.md"))
    logger.info("Trovati %d file in %s", len(md_files), corpus_dir)

    revisioni: list[dict[str, Any]] = []
    for fpath in md_files:
        text = fpath.read_text("utf-8")
        meta = parse_frontmatter(text) or {}
        titolo = str(meta.get("titolo") or fpath.stem)

        articoli = _estrai_dal_titolo(titolo)
        if not articoli:
            articoli = _estrai_dal_testo(text)

        tipo = _classifica(titolo, articoli)
        if tipo != "modifica_costituzione":
            articoli = []

        revisioni.append(
            {
                "urn": str(meta.get("urn") or ""),
                "codice_redazionale": str(meta.get("codice_redazionale") or ""),
                "data": _data_iso(meta.get("data")),
                "titolo": titolo,
                "articoli_modificati": articoli,
                "n_articoli": len(articoli),
                "tipo": tipo,
            }
        )
    return revisioni


def scrivi_parquet(revisioni: list[dict[str, Any]], path: Path) -> None:
    import pyarrow as pa
    import pyarrow.parquet as pq

    table = pa.table(
        {
            "urn": [r.get("urn", "") for r in revisioni],
            "codice_redazionale": [r.get("codice_redazionale", "") for r in revisioni],
            "data": [r.get("data", "") for r in revisioni],
            "titolo": [r.get("titolo", "") for r in revisioni],
            "articoli_modificati": pa.array(
                [r.get("articoli_modificati", []) for r in revisioni],
                type=pa.list_(pa.int64()),
            ),
            "n_articoli": [r.get("n_articoli", 0) for r in revisioni],
            "tipo": [r.get("tipo", "") for r in revisioni],
        }
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(table, str(path))
    logger.info("Scritto %s (%d righe)", path, len(revisioni))


def scrivi_csv(revisioni: list[dict[str, Any]], path: Path) -> None:
    campi = [
        "urn", "codice_redazionale", "data", "titolo",
        "articoli_modificati", "n_articoli", "tipo",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campi)
        w.writeheader()
        for rev in revisioni:
            row = {k: rev.get(k, "") for k in campi}
            if isinstance(row["articoli_modificati"], list):
                row["articoli_modificati"] = ", ".join(
                    str(a) for a in row["articoli_modificati"]
                )
            w.writerow(row)


def scrivi_revisioni(
    outdir: Path | None = None,
    *,
    collezione_dir: Path | None = None,
    collezioni: list[Path] | None = None,
) -> list[dict[str, Any]]:
    """Estrae e scrive il parquet revisioni (usato anche da `extract`)."""
    out = outdir or OUTDIR
    if collezione_dir is not None:
        corpus_dir = collezione_dir
    else:
        dirs = collezioni if collezioni is not None else collezioni_legislative()
        found = next((d for d in dirs if d.name == COLLEZIONE), None)
        if found is None:
            logger.warning("Collezione %s assente: revisioni non generate", COLLEZIONE)
            return []
        corpus_dir = found

    revisioni = estrai_revisioni(corpus_dir)
    if not revisioni:
        logger.warning("Nessuna revisione estratta da %s", corpus_dir)
        return []
    scrivi_parquet(revisioni, out / OUTPUT_FILENAME)
    return revisioni


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Estrae le leggi di revisione costituzionale dal corpus"
    )
    parser.add_argument("--corpus-dir", type=Path, default=None)
    parser.add_argument("--output-dir", "-o", type=Path, default=None)
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s [%(name)s] %(message)s")
    revisioni = scrivi_revisioni(args.output_dir, collezione_dir=args.corpus_dir)
    if not revisioni:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
