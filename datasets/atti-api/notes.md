# Note tecniche — atti_api

## Fonte

- Atti fetchati singolarmente via API Normattiva (`dettaglio-atto-urn`), fuori
  dalle collezioni ZIP; derivato `data/derived/atti_api.parquet` letto come
  `local_file`.
- Contratto atto-level: metadati, vigenza e materia. Il testo NON è nel
  contratto: l'endpoint restituisce un solo articolo e resta nel raw.

## Struttura

- Clean: 171 righe, 16 colonne (partizione 2026; copertura 1865-2026).
- Mart: `mart_atti_api_materia` (33 righe).

## Grano e chiave

- Clean: una riga per atto fetchato, chiave `[urn]` (0 duplicati, 0 null).
- Mart: `mart_atti_api_materia` chiave `[materia, stato]`.

## Qualità

- Null: `vigenza_inizio` 6 righe, `vigenza_fine` 171 (nessun atto ha una
  fine vigenza valorizzata in questo snapshot); le altre colonne 0.
- `materia` è normalizzata con fallback `'altro'`; `stato` è valorizzato su
  tutte le righe.
- `numero`/`anno`/`anno_gu` sono cast a BIGINT/INTEGER; `fetched_at` timestamp.

## Cautele

- Dataset di supporto per `mart_lg_atti` di `normativa`: gli atti
  `atti_api` entrano nel mart consumer LG con `in_corpus = false` e
  `origine_fonte = 'atti_api'` (171 righe nello snapshot locale).
- Non contiene testo né articoli: per il full-text usare `testi`.
