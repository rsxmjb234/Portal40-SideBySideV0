"""
refresh_reports.py — master orchestration script for the portal auto-refresh pipeline.

Runs three Athena SQL queries, downloads the latest ADT CSV from S3,
downloads the AA lookup CSV from S3, saves all data files, then invokes
build_reports.py and build_home.py to regenerate the portal.

Usage:
  python refresh_reports.py                 # full refresh (Athena + ADT + lookup + build)
  python refresh_reports.py --dry-run       # show plan, no AWS calls
  python refresh_reports.py --skip-athena   # only refresh ADT + lookup + rebuild
  python refresh_reports.py --skip-adt      # only refresh Athena + lookup + rebuild
  python refresh_reports.py --skip-lookup   # skip the AA lookup CSV download
  python refresh_reports.py --skip-build    # refresh data but don't rebuild portal
"""

import argparse
import csv
import json
import os
import subprocess
import sys
import tempfile
from collections import defaultdict

import boto3
from botocore.exceptions import ClientError, NoCredentialsError

from athena_hello_world import athena_query

# ---- Constants -----------------------------------------------------------
# Reads (Athena + the S3 lookup/ADT files) need the PDR-PROD profile; the Sandbox profile is denied on
# pdr-nyec-local. Sandbox is only for deploy_amplify.ps1. Override with PDR_AWS_PROFILE / PDR_ATHENA_OUTPUT.
PROFILE = os.environ.get("PDR_AWS_PROFILE", "220065406231_pdr-nyec-program-team-PROD")
REGION = "us-east-1"
DATABASE = "pdr_inventory"
WORKGROUP = "primary"
ATHENA_OUTPUT = os.environ.get("PDR_ATHENA_OUTPUT", "s3://pdr-nyec-local/MichaelAthenaResults/")

ADT_BUCKET = "pdr-nyec-local"
ADT_PREFIX = "LookupADTData/"

# ADT originating_qe codes → lowercase QE names used in portal data
QE_MAP = {
    "TXD":       "healthelink",
    "HECDCS":    "healtheconnections",
    "HEALTHIX":  "healthix",
    "HIXNY":     "hixny",
    "BRONX":     "bronx",
    "GRRHIO":    "rochester",
}

# The three Athena queries to run, in order: (sql_path, json_path)
ATHENA_QUERIES = [
    ("SQLExamples/reportonhospitals.sql",
     "SQLExamples/reportonhospitals.json"),
    ("SQLExamples/reportonnonhospitals.sql",
     "SQLExamples/reportonnonhospitals.json"),
    ("SQLExamples/DailyVolumeByQE-28Day-SingleSnapshot-ExcludeOrphans.sql",
     "SQLExamples/DailyVolumeByQE-28Day-SingleSnapshot-ExcludeOrphans.json"),
]

ADT_JSON_PATH = "SQLExamples/reportonadt.json"

LOOKUP_BUCKET = "pdr-nyec-local"
LOOKUP_KEY = "Lookup-AABydataType/UnifiedHospitalAALookup.csv"
LOOKUP_CSV_PATH = "lookups/lookup_aa_by_data_type.csv"
# --------------------------------------------------------------------------


def run_sql_file(sql_path, json_path):
    """Read a .sql file, execute it via Athena, and write the JSON envelope."""
    print(f"\n--- Running: {sql_path}")
    with open(sql_path, "r", encoding="utf-8") as f:
        sql = f.read()

    rows, scanned_bytes = athena_query(
        sql,
        profile=PROFILE,
        region=REGION,
        database=DATABASE,
        workgroup=WORKGROUP,
        output=ATHENA_OUTPUT,
    )

    scanned_gb = round(scanned_bytes / 1e9, 4)
    envelope = {
        "scanned_bytes": scanned_bytes,
        "scanned_gb": scanned_gb,
        "row_count": len(rows),
        "rows": rows,
    }

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(envelope, f, indent=2)

    print(f"    Scanned : {scanned_gb} GB")
    print(f"    Rows    : {len(rows)}")
    print(f"    Written : {json_path}")


