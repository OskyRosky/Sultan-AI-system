-- The way back of indicators.sql. It takes away that function and nothing else: prices.sql, its roles and its permissions stay as they are.
BEGIN;
DROP FUNCTION IF EXISTS web.price_indicators(TEXT, TEXT, TIMESTAMPTZ, INTEGER);
COMMIT;
