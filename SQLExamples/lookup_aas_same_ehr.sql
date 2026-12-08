-- Source equivalences — same EHR issuing MRNs under different AA names.
-- Used to enrich the hospital lookup with alias AAs so we find data
-- under both primary and secondary source names.
SELECT
    qe_name_a,
    source_a,
    qe_name_b,
    source_b,
    CAST(shared_keys AS INTEGER) AS shared_keys,
    CAST(pct_a AS DOUBLE) AS pct_a
FROM pdr_inventory.lookup_aas_same_ehr
ORDER BY CAST(shared_keys AS INTEGER) DESC
