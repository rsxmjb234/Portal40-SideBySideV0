"""
Compare SFDC hospital AAs vs the lookup_aa_by_data_type table.
Pulls fresh data from Athena for both, then produces a mismatch CSV.

Usage:
    python compare_sfdc_vs_lookup.py
    python compare_sfdc_vs_lookup.py --profile 220065406231_pdr-nyec-program-team-PROD
    python compare_sfdc_vs_lookup.py --skip-refresh   # use cached local files

Output:
    lookups/SFDC_vs_Lookup_Mismatches.csv
    lookups/sfdc_hospital_aas.json        (refreshed from Athena)
    lookups/lookup_aa_by_data_type.csv    (refreshed from S3)
"""
import argparse, boto3, json, time, csv, os, io
from collections import defaultdict
from datetime import datetime

def parse_args():
    p = argparse.ArgumentParser(description='Compare SFDC AAs vs lookup_aa_by_data_type')
    p.add_argument('--profile', default='220065406231_pdr-nyec-program-team-PROD',
                   help='AWS profile for PDR account')
    p.add_argument('--skip-refresh', action='store_true',
                   help='Use cached local files instead of pulling fresh from Athena/S3')
    p.add_argument('--output', default='lookups/SFDC_vs_Lookup_Mismatches.csv',
                   help='Output CSV path')
    return p.parse_args()


def run_athena_query(athena, sql, label='query'):
    """Run an Athena query and return rows as list of dicts."""
    print('  [%s] Starting...' % label)
    qid = athena.start_query_execution(
        QueryString=sql,
        QueryExecutionContext={'Database': 'pdr_inventory'},
        ResultConfiguration={'OutputLocation': 's3://pdr-nyec-local/athena-results/'}
    )['QueryExecutionId']

    while True:
        time.sleep(3)
        r = athena.get_query_execution(QueryExecutionId=qid)
        st = r['QueryExecution']['Status']['State']
        if st in ('SUCCEEDED', 'FAILED', 'CANCELLED'):
            break

    if st != 'SUCCEEDED':
        reason = r['QueryExecution']['Status'].get('StateChangeReason', 'unknown')
        print('  [%s] FAILED: %s' % (label, reason))
        return None

    gb = r['QueryExecution']['Statistics']['DataScannedInBytes'] / 1e9
    rows = []
    first = True
    for page in athena.get_paginator('get_query_results').paginate(QueryExecutionId=qid):
        for row in page['ResultSet']['Rows']:
            if first:
                headers = [d['VarCharValue'] for d in row['Data']]
                first = False
                continue
            rows.append(dict(zip(headers, [d.get('VarCharValue', '') for d in row['Data']])))

    print('  [%s] %.1f GB scanned, %d rows' % (label, gb, len(rows)))
    return rows


def refresh_sfdc(session):
    """Pull fresh SFDC hospital AAs from Athena."""
    athena = session.client('athena')
    sql = """
    SELECT qe_name AS qe, trim(code) AS sfdc_aa, nys_facility_id, organization_name
    FROM pdr_inventory.lookup_hospital_assigning_authorities
    WHERE record_type = 'Assigning Authority'
      AND organization_type = 'Article 28 - Hospital'
      AND code IS NOT NULL AND trim(code) <> ''
    ORDER BY qe_name, nys_facility_id, code
    """
    rows = run_athena_query(athena, sql, 'SFDC')
    if rows is not None:
        json.dump(rows, open('lookups/sfdc_hospital_aas.json', 'w'), indent=2)
        print('  Saved lookups/sfdc_hospital_aas.json (%d rows)' % len(rows))
    return rows


