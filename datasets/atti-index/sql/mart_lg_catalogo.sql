-- Contratto Catalogo per legal-graph (2026-12): una riga per URN di catalogo
-- fuori corpus (identità per i nodi `catalogo`, nessun testo/qualità).
SELECT
    urn,
    denominazione AS tipo,
    numero,
    COALESCE(NULLIF(titolo, ''), descrizione) AS titolo,
    anno,
    codice_redazionale,
    data_gu,
    CASE
        WHEN CAST(classe AS VARCHAR) IN ('1', '2') THEN 'vigente'
        ELSE 'abrogato'
    END AS stato,
    NULLIF(materia, '') AS materia
FROM clean_input
WHERE NULLIF(urn, '') IS NOT NULL
  AND NOT in_corpus
QUALIFY ROW_NUMBER() OVER (PARTITION BY urn ORDER BY data_gu) = 1
ORDER BY urn
