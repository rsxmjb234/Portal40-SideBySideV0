-- ADT volume by QE, AA, and facility — from the monthly ADT table in Athena.
-- Sums message_count across all months for each (qe, aa, facility) combination.
-- This replaces the old direct-CSV-download approach with a proper Athena query.

SELECT
    originating_qe   AS qe,
    assigning_authority,
    nys_permanent_facility_id AS facility_id,
    facility_name,
    CAST(SUM(CAST(message_count AS BIGINT)) AS BIGINT) AS adt_count
FROM pdr_inventory.adt_monthly
WHERE originating_qe IS NOT NULL
  AND originating_qe != ''
GROUP BY originating_qe, assigning_authority, nys_permanent_facility_id, facility_name
ORDER BY SUM(CAST(message_count AS BIGINT)) DESC
