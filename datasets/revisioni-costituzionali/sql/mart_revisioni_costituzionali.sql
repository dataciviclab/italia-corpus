-- MART: contratto consumer per costituzione-italiana (compose `revisioni`)
--
-- Una riga per legge costituzionale, stessa forma del clean ma pubblicata
-- sul layer mart per i consumer cross-repo.

SELECT
    urn,
    codice_redazionale,
    data,
    titolo,
    articoli_modificati,
    n_articoli,
    tipo
FROM clean_input
ORDER BY data, urn
