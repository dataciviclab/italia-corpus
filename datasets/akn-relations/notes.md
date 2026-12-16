# Note tecniche — akn_relations

## Fonte

- Derivato AKN del corpus Normattiva (`data/derived/akn_relations.parquet`),
  letto come `local_file`; nessuna richiesta di rete nel run toolkit.
- Espone le relazioni estratte dall'XML: `citation`, `insertion`, `repeal`,
  `substitution`, `eventRef`, `passiveRef`, `split`/`join`/`renumbering`.

## Struttura

- Clean: 380.876 righe, 10 colonne (partizione 2026; copertura 1874-2026).
- Mart: `mart_relazioni_per_tipo` (10 righe), `mart_modifiche_tipizzate` (5 righe).

## Grano e chiave

- Clean: una riga per relazione, chiave sintetica `[edge_id]` =
  `md5(fonte_urn | target_urn | rel_type | origin | detail)` (0 duplicati).
- Mart: `mart_relazioni_per_tipo` chiave `[rel_type, origin]`;
  `mart_modifiche_tipizzate` chiave `[rel_type]`.

## Qualità

- Null: `target_urn` 20.773, `locator` 189.851, `articolo` 192.272,
  `contesto` 156.878; le altre colonne 0.
- `contesto` è il paragrafo attorno al `<ref>` (troncato 240 char); è NULL
  anche sugli archi di parquet precedenti al 2026-10-30.
- `locator` contiene il frammento grezzo dell'href; `articolo` la forma
  normalizzata `art_N` / `art_N-comM` (NULL se non è un articolo).

## Cautele

- `akn_relations` è anche support di `riferimenti` per `mart_lg_relazioni`:
  solo `insertion`/`substitution`/`split`/`join`/`renumbering` entrano nel mart
  consumer LG, con `rel_type_fonte` esplicito.
- `detail` ed `origin` sono attributi AKN: non confrontarli con i `rel_type`
  canonici del mart LG senza normalizzazione.
- I conteggi per tipo variano con il parco collezioni riprocessate.