def refresh_adt_from_athena(json_path):
    """Query the adt_monthly Athena table and write the JSON envelope."""
    print(f"\n--- Refreshing ADT from Athena (pdr_inventory.adt_monthly)")

    sql_path = "SQLExamples/reportonadt.sql"
    with open(sql_path) as f:
        sql = f.read()

    rows_raw, scanned_bytes = athena_query(sql, profile=PROFILE, region=REGION,
                                           database=DATABASE, workgroup=WORKGROUP,
                                           output=ATHENA_OUTPUT)

    # Map QE codes to lowercase names matching portal conventions
    rows = []
    adt_month = ''
    for r in rows_raw:
        raw_qe = r.get("qe", "").strip()
        qe = QE_MAP.get(raw_qe, raw_qe.lower())
        if not adt_month and r.get("adt_month"):
            adt_month = r["adt_month"][:7]  # e.g. "2026-11"
        rows.append({
            "qe": qe,
            "assigning_authority": r.get("assigning_authority", "").strip(),
            "facility_id": r.get("facility_id", "").strip(),
            "facility_name": r.get("facility_name", "").strip(),
            "adt_count": str(r.get("adt_count", "0")),
        })

    total_msgs = sum(int(r["adt_count"]) for r in rows)
    if not rows or total_msgs == 0:
        raise RuntimeError(f"ADT Athena query returned {len(rows)} rows / {total_msgs} messages. Not writing {json_path}.")

    print(f"    Scanned : {scanned_bytes / 1e9:.4f} GB")
    print(f"    Month   : {adt_month}")
    print(f"    Rows    : {len(rows)}")
    print(f"    Messages: {total_msgs:,}")

    envelope = {
        "scanned_bytes": scanned_bytes,
        "scanned_gb": round(scanned_bytes / 1e9, 4),
        "row_count": len(rows),
        "adt_month": adt_month,
        "rows": rows,
    }

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(envelope, f, indent=2)

    print(f"    Written : {json_path}")


