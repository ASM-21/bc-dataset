-- Plain SQL (DuckDB or SQLite after importing the CSV as a table named unit_form_stats).
-- The five unit forms with the most hit points at level 1 in the en sample.
SELECT unit_id, form, hp
FROM unit_form_stats
ORDER BY hp DESC, unit_id, form
LIMIT 5;
