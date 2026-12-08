-- ADT volume by QE, AA, and facility — latest full month from the adt_monthly table.
-- Uses the second-most-recent month (the latest that is likely complete).
-- Scales to 10-day equivalent in the report builder, not here.

WITH latest_full AS (
    SELECT MAX(message_month) AS month
    FROM pdr_inventory.adt_monthly
    WHERE message_month < (SELECT MAX(message_month) FROM pdr_inventory.adt_monthly)
)
SELECT
    originating_qe   AS qe,
    assigning_authority,
    nys_permanent_facility_id AS facility_id,
    facility_name,
    CAST(SUM(CAST(message_count AS BIGINT)) AS BIGINT) AS adt_count,
    (SELECT month FROM latest_full) AS adt_month
FROM pdr_inventory.adt_monthly
WHERE message_month = (SELECT month FROM latest_full)
  AND originating_qe IS NOT NULL
  AND originating_qe != ''
GROUP BY originating_qe, assigning_authority, nys_permanent_facility_id, facility_name
ORDER BY SUM(CAST(message_count AS BIGINT)) DESC