def refresh_lookup_from_athena(csv_path):
    """Query the AA lookup from Athena and write to local CSV.
    Then enrich with MPI equivalences (also from Athena), Kaleida remaps,
    and Rochester-HEC legacy sources."""
    print(f"\n--- Refreshing AA lookup from Athena (pdr_inventory.lookup_aa_by_data_type)")

    # 1. Base lookup from Athena
    with open("SQLExamples/lookup_aa_by_data_type.sql") as f:
        sql = f.read()
    rows_raw, scanned = athena_query(sql, profile=PROFILE, region=REGION,
                                     database=DATABASE, workgroup=WORKGROUP,
                                     output=ATHENA_OUTPUT)

    fieldnames = ['qe', 'hospital_name', 'nys_facility_id', 'data_type',
                  'assigning_authority', 'start_date', 'end_date', 'source']
    base_rows = []
    for r in rows_raw:
        base_rows.append({
            'qe': r.get('qe', '').strip(),
            'hospital_name': r.get('hospital_name', '').strip(),
            'nys_facility_id': r.get('nys_facility_id', '').strip(),
            'data_type': r.get('data_type', '').strip(),
            'assigning_authority': r.get('assigning_authority', '').strip(),
            'start_date': r.get('start_date', '').strip(),
            'end_date': r.get('end_date', '').strip(),
            'source': 'Athena (pdr_inventory.lookup_aa_by_data_type)',
        })
    print(f"    Base lookup: {len(base_rows)} rows ({scanned / 1e6:.1f} MB scanned)")

    # 2. MPI equivalences from Athena
    print(f"    Loading MPI equivalences from Athena (pdr_inventory.lookup_aas_same_ehr)...")
    with open("SQLExamples/lookup_aas_same_ehr.sql") as f:
        equiv_sql = f.read()
    equiv_raw, _ = athena_query(equiv_sql, profile=PROFILE, region=REGION,
                                database=DATABASE, workgroup=WORKGROUP,
                                output=ATHENA_OUTPUT)

    EQUIV_TO_LOOKUP_QE = {
        'HEALTHIX': 'Healthix', 'HIXNY': 'Hixny', 'BRONX': 'Bronx RHIO',
        'HEALTHELINK': 'HEALTHeLINK', 'TXD': 'HEALTHeLINK', 'HECDCS': 'HealtheConnections',
    }
    LOOKUP_TO_EQUIV_QE = defaultdict(set)
    for eq, lk in EQUIV_TO_LOOKUP_QE.items():
        LOOKUP_TO_EQUIV_QE[lk].add(eq)

    # Build equivalence graph
    graph = defaultdict(set)
    for r in equiv_raw:
        a = (r['qe_name_a'].strip(), r['source_a'].strip())
        b = (r['qe_name_b'].strip(), r['source_b'].strip())
        graph[a].add(b)
        graph[b].add(a)

    # Find equivalences for lookup AAs
    lookup_pairs = set((r['qe'], r['assigning_authority']) for r in base_rows if r['qe'] and r['assigning_authority'])
    equiv_map = {}
    for (lk_qe, aa) in lookup_pairs:
        equiv_qe_names = LOOKUP_TO_EQUIV_QE.get(lk_qe, set())
        equivalents = set()
        for eq_qe in equiv_qe_names:
            key = (eq_qe, aa)
            if key in graph:
                for (eq_qe_b, source_b) in graph[key]:
                    target_lk_qe = EQUIV_TO_LOOKUP_QE.get(eq_qe_b)
                    if target_lk_qe and target_lk_qe == lk_qe and source_b != aa:
                        equivalents.add(source_b)
        if equivalents:
            equiv_map[(lk_qe, aa)] = equivalents

    # Generate MPI enrichment rows
    # Build set of AAs that are primary to a specific facility — skip these as aliases
    # to prevent sibling facility AAs from cross-pollinating (e.g., M=Mercy, J=St.Joseph
    # are MPI-equivalent within Catholic Health but shouldn't be added to each other's facilities)
    aa_owned_by = {}  # (qe, aa) -> set of facility_ids that have this as a base AA
    for r in base_rows:
        key = (r['qe'], r['assigning_authority'])
        if key not in aa_owned_by:
            aa_owned_by[key] = set()
        aa_owned_by[key].add(r['nys_facility_id'])

    existing = set((r['qe'], r['nys_facility_id'], r['data_type'].upper(), r['assigning_authority']) for r in base_rows)
    mpi_rows = []
    skipped_sibling = 0
    for r in base_rows:
        if (r['qe'], r['assigning_authority']) in equiv_map:
            for alias_aa in equiv_map[(r['qe'], r['assigning_authority'])]:
                # Skip if this alias AA is already the primary AA of a DIFFERENT facility
                alias_owners = aa_owned_by.get((r['qe'], alias_aa), set())
                if alias_owners and r['nys_facility_id'] not in alias_owners:
                    skipped_sibling += 1
                    continue
                new_key = (r['qe'], r['nys_facility_id'], r['data_type'].upper(), alias_aa)
                if new_key not in existing:
                    nr = dict(r)
                    nr['assigning_authority'] = alias_aa
                    nr['source'] = 'MPI equivalence (Athena: lookup_aas_same_ehr)'
                    mpi_rows.append(nr)
                    existing.add(new_key)
    print(f"    MPI enrichment: +{len(mpi_rows)} rows from {len(equiv_map)} AA equivalences ({skipped_sibling} sibling-facility aliases skipped)")

    # 3. Kaleida remaps (local CSV)
    kaleida_path = 'lookups/SeveralHundredHELAksTXDSourcesAllNowKaleida.csv'
    kaleida_rows = []
    if os.path.exists(kaleida_path):
        new_aas = set()
        with open(kaleida_path, encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                col1 = list(r.values())[0].strip()
                if ':' in col1:
                    aa = col1.split(':', 1)[1].strip()
                    if aa:
                        new_aas.add(aa)
        all_so_far = base_rows + mpi_rows
        fac_set = {}
        for r in all_so_far:
            if r['assigning_authority'] == 'KHSEPI' and r['qe'] == 'HEALTHeLINK':
                fkey = (r['hospital_name'], r['nys_facility_id'])
                if fkey not in fac_set:
                    fac_set[fkey] = set()
                fac_set[fkey].add(r['data_type'].upper())
        for (hosp, fid), dtypes in fac_set.items():
            for dt in dtypes:
                for aa in new_aas:
                    key = ('HEALTHeLINK', fid, dt, aa)
                    if key not in existing:
                        kaleida_rows.append({'qe': 'HEALTHeLINK', 'hospital_name': hosp,
                                             'nys_facility_id': fid, 'data_type': dt,
                                             'assigning_authority': aa, 'start_date': '', 'end_date': '',
                                             'source': 'Kaleida remap (SeveralHundredHELAksTXD...csv)'})
                        existing.add(key)
        print(f"    Kaleida remap: +{len(kaleida_rows)} rows")
    else:
        print(f"    Kaleida remap: skipped ({kaleida_path} not found)")

    # 4. Rochester-HEC legacy (local CSV)
    roch_path = 'lookups/RochesterRIOToHECMapping12.07.2026.csv'
    roch_rows = []
    if os.path.exists(roch_path):
        hec_sources = set()
        with open(roch_path, encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                hec_id = list(r.values())[1].strip()
                if hec_id:
                    hec_sources.add(hec_id)
        all_so_far = base_rows + mpi_rows + kaleida_rows
        hec_facs = list(set((r['hospital_name'], r['nys_facility_id'])
                            for r in all_so_far if r['qe'] == 'HealtheConnections'))
        for hosp, fid in hec_facs:
            for dt in ['CCD', 'TRN', 'LAB', 'ADT']:
                for aa in hec_sources:
                    key = ('HealtheConnections', fid, dt, aa)
                    if key not in existing:
                        roch_rows.append({'qe': 'HealtheConnections', 'hospital_name': hosp,
                                          'nys_facility_id': fid, 'data_type': dt,
                                          'assigning_authority': aa, 'start_date': '', 'end_date': '',
                                          'source': 'Rochester-HEC legacy (RochesterRIOToHECMapping...csv)'})
                        existing.add(key)
        print(f"    Rochester-HEC: +{len(roch_rows)} rows")
    else:
        print(f"    Rochester-HEC: skipped ({roch_path} not found)")

    # Write enriched CSV
    all_rows = base_rows + mpi_rows + kaleida_rows + roch_rows
    os.makedirs(os.path.dirname(csv_path) or ".", exist_ok=True)
    with open(csv_path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_rows)

    print(f"    Total    : {len(all_rows)} rows ({len(base_rows)} base + {len(mpi_rows)} MPI + {len(kaleida_rows)} Kaleida + {len(roch_rows)} Rochester)")
    print(f"    Written  : {csv_path}")


def main():
    ap = argparse.ArgumentParser(
        description="Refresh portal data from Athena/S3 and rebuild the site."
    )
    ap.add_argument("--dry-run", action="store_true",
                    help="Print what would be executed without making any AWS calls")
    ap.add_argument("--skip-athena", action="store_true",
                    help="Skip the three Athena queries (only refresh ADT + rebuild)")
    ap.add_argument("--skip-adt", action="store_true",
                    help="Skip the S3 ADT download (only refresh Athena + rebuild)")
    ap.add_argument("--skip-lookup", action="store_true",
                    help="Skip the S3 AA lookup CSV download")
    ap.add_argument("--skip-build", action="store_true",
                    help="Skip the build_reports/build_home rebuild step")
    args = ap.parse_args()

    # -- Dry-run mode: show plan and exit --
    if args.dry_run:
        print("=== DRY RUN — no AWS calls will be made ===\n")
        print("Data refresh steps:")
        if not args.skip_athena:
            for sql_path, json_path in ATHENA_QUERIES:
                print(f"  [Athena] {sql_path} -> {json_path}")
        else:
            print("  [Athena] SKIPPED (--skip-athena)")
        if not args.skip_adt:
            print(f"  [S3 ADT] s3://{ADT_BUCKET}/{ADT_PREFIX} -> {ADT_JSON_PATH}")
        else:
            print("  [S3 ADT] SKIPPED (--skip-adt)")
        if not args.skip_lookup:
            print(f"  [Athena Lookup] pdr_inventory.lookup_aa_by_data_type + enrichments -> {LOOKUP_CSV_PATH}")
        else:
            print("  [S3 Lookup] SKIPPED (--skip-lookup)")
        print("\nBuild steps:")
        if not args.skip_build:
            print(f"  [Build] {sys.executable} build_reports.py")
            print(f"  [Build] {sys.executable} build_home.py")
        else:
            print("  [Build] SKIPPED (--skip-build)")
        return

    # -- Real execution --
    results = {}

    # Athena queries
    if not args.skip_athena:
        for sql_path, json_path in ATHENA_QUERIES:
            label = os.path.basename(sql_path)
            try:
                run_sql_file(sql_path, json_path)
                results[label] = "OK"
            except (ClientError, NoCredentialsError) as e:
                msg = str(e)
                if "ExpiredToken" in msg or "expired" in msg.lower():
                    print(f"    ERROR: AWS credentials expired — refresh your login")
                elif "NoCredentialsError" in type(e).__name__:
                    print(f"    ERROR: No AWS credentials found — refresh your login")
                else:
                    print(f"    ERROR: {e}")
                results[label] = f"FAILED: {e}"
            except Exception as e:
                print(f"    ERROR: {e}")
                results[label] = f"FAILED: {e}"
    else:
        print("\n--- Skipping Athena queries (--skip-athena)")

    # ADT from Athena
    if not args.skip_adt:
        try:
            refresh_adt_from_athena(ADT_JSON_PATH)
            results["ADT (Athena)"] = "OK"
        except (ClientError, NoCredentialsError) as e:
            msg = str(e)
            if "ExpiredToken" in msg or "expired" in msg.lower():
                print(f"    ERROR: AWS credentials expired — refresh your login")
            elif "NoCredentialsError" in type(e).__name__:
                print(f"    ERROR: No AWS credentials found — refresh your login")
            else:
                print(f"    ERROR: {e}")
            results["ADT (Athena)"] = f"FAILED: {e}"
        except Exception as e:
            print(f"    ERROR: {e}")
            results["ADT (Athena)"] = f"FAILED: {e}"
    else:
        print("\n--- Skipping ADT refresh (--skip-adt)")

    # AA Lookup from Athena (with enrichments)
    if not args.skip_lookup:
        try:
            refresh_lookup_from_athena(LOOKUP_CSV_PATH)
            results["AA Lookup (Athena)"] = "OK"
        except (ClientError, NoCredentialsError) as e:
            msg = str(e)
            if "ExpiredToken" in msg or "expired" in msg.lower():
                print(f"    ERROR: AWS credentials expired — refresh your login")
            elif "NoCredentialsError" in type(e).__name__:
                print(f"    ERROR: No AWS credentials found — refresh your login")
            else:
                print(f"    ERROR: {e}")
            results["AA Lookup (Athena)"] = f"FAILED: {e}"
        except Exception as e:
            print(f"    ERROR: {e}")
            results["AA Lookup (Athena)"] = f"FAILED: {e}"
    else:
        print("\n--- Skipping AA lookup refresh (--skip-lookup)")

    # Build step
    if not args.skip_build:
        print("\n--- Rebuilding portal")
        try:
            subprocess.run([sys.executable, "build_reports.py"], check=True)
            results["build_reports.py"] = "OK"
        except subprocess.CalledProcessError as e:
            print(f"    ERROR: build_reports.py failed (exit {e.returncode})")
            results["build_reports.py"] = f"FAILED (exit {e.returncode})"
        try:
            subprocess.run([sys.executable, "build_home.py"], check=True)
            results["build_home.py"] = "OK"
        except subprocess.CalledProcessError as e:
            print(f"    ERROR: build_home.py failed (exit {e.returncode})")
            results["build_home.py"] = f"FAILED (exit {e.returncode})"
    else:
        print("\n--- Skipping build step (--skip-build)")

    # Summary
    print("\n=== Refresh Summary ===")
    for step, status in results.items():
        print(f"  {step}: {status}")

    failed = [s for s, st in results.items() if st.startswith("FAILED")]
    if failed:
        print(f"\n{len(failed)} step(s) failed.")
    else:
        print("\nAll steps completed successfully.")


if __name__ == "__main__":
    main()
