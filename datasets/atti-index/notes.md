# Note tecniche — atti_index

## Fonte

- Catalogo ufficiale Normattiva (`data/derived/atti_index.parquet`), letto
  come `local_file`; una riga per atto del catalogo (~205k).
- Identità: `codice_redazionale` + `data_gu`; `stato` dalla classe ufficiale
  (3 = lista abrogati); `in_corpus` dice se l'atto è nel corpus MD; `urn` è
  quella del corpus o quella appresa (`urn_fonte = corpus|appresa`).
- `materia` è il classificatore tematico del corpus, usato anche dai nodi
  catalogo di legal-graph. Metadati, nessun testo.

## Struttura

- Clean: 205.124 righe, 20 colonne (partizione 2026; copertura 1861-2026).
- Mart: `mart_catalogo_copertura` (1.678 righe), `mart_lg_catalogo` (178.738 righe).

## Grano e chiave

- Clean: una riga per atto del catalogo, chiave
  `[codice_redazionale, data_gu]` (0 duplicati): il codice redazionale è
  riciclato tra anni/atti diversi.
- Mart: `mart_catalogo_copertura` chiave `[anno, denominazione, classe]`;
  `mart_lg_catalogo` chiave `[urn]` (solo atti fuori corpus con URN).

## Qualità

- Null nel clean: `data_emanazione` 1, `corpus_urn`/`corpus_filename`
  184.320, `tipo_slug` 4.178, `emittente` 7.127, `urn`/`urn_fonte` 5.227.
- `urn` NULL quando l'identità non è determinabile: nessuna URN inventata.
- `classe` e `stato` sono dalla fonte; `in_corpus` è booleano.

## Cautele

- `mart_catalogo_copertura` è il denominatore onesto della copertura: non
  stimare il catalogo da `normativa`; `copertura_pct` = atti nel corpus / atti
  del catalogo.
- `mart_lg_catalogo` espone solo gli atti con `urn` e `NOT in_corpus`, con
  `stato` derivato da `classe` (1/2 → vigente, altrimenti abrogato).
- Il catalogo contiene URN ripetuti (341 gruppi nello snapshot locale): il
  mart tiene una riga per URN e sceglie in modo deterministico la pubblicazione
  più recente (`data_gu DESC`), poi `codice_redazionale`, titolo/descrizione,
  anno, numero, classe, materia. Anche i conflitti di `classe` (quindi di
  `stato`) seguono questa regola.
- Un URN nel catalogo non implica testo nel corpus: la copertura è parziale.
