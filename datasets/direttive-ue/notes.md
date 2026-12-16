# Note tecniche — direttive_ue

## Fonte

- Direttive UE citate dalle leggi italiane, risolte su CELLAR (identità CELEX
  + metadati minimi) e misure nazionali italiane per il ritardo di recepimento.
  Derivato `data/derived/direttive_ue.parquet`, letto come `local_file`.
- Una riga per direttiva (`celex`); le due grafie URN di Normattiva
  (`direttivaue` / `direttiva.ue`) collassano in `urn_varianti` separate da `|`.
- Nessun testo: il link resta su EUR-Lex (`eurlex_url`/`eli_url`).

## Struttura

- Clean: 2.672 righe, 22 colonne (partizione 2026; `time_coverage` 1958-2026).
- Mart: `mart_direttive_per_anno` (64 righe), `mart_lg_direttive` (2.343 righe
  verificate sul SQL locale; solo direttive `risolto`).

## Grano e chiave

- Clean: una riga per direttiva, chiave `[celex]` (0 duplicati, 0 null).
- Mart: `mart_direttive_per_anno` chiave `[anno, stato]`;
  `mart_lg_direttive` chiave `[celex]`.

## Qualità

- Null: `motivo` 2.343, `work_uri`/`titolo*`/`data`/`in_vigore`/`eli_url`
  329, `scadenze`/`scadenza_recepimento` 647, `prima_notifica_ita` 840,
  `prima_misura_ita_data`/`misura_ita_titolo` 853,
  `ritardo_recepimento_giorni` 1.032.
- `stato` è `risolto` o `non_risolto`; i conteggi e i ritardi sono cast
  `TRY_CAST`/`CAST`.
- `ritardo_plausibile` esclude i ritardi > 3 anni (spesso manca la prima misura
  nell'elenco NIM di Cellar).

## Cautele

- `mart_direttive_per_anno` usa l'anno dell'atto (`data`, 1962-2025), non il
  prefisso CELEX: gli URN non risolti includono citazioni con anni impossibili
  (1921-1957, 2027) che vanno esclusi dal mart.
- `mart_lg_direttive` espone solo `stato = 'risolto'`: `celex`, `titolo`,
  `data`, `in_vigore` e `stato` normalizzato (`vigente`/`abrogato`/NULL).
- Per il ritardo usare solo `ritardo_plausibile = true`.