def refresh_lookup(session):
    """Pull fresh lookup CSV from S3."""
    s3 = session.client('s3')
    print('  [Lookup] Downloading from S3...')
    s3.download_file('pdr-nyec-local', 'Lookup-AABydataType/UnifiedHospitalAALookup.csv',
                     'lookups/lookup_aa_by_data_type.csv')
    with open('lookups/lookup_aa_by_data_type.csv', encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    print('  [Lookup] %d rows' % len(rows))
    return rows


def load_local_sfdc():
    return json.load(open('lookups/sfdc_hospital_aas.json'))


def load_local_lookup():
    with open('lookups/lookup_aa_by_data_type.csv', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def compare(sfdc_data, lookup_data, output_path):
    """Compare SFDC AAs vs lookup ADT AAs and write mismatch CSV."""

    # Build SFDC AAs per (qe, fid)
    sfdc_by_fid = defaultdict(set)
    sfdc_name = {}
    for r in sfdc_data:
        fid = r['nys_facility_id'].strip()
        qe = r['qe'].strip()
        aa = r['sfdc_aa'].strip()
        if fid and aa:
            sfdc_by_fid[(qe, fid)].add(aa)
            sfdc_name[(qe, fid)] = r['organization_name']

    # Build current ADT AAs per (qe, fid) from lookup
    adt_by_fid = defaultdict(set)
    lookup_name = {}
    for r in lookup_data:
        if r.get('end_date', '').strip():
            continue
        fid = r['nys_facility_id'].strip()
        qe = r['qe'].strip()
        dt = r['data_type'].strip().upper()
        aa = r['assigning_authority'].strip()
        if fid and qe and dt == 'ADT' and aa:
            adt_by_fid[(qe, fid)].add(aa)
        if fid and qe:
            lookup_name[(qe, fid)] = r['hospital_name']

    # Find mismatches
    all_fids = set(sfdc_by_fid.keys()) | set(adt_by_fid.keys())
    mismatches = []

    for (qe, fid) in sorted(all_fids, key=lambda x: (x[0], int(x[1]) if x[1].isdigit() else 999999)):
        sfdc_aas = sfdc_by_fid.get((qe, fid), set())
        adt_aas = adt_by_fid.get((qe, fid), set())
        name = lookup_name.get((qe, fid), sfdc_name.get((qe, fid), ''))

        if not sfdc_aas and not adt_aas:
            continue

        sfdc_upper = set(a.upper() for a in sfdc_aas)
        adt_upper = set(a.upper() for a in adt_aas)

        if sfdc_upper == adt_upper:
            continue

        mismatches.append({
            'nys_facility_id': fid,
            'qe': qe,
            'hospital_name': name,
            'sfdc_aa': ', '.join(sorted(sfdc_aas)),
            'lookup_adt_aa': ', '.join(sorted(adt_aas)),
            'in_sfdc_not_lookup': ', '.join(sorted(sfdc_upper - adt_upper)),
            'in_lookup_not_sfdc': ', '.join(sorted(adt_upper - sfdc_upper)),
        })

    # Sort by facility ID
    mismatches.sort(key=lambda x: int(x['nys_facility_id']) if x['nys_facility_id'].isdigit() else 999999)

    # Write CSV
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=[
            'nys_facility_id', 'qe', 'hospital_name',
            'sfdc_aa', 'lookup_adt_aa',
            'in_sfdc_not_lookup', 'in_lookup_not_sfdc',
        ])
        w.writeheader()
        w.writerows(mismatches)

    # Print summary
    by_qe = defaultdict(int)
    for m in mismatches:
        by_qe[m['qe']] += 1

    print('\n' + '=' * 60)
    print('SFDC vs Lookup Mismatch Report')
    print('Generated: %s' % datetime.now().strftime('%Y-%m-%d %H:%M'))
    print('=' * 60)
    print('Total mismatches: %d' % len(mismatches))
    print()
    for qe in sorted(by_qe):
        print('  %s: %d' % (qe, by_qe[qe]))

    sfdc_stale = sum(1 for m in mismatches if m['in_sfdc_not_lookup'])
    sfdc_missing = sum(1 for m in mismatches if m['in_lookup_not_sfdc'])
    no_adt = sum(1 for m in mismatches if not m['lookup_adt_aa'])

    print()
    print('  SFDC has stale/extra AAs (not in lookup ADT): %d' % sfdc_stale)
    print('  SFDC missing AAs (lookup has, SFDC does not):  %d' % sfdc_missing)
    print('  No ADT AA in lookup (can\'t compare):           %d' % no_adt)
    print()
    print('Output: %s' % output_path)
    return mismatches


def main():
    args = parse_args()

    print('SFDC vs Lookup Comparison')
    print('Profile: %s' % args.profile)
    print()

    if args.skip_refresh:
        print('Using cached local files (--skip-refresh)')
        sfdc_data = load_local_sfdc()
        lookup_data = load_local_lookup()
    else:
        print('Refreshing from Athena and S3...')
        session = boto3.Session(profile_name=args.profile, region_name='us-east-1')
        sfdc_data = refresh_sfdc(session)
        if sfdc_data is None:
            print('Failed to refresh SFDC — falling back to local cache')
            sfdc_data = load_local_sfdc()
        lookup_data = refresh_lookup(session)

    compare(sfdc_data, lookup_data, args.output)


if __name__ == '__main__':
    main()
