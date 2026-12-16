-- mart_citazioni_costituzionali — proiezione consumer delle citazioni
-- all Costituzione (origine='costituzione').
--
-- Una riga per (atto, articolo citato): è il dato che serve a
-- costituzione-italiana (dashboard "Citazioni": KPI, top articoli, trend per
-- anno, per tipo di fonte; drill-down articolo con `contesto`) senza scaricare
-- il clean completo: qui ~200 KB.
--
-- `fonte_collezione` = prefisso del path della fonte; `contesto` = testo
-- attorno al riferimento. `peso` = numero di occorrenze della citazione nello
-- stesso atto (già deduplicato in `riferimenti`).

SELECT
    NULLIF(TRIM(CAST(fonte_source_path AS VARCHAR)), '') AS fonte_filename,
    NULLIF(TRIM(split_part(fonte_source_path, '/', 1)), '') AS fonte_collezione,
    TRY_CAST(fonte_anno AS INTEGER) AS fonte_anno,
    NULLIF(TRIM(CAST(fonte_tipo AS VARCHAR)), '') AS fonte_tipo,
    TRY_CAST(regexp_extract(bersaglio_id, 'art:([0-9]+)$', 1) AS INTEGER) AS articolo,
    NULLIF(TRIM(CAST(contesto AS VARCHAR)), '') AS contesto,
    TRY_CAST(peso AS BIGINT) AS peso
FROM clean_input
WHERE origine = 'costituzione'
  AND bersaglio_id IS NOT NULL
ORDER BY fonte_anno, articolo
