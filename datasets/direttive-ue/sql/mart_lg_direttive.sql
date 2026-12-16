-- Contratto Direttive UE per legal-graph (2026-12): solo le direttive
-- risolte, identità CELEX + attributi minimi per i nodi `ue`.
SELECT
    celex,
    titolo,
    data,
    in_vigore,
    CASE
        WHEN in_vigore THEN 'vigente'
        WHEN in_vigore = FALSE THEN 'abrogato'
        ELSE NULL
    END AS stato
FROM clean_input
WHERE stato = 'risolto'
  AND NULLIF(celex, '') IS NOT NULL
ORDER BY celex
