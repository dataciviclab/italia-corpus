-- Contratto Relazioni per legal-graph (2026-12).
--
-- Unifica le relazioni di `riferimenti` (citation/abroga/cita_costituzione/
-- delega) e le relazioni AKN tipizzate non già presenti (`insertion` →
-- modifica, `substitution` → sostituisce, split/join/renumbering), con
-- provenienza esplicita:
--   * `rel_type` canonico; le sole `citation` di aggiornamento diventano
--     `aggiornamento` (#158), mentre `abroga`/`cita_costituzione`/`delega`
--     restano tali;
--   * `rel_type_fonte` (tipo AKN originale quando noto, altrimenti '');
--   * `in_nota` = citazione/testo in nota redazionale GU (`contesto` con
--     marcatori Note alle premesse / Note all'art / Nota al titolo / Note = /
--     «Si riporta…» / «Si vedano le note» / Avvertenza / Nota redazionale).
--     `grafo_riferimenti` prefissa l'intestazione della sezione di nota agli
--     archi che stanno in nota e non nel corpo: il marcatore può essere molto
--     più lontano della finestra di contesto (±120 char) (#115);
--   * `contesto` sempre esplicito: se assente per una riga AKN vale
--     `akn:ref:snippet-missing`, non stringa vuota (#109);
--   * `locator` (frammento grezzo) e `articolo` separati dal pair (#171).
-- Grado: una riga per (fonte, bersaglio, rel_type, origine, rel_type_fonte).
WITH akn_rif AS (
    -- Locator/articolo delle citation e repeal AKN: il clean `riferimenti`
    -- non li porta (li conserva `akn_relations`), quindi si agganciano qui
    -- per non perderli nel contratto (#171). Una riga per
    -- (fonte_urn, target_urn, rel_type) nello snapshot corrente.
    SELECT
        fonte_urn,
        target_urn,
        rel_type,
        MIN(NULLIF(articolo, '')) AS articolo,
        MIN(NULLIF(locator, '')) AS locator,
        MIN(NULLIF(detail, '')) AS detail
    FROM read_parquet('{support.akn_relations.clean}')
    WHERE rel_type IN ('citation', 'repeal')
    GROUP BY 1, 2, 3
),
rif AS (
    SELECT
        c.fonte_urn,
        COALESCE(NULLIF(c.bersaglio_urn, ''), '') AS bersaglio_urn,
        COALESCE(NULLIF(c.bersaglio_id, ''), '') AS bersaglio_id,
        COALESCE(NULLIF(c.bersaglio_celex, ''), '') AS bersaglio_celex,
        c.rel_type AS rel_type_originale,
        CASE
            WHEN c.rel_type = 'citation'
             AND regexp_matches(
                lower(COALESCE(c.contesto, '')),
                '(ha\s+disposto|convertito\s+con\s+modificazioni|(^|\s)aggiornamento\b)'
            ) THEN 'aggiornamento'
            ELSE c.rel_type
        END AS rel_type,
        CASE
            WHEN c.origine = 'akn' AND c.rel_type = 'abroga' THEN 'repeal'
            WHEN c.origine = 'akn' AND c.rel_type = 'citation' THEN 'citation'
            ELSE ''
        END AS rel_type_fonte,
        c.origine AS origine,
        c.peso AS peso,
        c.fonte_anno AS fonte_anno,
        c.fonte_anno_espressione AS fonte_anno_espressione,
        c.bersaglio_anno AS bersaglio_anno,
        COALESCE(c.dominio_bersaglio, '') AS dominio_bersaglio,
        COALESCE(c.esito, '') AS esito,
        CASE
            WHEN c.origine = 'akn' AND COALESCE(TRIM(c.contesto), '') = ''
                THEN 'akn:ref:snippet-missing'
            ELSE COALESCE(c.contesto, '')
        END AS contesto,
        COALESCE(NULLIF(c.articolo, ''), ar.articolo, '') AS articolo,
        COALESCE(ar.locator, '') AS locator,
        COALESCE(ar.detail, '') AS detail,
        c.clausola_lettura AS clausola_lettura,
        CASE
            WHEN regexp_matches(
                lower(COALESCE(c.contesto, '')),
                '(note\s+alle\s+premesse|not[ae]\s+[a-z]*e\s+premesse|not[ae]\s+[a-z]+\s+premesse|not[ae]\s+al\s+preambolo|not[ae]\s+alla\s+premessa|not[ae]\s+all[''’]?art|not[ae]\s+dell[''’]|not[ae]\s+l[''’]|not[ae]\s+art|not[ae]\s+al\s+titolo|not[ae]\s+titolo|not[ae]\s+agli\s+articoli|not[ae]\s+redazional|not[ae]\s+introduttiv|not[ae]\s+informativ|not[ae]\s+bene|not[ae]\s+unica\s+relativa|note\s*=|si\s+riporta|si\s+vedano\s+le\s+note|\bavvertenz[ae]\b)'
            ) THEN TRUE
            ELSE FALSE
        END AS in_nota
    FROM clean_input c
    LEFT JOIN akn_rif ar
      ON c.origine = 'akn'
     AND ar.fonte_urn = c.fonte_urn
     AND ar.target_urn = c.bersaglio_urn
     AND ar.rel_type = CASE c.rel_type WHEN 'citation' THEN 'citation' WHEN 'abroga' THEN 'repeal' END
    WHERE NULLIF(c.fonte_urn, '') IS NOT NULL
      AND (
          NULLIF(c.bersaglio_urn, '') IS NOT NULL
          OR NULLIF(c.bersaglio_id, '') IS NOT NULL
          OR NULLIF(c.bersaglio_celex, '') IS NOT NULL
      )
),
akn AS (
    SELECT
        a.fonte_urn,
        COALESCE(NULLIF(a.target_urn, ''), '') AS bersaglio_urn,
        '' AS bersaglio_id,
        '' AS bersaglio_celex,
        a.rel_type AS rel_type_originale,
        CASE a.rel_type
            WHEN 'insertion' THEN 'modifica'
            WHEN 'substitution' THEN 'sostituisce'
            ELSE a.rel_type
        END AS rel_type,
        a.rel_type AS rel_type_fonte,
        -- Normalizza il canale AKN: l'origin grezzo (activeModification, ...)
        -- non è un'origine del contratto LG; il tipo AKN resta in rel_type_fonte.
        'akn' AS origine,
        1::BIGINT AS peso,
        NULL::INTEGER AS fonte_anno,
        NULL::INTEGER AS fonte_anno_espressione,
        NULL::INTEGER AS bersaglio_anno,
        '' AS dominio_bersaglio,
        '' AS esito,
        COALESCE(NULLIF(TRIM(a.contesto), ''), 'akn:ref:snippet-missing') AS contesto,
        COALESCE(a.articolo, '') AS articolo,
        COALESCE(a.locator, '') AS locator,
        COALESCE(a.detail, '') AS detail,
        NULL::BOOLEAN AS clausola_lettura,
        CASE
            WHEN regexp_matches(
                lower(COALESCE(a.contesto, '')),
                '(note\s+alle\s+premesse|not[ae]\s+[a-z]*e\s+premesse|not[ae]\s+[a-z]+\s+premesse|not[ae]\s+al\s+preambolo|not[ae]\s+alla\s+premessa|not[ae]\s+all[''’]?art|not[ae]\s+dell[''’]|not[ae]\s+l[''’]|not[ae]\s+art|not[ae]\s+al\s+titolo|not[ae]\s+titolo|not[ae]\s+agli\s+articoli|not[ae]\s+redazional|not[ae]\s+introduttiv|not[ae]\s+informativ|not[ae]\s+bene|not[ae]\s+unica\s+relativa|note\s*=|si\s+riporta|si\s+vedano\s+le\s+note|\bavvertenz[ae]\b)'
            ) THEN TRUE
            ELSE FALSE
        END AS in_nota
    FROM read_parquet('{support.akn_relations.clean}') a
    WHERE NULLIF(a.fonte_urn, '') IS NOT NULL
      AND NULLIF(a.target_urn, '') IS NOT NULL
      AND a.rel_type IN ('insertion', 'substitution', 'split', 'join', 'renumbering')
),
unite AS (
    SELECT * FROM rif
    UNION ALL
    SELECT * FROM akn
)
SELECT
    fonte_urn,
    bersaglio_urn,
    bersaglio_id,
    bersaglio_celex,
    CASE
        WHEN bersaglio_celex <> '' THEN 'celex:' || bersaglio_celex
        WHEN bersaglio_id <> '' THEN bersaglio_id
        ELSE bersaglio_urn
    END AS target_id,
    rel_type,
    rel_type_fonte,
    origine,
    MAX(peso) AS peso,
    MAX(fonte_anno) AS fonte_anno,
    MAX(fonte_anno_espressione) AS fonte_anno_espressione,
    MAX(bersaglio_anno) AS bersaglio_anno,
    MIN(dominio_bersaglio) AS dominio_bersaglio,
    MIN(esito) AS esito,
    MIN(contesto) AS contesto,
    MIN(articolo) AS articolo,
    MIN(locator) AS locator,
    MIN(detail) AS detail,
    BOOL_OR(clausola_lettura) AS clausola_lettura,
    BOOL_OR(in_nota) AS in_nota
FROM unite
GROUP BY 1, 2, 3, 4, 6, 7, 8
ORDER BY fonte_urn, rel_type, target_id
