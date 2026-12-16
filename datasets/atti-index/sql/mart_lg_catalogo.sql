-- Contratto Catalogo per legal-graph (2026-12): una riga per URN di catalogo
-- fuori corpus (identità per i nodi `catalogo`, nessun testo/qualità).
-- Se il catalogo ha più righe sullo stesso URN (341 gruppi nello snapshot),
-- vince la pubblicazione più recente (`data_gu DESC`); a parità si ordina in
-- modo totale su codice_redazionale, titolo/descrizione, anno, numero, classe,
-- materia. La scelta è deterministica e vale anche per i conflitti di stato.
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
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY urn
    ORDER BY
        data_gu DESC NULLS LAST,
        codice_redazionale ASC NULLS LAST,
        COALESCE(NULLIF(titolo, ''), descrizione) ASC NULLS LAST,
        anno ASC NULLS LAST,
        numero ASC NULLS LAST,
        classe ASC NULLS LAST,
        materia ASC NULLS LAST
) = 1
ORDER BY urn
