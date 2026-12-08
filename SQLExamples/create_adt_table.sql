-- Create Athena table over monthly ADT CSVs in s3://pdr-nyec-local/LookupADTData/monthly/
-- Run once to set up the table. Add new monthly files to the same S3 prefix and they're
-- automatically included in queries (no partition repair needed — not partitioned).

CREATE EXTERNAL TABLE IF NOT EXISTS pdr_inventory.adt_monthly (
    message_month    STRING,
    originating_qe   STRING,
    nys_permanent_facility_id STRING,
    facility_name    STRING,
    assigning_authority STRING,
    message_count    BIGINT
)
ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.OpenCSVSerde'
WITH SERDEPROPERTIES (
    'separatorChar' = ',',
    'quoteChar'     = '"',
    'escapeChar'    = '\\'
)
STORED AS TEXTFILE
LOCATION 's3://pdr-nyec-local/LookupADTData/monthly/'
TBLPROPERTIES ('skip.header.line.count'='1');
