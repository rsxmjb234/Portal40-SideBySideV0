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
    for r in rows_raw:
        raw_qe = r.get("qe", "").strip()
        qe = QE_MAP.get(raw_qe, raw_qe.lower())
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
    print(f"    Rows    : {len(rows)}")
    print(f"    Messages: {total_msgs:,}")

    envelope = {
        "scanned_bytes": scanned_bytes,
        "scanned_gb": round(scanned_bytes / 1e9, 4),
        "row_count": len(rows),
        "rows": rows,
    }

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(envelope, f, indent=2)

    print(f"    Written : {json_path}")


def refresh_lookup_from_s3(csv_path):
    """Download the AA lookup CSV from S3 directly to csv_path."""
    print(f"\n--- Refreshing AA lookup from s3://{LOOKUP_BUCKET}/{LOOKUP_KEY}")

    session = boto3.Session(profile_name=PROFILE, region_name=REGION)
    s3 = session.client("s3")

    os.makedirs(os.path.dirname(csv_path) or ".", exist_ok=True)
    s3.download_file(LOOKUP_BUCKET, LOOKUP_KEY, csv_path)

    file_size = os.path.getsize(csv_path)
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        row_count = sum(1 for _ in csv.reader(f)) - 1  # subtract header

    print(f"    File size: {file_size} bytes")
    print(f"    Rows     : {row_count}")
    print(f"    Written  : {csv_path}")
    check_lookup_fresh(csv_path)


def check_lookup_fresh(csv_path):
    """Warn when the local AA lookup differs from the S3 object (a stale copy zeroes whole QEs).
    S3 ETag equals the MD5 for a single-part upload, which is how the lookup is written."""
    import hashlib
    try:
        with open(csv_path, "rb") as f:
            local_md5 = hashlib.md5(f.read()).hexdigest()
    except FileNotFoundError:
        print(f"    WARNING: {csv_path} not found - run without --skip-lookup")
        return
    try:
        s3 = boto3.Session(profile_name=PROFILE, region_name=REGION).client("s3")
        etag = s3.head_object(Bucket=LOOKUP_BUCKET, Key=LOOKUP_KEY)["ETag"].strip('"')
    except Exception as e:
        print(f"    Could not compare the local lookup with S3 ({type(e).__name__}); log in as PROD to check it.")
        return
    if etag != local_md5:
        print("    WARNING: the local AA lookup is STALE. It does not match the S3 file.")
        print(f"             local md5 {local_md5} | S3 etag {etag}")
        print("             Run refresh_reports.py without --skip-lookup before trusting the report.")
    else:
        print(f"    Local AA lookup matches S3 (md5 {local_md5}).")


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
            print(f"  [S3 Lookup] s3://{LOOKUP_BUCKET}/{LOOKUP_KEY} -> {LOOKUP_CSV_PATH}")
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

    # AA Lookup from S3
    if not args.skip_lookup:
        try:
            refresh_lookup_from_s3(LOOKUP_CSV_PATH)
            results["AA Lookup (S3)"] = "OK"
        except (ClientError, NoCredentialsError) as e:
            msg = str(e)
            if "ExpiredToken" in msg or "expired" in msg.lower():
                print(f"    ERROR: AWS credentials expired — refresh your login")
            elif "NoCredentialsError" in type(e).__name__:
                print(f"    ERROR: No AWS credentials found — refresh your login")
            else:
                print(f"    ERROR: {e}")
            results["AA Lookup (S3)"] = f"FAILED: {e}"
        except Exception as e:
            print(f"    ERROR: {e}")
            results["AA Lookup (S3)"] = f"FAILED: {e}"
    else:
        print("\n--- Skipping AA lookup refresh (--skip-lookup)")
        check_lookup_fresh(LOOKUP_CSV_PATH)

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
