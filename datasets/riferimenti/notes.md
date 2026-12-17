# Note tecniche — riferimenti

## Fonte

- Grafo riferimenti del corpus normativa: archi fonte→bersaglio da regex sul
  markdown, citazioni AKN, abrogazioni regex e citazioni costituzionali.
- Derivato `data/derived/riferimenti.parquet` letto come `local_file`.
- Support: `akn_relations` per `mart_lg_relazioni`:
  - relazioni AKN tipizzate (`insertion`/`substitution`/`split`/`join`/
    `renumbering`), e
  - `articolo`/`locator`/`detail` delle `citation`/`repeal` AKN (il clean
    `riferimenti` non li espone: senza questo join andrebbero persi).

## Struttura

- Clean: 400.410 righe, 27 colonne (partizione 2026; copertura 1874-2026).
- Mart: 8 tabelle — `mart_riferimenti_urn` (288.848), `mart_debt_legale` (4),
  `mart_citazioni_per_origine` (2), `mart_top_bersagli` (200),
  `mart_citazioni_costituzionali` (10.076), `mart_frontiera` (6),
  `mart_frontiera_epoca` (61), `mart_lg_relazioni` (402.538).

## Grano e chiave

- Clean: un arco = una citazione rilevata (regex ∪ AKN), chiave
  `[fonte_source_path, bersaglio_source_path, origine, rel_type]`
  (0 duplicati). Il basename da solo non è univoco tra collezioni: usare i
  `*_source_path` per join stabili.
- Mart:
  - `mart_riferimenti_urn` `[fonte_urn, bersaglio_urn, rel_type]`;
  - `mart_debt_legale` `[fonte_stato, bersaglio_stato, origine]`;
  - `mart_citazioni_per_origine` `[origine]`;
  - `mart_top_bersagli` `[bersaglio_source_path]`;
  - `mart_citazioni_costituzionali` `[fonte_filename, articolo]`: espone
    `fonte_collezione` (prefisso del path) e `contesto` come contratto del
    compose `citazioni-legislative` di `costituzione-italiana`;
  - `mart_frontiera` `[dominio_bersaglio, esito]`;
  - `mart_frontiera_epoca` `[decennio_bersaglio, esito]`;
  - `mart_lg_relazioni` `[fonte_urn, bersaglio_urn, bersaglio_id,
    bersaglio_celex, rel_type, rel_type_fonte, origine]`.

## Qualità

- Null nel clean: `bersaglio_celex` 376.666, `bersaglio_id` 390.810,
  `bersaglio_stato` 198.189, `fonte_materia`/`bersaglio_materia` 400.870,
  `dominio_bersaglio` 10.060, `articolo` 399.349, `clausola_lettura` 71.027.
- Clean `rel_type`: `citation`, `abroga`, `cita_costituzione`, `delega`;
  `origine`: `regex`, `akn`, `costituzione`, `preambolo` (le deleghe da
  preambolo). Nel mart `mart_lg_relazioni` compaiono anche `aggiornamento`
  (solo per `citation`), `modifica`, `sostituisce`, `split`, `join`,
  `renumbering`; le relazioni AKN tipizzate hanno `origine='akn'` e il tipo AKN
  originale in `rel_type_fonte` (`insertion`, `substitution`, ...).
- `bersaglio_urn` vuota (stringa) per link non risolti e per bersagli non-atto
  (es. articolo costituzionale con `bersaglio_id` = `costituzione:art:N`):
  usare `NULLIF(bersaglio_urn, '')`; `risolto` è la verità sulla presenza nel
  corpus, `esito` la raffina.
- `clausola_lettura`: TRUE per rinvii di sola lettura, FALSE per citazioni,
  NULL per archi AKN senza contesto (non classificabili).
- Nei clean locali `fonte_materia`/`bersaglio_materia` sono NULL su tutte le
  righe (denorm non popolata in questo snapshot).

## Cautele

- I riferimenti derivano dai link Akoma Ntoso/regex: su titoli generici possono
  puntare all'atto sbagliato, non sono rinvii verificati.
- `mart_lg_relazioni` unifica `riferimenti` e `akn_relations`: le righe
  `aggiornamento` non sono più citazioni; `contesto` assente per AKN diventa
  `akn:ref:snippet-missing`; `in_nota` marca solo i marcatori di nota
  redazionale GU (`Note alle premesse`, `Note all'art`, `Nota al titolo`,
  `Note =`, `Si riporta`, `Si vedano le note`, `Avvertenza`, `Nota
  redazionale`), non il testo ordinario che contiene la parola «note».
- `grafo_riferimenti` riconosce le sezioni di nota in modo strutturale
  (intestazione nota → prossimo titolo markdown) e prefissa l'intestazione al
  `contesto` dei link che stanno solo in nota (anche per le citation AKN,
  tramite il pairing con il markdown): il marcatore resta visibile anche
  quando è più lontano della finestra ±120 caratteri (#115). Un link che
  compare anche nel corpo non viene prefissato: il pairing AKN considera tutti
  i link markdown (inclusi `.md` nella stessa cartella e URL Normattiva), non
  solo `../`, e a parità usa il contesto del corpo.
- Il `peso` (weight) di una riga regex conta **tutte** le occorrenze del link
  nell'atto, anche quelle in nota quando la coppia è mista corpo+nota: la
  precedenza al corpo vale per `in_nota` e `contesto`, non ricalcola il peso.
  Gli archi AKN hanno peso 1. Gli atti distinti non cambiano; per le coppie
  miste Σweight include anche occorrenze in nota (un peso body-only è un
  eventuale follow-up).
- La guardia temporale dei consumer deve usare `fonte_anno_espressione` (anno
  dell'espressione consolidata), non `fonte_anno` di emanazione.
- `mart_top_bersagli` limita a 200 righe (soglia >= 20 citazioni); non è
  l'elenco completo dei bersagli.
- `akn_rif` aggancia `akn_relations` sulle chiavi `(fonte_urn, target_urn,
  rel_type)` (univoche); 6.371 righe AKN del clean `riferimenti` non trovano
  match nello snapshot (6.057 `citation`, 314 `abroga`) e restano senza
  `articolo`/`locator`/`detail`. I locator AKN nel mart sono 65.231 su
  `abroga` e 103.388 su `citation`+`aggiornamento` (102.229 + 1.159).
