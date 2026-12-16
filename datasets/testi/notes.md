# Note tecniche — testi

## Fonte

- Testo del corpus normativa, derivato `data/derived/testi.parquet` letto come
  `local_file`: è il body dei markdown già in `collezioni/` (zero fetch).
- Serve alla ricerca full-text dei consumer (`legal_search` cerca oggi solo nei
  titoli) e a `legal_text` senza GitHub raw.

## Struttura

- Clean: 22.402 righe, 3 colonne (`filename`, `urn`, `testo`; partizione 2026;
  copertura 1874-2026).
- Mart: `mart_testi_per_anno` (143 righe).

## Grano e chiave

- Clean: una riga per espressione (`filename`, stessa chiave di `normativa`),
  0 duplicati, 0 null.
- Mart: `mart_testi_per_anno` chiave `[anno]` (anno dal prefisso `YYYY` del
  filename).

## Qualità

- Nessun valore null nel clean; `testo` è non nullo per costruzione (WHERE nel
  clean).
- `chars_medi`/`chars_max`/`testi_vuoti` sono calcolati sulla lunghezza del
  body Markdown; `anno` è stringa nel mart.

## Cautele

- Il grano è il documento, non il singolo articolo/comma: per il testo
  strutturato serve il follow-up `articoli` (dal XML AKN).
- Il testo è quello pubblicato, non un consolidato con le modifiche.
- Per i join usare `filename` (come `normativa`); `urn` può ripetersi tra
  espressioni ORIGINALE/VIGENZA.
