"""
pdr-research-reason-logger — Lambda that logs research reasons to S3 as NDJSON.

Each invocation appends one line to a daily NDJSON file at:
  s3://pdr-nyec-local/ResearchReasonLog/YYYY/MM/DD/reasons.ndjson

Athena-friendly: compact JSON, no spaces in keys, one record per line.
"""
import json
import os
import boto3
from datetime import datetime, timezone

BUCKET = os.environ.get("LOG_BUCKET", "pdr-nyec-local")
PREFIX = os.environ.get("LOG_PREFIX", "ResearchReasonLog")
# CORS handled by Lambda Function URL — do NOT set duplicate headers
CORS_HEADERS = {}

s3 = boto3.client("s3")


def handler(event, context):
    method = event.get("requestContext", {}).get("http", {}).get("method", "GET")

    if method == "OPTIONS":
        return {"statusCode": 200, "headers": CORS_HEADERS, "body": ""}

    if method != "POST":
        return {"statusCode": 405, "headers": CORS_HEADERS,
                "body": json.dumps({"error": "POST only"})}

    try:
        body = json.loads(event.get("body", "{}"))
    except (json.JSONDecodeError, TypeError):
        return {"statusCode": 400, "headers": CORS_HEADERS,
                "body": json.dumps({"error": "invalid JSON"})}

    now = datetime.now(timezone.utc)
    record = {
        "system_name": body.get("system_name", "PDRDataQuality"),
        "user_id": body.get("user_id", "anonymous"),
        "session_id": body.get("session_id", ""),
        "timestamp": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "qe_view": body.get("qe_view", ""),
        "patient_name": body.get("patient_name", ""),
        "patient_dob": body.get("patient_dob", ""),
        "patient_mrn": body.get("patient_mrn", ""),
        "patient_qe": body.get("patient_qe", ""),
        "patient_source": body.get("patient_source", ""),
        "patient_index": body.get("patient_index", ""),
        "reason": body.get("reason", ""),
        "reason_type": body.get("reason_type", ""),
        "page_url": body.get("page_url", ""),
        "user_agent": body.get("user_agent", ""),
        "source_ip": event.get("requestContext", {}).get("http", {}).get("sourceIp", ""),
    }

    # Compact JSON, no indentation — one line per record (NDJSON)
    line = json.dumps(record, separators=(",", ":")) + "\n"

    # Append to daily file
    key = f"{PREFIX}/{now.strftime('%Y/%m/%d')}/reasons.ndjson"

    # Read existing content (if any) and append
    existing = ""
    try:
        resp = s3.get_object(Bucket=BUCKET, Key=key)
        existing = resp["Body"].read().decode("utf-8")
    except s3.exceptions.NoSuchKey:
        pass
    except Exception:
        pass

    s3.put_object(Bucket=BUCKET, Key=key, Body=(existing + line).encode("utf-8"),
                  ContentType="application/x-ndjson")

    return {
        "statusCode": 200,
        "headers": CORS_HEADERS,
        "body": json.dumps({"status": "logged", "timestamp": record["timestamp"]}),
    }
