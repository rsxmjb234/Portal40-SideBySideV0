-- Create Athena table over the research reason NDJSON log in S3.
-- Run once to set up the table. New daily files are picked up automatically.
-- Partitioned by date path (YYYY/MM/DD) for efficient querying.

CREATE EXTERNAL TABLE IF NOT EXISTS pdr_inventory.research_reason_log (
    system_name     STRING,
    user_id         STRING,
    session_id      STRING,
    timestamp       STRING,
    date            STRING,
    time            STRING,
    qe_view         STRING,
    patient_name    STRING,
    patient_dob     STRING,
    patient_mrn     STRING,
    patient_qe      STRING,
    patient_source  STRING,
    patient_index   STRING,
    reason          STRING,
    reason_type     STRING,
    page_url        STRING,
    user_agent      STRING,
    source_ip       STRING
)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
WITH SERDEPROPERTIES ('ignore.malformed.json' = 'true')
STORED AS TEXTFILE
LOCATION 's3://pdr-portal-validations-304507007699/ResearchReasonLog/'
TBLPROPERTIES ('classification'='json');
