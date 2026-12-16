-- CLEAN: leggi costituzionali dalla collezione `Leggi costituzionali`
--
-- Raw = revisioni_costituzionali.parquet (estratto da
-- `lab_tools.revisioni_costituzionali`): una riga per legge.

SELECT
    normalize_string(urn) AS urn,
    normalize_string(codice_redazionale) AS codice_redazionale,
    TRY_CAST(data AS DATE) AS data,
    normalize_string(titolo) AS titolo,
    COALESCE(TRY_CAST(articoli_modificati AS BIGINT[]), []) AS articoli_modificati,
    CAST(n_articoli AS INTEGER) AS n_articoli,
    normalize_string(tipo) AS tipo
FROM raw_input
