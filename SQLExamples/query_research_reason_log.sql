-- Query the research reason audit log.
-- Example: most recent 100 entries across all users.

SELECT
    timestamp,
    user_id,
    qe_view,
    patient_name,
    patient_mrn,
    reason,
    reason_type,
    session_id,
    source_ip
FROM pdr_inventory.research_reason_log
WHERE system_name = 'PDRDataQuality'
ORDER BY timestamp DESC
LIMIT 100
