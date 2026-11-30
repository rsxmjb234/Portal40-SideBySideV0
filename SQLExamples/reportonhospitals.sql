/*
Expected cost/run: ~$0.60 (single snapshot partition, ~47 GB)
Expected runtime: ~1-2 minutes

Goal:
- Count CCD, TRN, and LAB documents per (QE, assigning authority) for the
  last 10 complete days. build_reports.py handles the hospital-to-AA mapping
  via the lookup table — this SQL knows nothing about hospitals.
- QE is derived from the bucket name: strip 'nyec-pdr-prod-' prefix and
  '-part2' suffix. Groups by (qe, aa) so each QE gets its own counts; this
  fixes the duplicate-count bug where MMC appeared with identical counts under
  both Healthix and Bronx RHIO.
- Uses `lab` path segment (not `oru`) for LAB counts.
- No Salesforce / SFDC join. Every AA present in PDR appears in the output.
- Excludes backload and processed/error prefixes.

Single-snapshot approach:
- Reads ONE recent inventory partition (5 days ago) and filters by submission
  date parsed from the S3 key path. last_modified_date is NOT used for the
  date window because it is re-stamped by routine S3 rewrites (see rules.md).
- 10-day window = [snapshot_day - 10, snapshot_day) — the partial snapshot-
  edge day is excluded so every reported day is complete.
*/

WITH params AS (
    SELECT
        date_add('day', -5, current_date)   AS snapshot_day,     -- window end (exclusive)
        date_add('day', -15, current_date)  AS window_start,     -- 10 days before snapshot
        date_format(
            date_add('day', -5, current_date),
            '%Y-%m-%d-01-00'
        )                                   AS dt_partition
),

actual AS (
    SELECT
        -- QE = bucket name minus prefix/suffix
        regexp_replace(
            regexp_replace(i.bucket, '^nyec-pdr-prod-', ''),
            '-part2$', ''
        ) AS qe,
        -- Hixny normalisation: CCD keys use <AA>DOC; strip DOC so counts
        -- join correctly to the lookup (which lists the DOC-suffixed form).
        CASE
            WHEN lower(i.bucket) LIKE '%hixny%'
             AND regexp_like(lower(i.key), '(^|/)ccd(/|$)')
             AND upper(trim(split_part(i.key, '/', 1))) LIKE '%DOC'
            THEN regexp_replace(upper(trim(split_part(i.key, '/', 1))), 'DOC$', '')
            ELSE upper(trim(split_part(i.key, '/', 1)))
        END AS assigning_authority,
        count_if(regexp_like(lower(i.key), '(^|/)ccd(/|$)'))  AS ccd_count,
        count_if(regexp_like(lower(i.key), '(^|/)trn(/|$)'))  AS trn_count,
        count_if(regexp_like(lower(i.key), '(^|/)lab(/|$)'))   AS lab_count
    FROM pdr_inventory.pdr_inventory_prod_data_all i
    CROSS JOIN params p
    WHERE
        i.dt = p.dt_partition
        AND i.bucket LIKE 'nyec-pdr-prod-%'
        AND i.is_latest = true
        AND coalesce(i.is_delete_marker, false) = false
        -- Scan reducer; real floor is applied on submission_date below
        AND i.last_modified_date >= timestamp '2026-03-11 00:00:00'
        -- GLOBAL RULE: exclude processed/ and error/ workflow-prefix objects
        AND NOT regexp_like(lower(i.key), '^(processed|error)/')
        -- Exclude backload
        AND NOT regexp_like(lower(i.key), '(^|/)backload(/|$)')
        AND (
            regexp_like(lower(i.key), '(^|/)ccd(/|$)')
            OR regexp_like(lower(i.key), '(^|/)trn(/|$)')
            OR regexp_like(lower(i.key), '(^|/)lab(/|$)')
        )
        -- Submission date window (from key path, never changes on rewrite)
        AND TRY(date_parse(
                regexp_extract(i.key, '(?i)(?:ccd|trn|lab)/(\d{4}/[A-Za-z]{3}/\d{2})/', 1),
                '%Y/%b/%d'
            )) >= p.window_start
        AND TRY(date_parse(
                regexp_extract(i.key, '(?i)(?:ccd|trn|lab)/(\d{4}/[A-Za-z]{3}/\d{2})/', 1),
                '%Y/%b/%d'
            )) < p.snapshot_day
    GROUP BY 1, 2
)

SELECT
    qe,
    assigning_authority,
    ccd_count,
    trn_count,
    lab_count
FROM actual
ORDER BY ccd_count + trn_count + lab_count DESC, qe, assigning_authority;
