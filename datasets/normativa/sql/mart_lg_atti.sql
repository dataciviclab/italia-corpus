-- Contratto Atti per legal-graph (2026-12): una riga per URN canonico
-- corrente del corpus + atti_api (atti fuori collezione con vigenza reale).
-- Sostituisce, per il consumer grafo, la lettura di `normativa`, `atti_api`
-- e `akn_act_meta` (EIV/metadati AKN sono già nel clean `normativa`).
WITH norm AS (
    SELECT
        urn,
        tipo,
        data,
        numero,
        oggetto AS titolo,
        celex,
        collezione,
        anno_atto,
        codice_redazionale,
        stato,
        vigenza_fonte,
        materia,
        lunghezza_caratteri,
        lunghezza_parole,
        qualita_score,
        sunsetting_score,
        eta_anni,
        anni_senza_citazioni,
        ingresso_in_vigore,
        filename,
        n_citazioni,
        orfano,
        akn_n_refs,
        akn_n_active_mods,
        akn_n_passive_ref,
        akn_n_repeal_events,
        abrogato_da,
        n_abrogazioni,
        TRUE AS in_corpus,
        'corpus' AS origine_fonte,
        NULL::DATE AS vigenza_fine
    FROM clean_input
    WHERE is_current
      AND NULLIF(urn, '') IS NOT NULL
),
api AS (
    SELECT
        urn,
        COALESCE(NULLIF(tipo_descrizione, ''), 'LEGGE') AS tipo,
        vigenza_inizio AS data,
        CAST(numero AS VARCHAR) AS numero,
        titolo,
        CAST(NULL AS VARCHAR) AS celex,
        CAST(NULL AS VARCHAR) AS collezione,
        anno AS anno_atto,
        CAST(NULL AS VARCHAR) AS codice_redazionale,
        stato,
        'atti_api' AS vigenza_fonte,
        NULLIF(materia, '') AS materia,
        NULL::BIGINT AS lunghezza_caratteri,
        NULL::BIGINT AS lunghezza_parole,
        NULL::BIGINT AS qualita_score,
        NULL::BIGINT AS sunsetting_score,
        NULL::BIGINT AS eta_anni,
        NULL::BIGINT AS anni_senza_citazioni,
        vigenza_inizio AS ingresso_in_vigore,
        CAST(NULL AS VARCHAR) AS filename,
        NULL::BIGINT AS n_citazioni,
        NULL::BOOLEAN AS orfano,
        NULL::BIGINT AS akn_n_refs,
        NULL::BIGINT AS akn_n_active_mods,
        NULL::BIGINT AS akn_n_passive_ref,
        NULL::BIGINT AS akn_n_repeal_events,
        CAST(NULL AS VARCHAR) AS abrogato_da,
        NULL::BIGINT AS n_abrogazioni,
        FALSE AS in_corpus,
        'atti_api' AS origine_fonte,
        vigenza_fine
    FROM read_parquet('{support.atti_api.clean}')
    WHERE NULLIF(urn, '') IS NOT NULL
),
uniti AS (
    SELECT *, 1 AS _ord FROM norm
    UNION ALL
    SELECT *, 2 AS _ord FROM api
)
SELECT * EXCLUDE (_ord)
FROM uniti
QUALIFY ROW_NUMBER() OVER (PARTITION BY urn ORDER BY _ord) = 1
ORDER BY urn
