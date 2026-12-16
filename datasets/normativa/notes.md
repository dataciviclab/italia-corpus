# Note tecniche — normativa

## Fonte

- Corpus normativa Italia (Normattiva → AKN/MD): derivato
  `data/derived/normativa.parquet` letto come `local_file`, una riga per file
  atto del corpus. Include stato di vigenza ufficiale, materia, qualità del
  grafo, sunsetting e metadati AKN (EIV).
- Support: `atti_api` (leggi fuori collezione con vigenza reale), usato dal
  mart consumer `mart_lg_atti`.

## Struttura

- Clean: 22.012 righe, 42 colonne (partizione 2026; copertura 1874-2026).
- Mart: `mart_atti_per_tipo` (25), `mart_materia_stato` (73),
  `mart_candidati_sunsetting` (25), `mart_lg_atti` (20.942 righe verificate sul
  SQL locale: 20.771 corpus + 171 `atti_api`).

## Grano e chiave

- Clean: una riga per espressione/file atto, chiave `[filename]` (0 duplicati).
  `urn` può ripetersi per le espressioni ORIGINALE/VIGENZA dello stesso atto:
  `is_current` marca l'espressione corrente (una sola per `urn`), `versione`
  (`ORIGINALE|VIGENZA`) e `snapshot_data` dicono quale.
- `atto_id` = `urn` se presente, altrimenti `file:<filename>`.
- Mart: `mart_atti_per_tipo` `[tipo, stato]`; `mart_materia_stato`
  `[materia, stato]`; `mart_candidati_sunsetting` `[materia]`;
  `mart_lg_atti` `[urn]` (0 duplicati).

## Qualità

- Null nel clean: `celex` 20.985, `ritardo` 20.996, `snapshot_data` 9.969,
  `anni_senza_citazioni` 15.752, `ingresso_in_vigore` 11.491,
  `articoli_cost` 18.315, `abrogato_da` 20.282.
- `stato` è il tombstone formale Normattiva (non vigenza live); `vigente` è
  derivato per compatibilità MCP; `vigenza_fonte` = `normattiva` (lista
  ufficiale abrogati), `non_coperto` (nota whole-act) o `esclusione`.
- `n_citazioni` e `duplicato` sono atto-level: `n_citazioni` sta sulla riga
  corrente, le altre hanno 0; `duplicato` è 0 salvo più espressioni correnti
  per lo stesso atto (oggi 0).
- `qualita_score`, `sunsetting_score`, `eta_anni`, `anni_senza_citazioni` sono
  segnali di utilità/qualità, non policy giuridica.

## Cautele

- `stato` è un metadato ufficiale atto-level (lista classe 3), non va derivato
  dal testo; `mart_lg_atti` seleziona solo `is_current` con URN non vuota e fa
  precedere il corpus ad `atti_api` sullo stesso URN.
- `akn_*` e `ingresso_in_vigore` sono presenti sul corpus pieno; l'EIV AKN non è
  vigenza live.
- `mart_lg_atti` include l'intero contratto atto-level (31 colonne, incluso
  `in_corpus`, `origine_fonte` e i metadati `collezione`/`lunghezza_caratteri`/
  `lunghezza_parole` richiesti da legal-graph per `legal_text` e ricerca).
