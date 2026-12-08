-- Hospital AA lookup — from the Athena table (source of truth in S3).
-- Returns all current (end_date is empty) AA mappings per hospital/data type.
SELECT
    qe,
    hospital_name,
    nys_facility_id,
    data_type,
    assigning_authority,
    start_date,
    end_date
FROM pdr_inventory.lookup_aa_by_data_type
WHERE end_date IS NULL OR TRIM(end_date) = ''
ORDER BY qe, hospital_name, nys_facility_id, data_type
