# Note tecniche — revisioni_costituzionali

## Fonte

- Collezione `Leggi costituzionali` del corpus `italia-corpus` (Normattiva).
- Raw derivato: `data/derived/revisioni_costituzionali.parquet`, generato da
  `lab_tools.revisioni_costituzionali` (invocato anche da
  `python -m lab_tools.extract`, compreso `--testi-only` del publish).
- `articoli_modificati` viene estratto prima dal titolo (pattern espliciti:
  `Modifica all'articolo N`, `Modificazioni agli articoli …`, `Revisione
  dell'articolo N`, `titolo V`), poi dal corpo nei blocchi `## Art. N.` con
  keyword di modifica (escluse le sezioni NOTE). I link sono quelli a
  `#art_N` della Costituzione.

## Struttura

- Clean: una riga per legge costituzionale (50 righe, 7 colonne).
- Mart: `mart_revisioni_costituzionali` (50 righe, stesse 7 colonne), letto
  dal compose `revisioni` di `costituzione-italiana` via support external.

## Grano e chiave

- Clean e mart: chiave `[urn]` (0 duplicati).

## Qualità

- `tipo` distingue `modifica_costituzione`, `statuto_speciale` e
  `altra_legge_costituzionale`; `articoli_modificati` è popolato solo per
  `modifica_costituzione`; `n_articoli` è la lunghezza della lista.
- Snapshot di riferimento: 50 leggi (20 modifiche costituzionali, 17 statuti
  speciali, 13 altre leggi costituzionali), incluse 3 leggi del 1947.

## Cautele

- `time_coverage` dichiara 1947-2026, coerente con lo snapshot: include 3
  leggi del 1947 (pre-costituzionali classificate come leggi costituzionali)
  e 2 leggi del 2026.
- L'estrazione segue i pattern del titolo e il fallback sul corpo: leggi con
  intestazioni diverse da `## Art. N.` (es. `## Articolo unico`) possono non
  essere classificate come modifiche costituzionali.
- Questo dataset è il proprietario canonico dello slug
  `revisioni_costituzionali`; il compose derivato `revisioni` di
  `costituzione-italiana` lo legge via support external e aggiunge
  `mart_revisioni_per_articolo`. Le proposte DDL e il join con le revisioni
  vivono in `compose/iter-costituzionale` di `costituzione-italiana`.
