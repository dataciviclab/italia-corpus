# Note tecniche — akn_act_meta

## Fonte

- Derivato AKN del corpus Normattiva (`data/derived/akn_act_meta.parquet`),
  letto come `local_file`; nessuna richiesta di rete nel run toolkit.
- Estrae i metadati per atto dall'XML Akoma Ntoso processato: EIV da
  `authorialNote`, ELI, conteggi `ref`/eventi/modifiche AKN (`n_refs`,
  `n_event_ref`, `n_repeal_events`, `n_active_mods`, `n_passive_ref`) e
  `has_workflow`.

## Struttura

- Clean: 20.783 righe, 16 colonne (partizione 2026; copertura 1874-2026).
- Mart: `mart_eiv_per_decennio` (99 righe), `mart_modifiche_anno` (143 righe).

## Grano e chiave

- Clean: una riga per atto/AKN processato, chiave `[fonte_file]`
  (0 duplicati, 0 null).
- Mart: `mart_eiv_per_decennio` chiave `[decennio]`;
  `mart_modifiche_anno` chiave `[anno_atto]` (anno ricavato dal prefisso
  `YYYY-MM-DD_` del `fonte_file`).

## Qualità

- `eiv_raw`/`eiv` null in 10.855 righe su 20.783: l'EIV arriva solo dagli atti
  con `authorialNote` AKN, quindi la copertura è parziale.
- `eiv` è tipizzato `DATE`; `eli_date_document` e i conteggi sono `TRY_CAST`.
- `has_workflow` è booleano; nessun altro null sul clean.

## Cautele

- EIV non è vigenza live: è la data di entrata in vigore dichiarata nell'AKN.
- `mart_eiv_per_decennio` conta solo le righe con `eiv` valorizzata; decade è
  `(anno EIV // 10) * 10`.
- `akn_act_meta` è anche sorgente dei metadati AKN già integrati nel clean
  `normativa` (`akn_*`, `ingresso_in_vigore`); non usarlo per duplicare join.
