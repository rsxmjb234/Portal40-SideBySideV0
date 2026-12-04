"""
Lambda: pdr-validation-handler
Runtime: Python 3.12 | 256 MB | 15 s timeout

Receives data-verification requests via Lambda Function URL.
- POST with action "save": saves a verification record
- GET with query param "qe": loads all verifications for that QE

Storage: One JSON file per QE in
  s3://pdr-portal-validations-304507007699/validations/{qe}.json
containing an array of verification records. The Lambda reads, merges,
and writes back.
"""

import json
import os
import base64
from datetime import datetime, timezone

import boto3

BUCKET = os.environ.get("S3_BUCKET", "pdr-portal-validations-304507007699")
s3 = boto3.client("s3")

CORS_HEADERS = {}  # Function URL handles CORS; don't duplicate headers


def _response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {**CORS_HEADERS, "Content-Type": "application/json"},
        "body": json.dumps(body),
    }


def _s3_key(qe):
    """Return the S3 object key for a QE's validations file."""
    safe = qe.strip().replace(" ", "_")
    return f"validations/{safe}.json"


def _load_validations(qe):
    """Load existing validations array for a QE from S3. Returns [] if none."""
    key = _s3_key(qe)
    try:
        obj = s3.get_object(Bucket=BUCKET, Key=key)
        return json.loads(obj["Body"].read().decode("utf-8"))
    except s3.exceptions.NoSuchKey:
        return []
    except Exception:
        return []


def _save_validations(qe, records):
    """Write the full validations array for a QE back to S3."""
    key = _s3_key(qe)
    s3.put_object(
        Bucket=BUCKET,
        Key=key,
        Body=json.dumps(records, indent=2),
        ContentType="application/json",
    )


def _handle_get(event):
    """GET — return all verifications for a QE."""
    params = event.get("queryStringParameters") or {}
    qe = params.get("qe", "").strip()
    if not qe:
        return _response(400, {"error": "Missing required query parameter: qe"})
    records = _load_validations(qe)
    return _response(200, {"qe": qe, "validations": records})


def _handle_post(event):
    """POST — save a verification record."""
    raw = event.get("body", "")
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode("utf-8")

    try:
        body = json.loads(raw) if raw else {}
    except (json.JSONDecodeError, TypeError):
        return _response(400, {"error": "Invalid JSON body"})

    action = body.get("action", "").strip().lower()
    if action != "save":
        return _response(400, {"error": "action must be 'save'"})

    qe = body.get("qe", "").strip()
    if not qe:
        return _response(400, {"error": "Missing required field: qe"})

    group_aa = body.get("group_aa", "").strip()
    hospital_name = body.get("hospital_name", "").strip()
    data_type = body.get("data_type", "").strip().upper()
    if not data_type:
        return _response(400, {"error": "Missing required field: data_type"})

    now = datetime.now(timezone.utc)

    # Resolve status (3-state): validated | followup | unvalidated
    raw_status = body.get("status", "").strip().lower()
    if raw_status in ("validated", "followup", "unvalidated"):
        status = raw_status
    elif body.get("verified"):
        # backward compat: old clients that only send verified=true
        status = "validated"
    else:
        status = "unvalidated"

    record = {
        "qe": qe,
        "group_aa": group_aa,
        "hospital_name": hospital_name,
        "data_type": data_type,
        "value": body.get("value", 0),
        "status": status,
        "verified": status == "validated",  # backward compat field
        "verified_by": body.get("verified_by", "").strip(),
        "verified_at": body.get("verified_at", now.isoformat()),
        "notes": body.get("notes", "").strip(),
        "followup_notes": body.get("followup_notes", "").strip(),
        "path_to_data_90d": body.get("path_to_data_90d", "").strip(),
    }

    # Load existing, merge (upsert by group_aa + data_type), and save
    records = _load_validations(qe)

    # Find existing record by group_aa + data_type (unique key)
    found = False
    for i, existing in enumerate(records):
        if (existing.get("group_aa") == record["group_aa"]
                and existing.get("data_type") == record["data_type"]):
            records[i] = record
            found = True
            break
    if not found:
        records.append(record)

    try:
        _save_validations(qe, records)
    except Exception as exc:
        return _response(500, {"error": f"Failed to write to S3: {str(exc)}"})

    return _response(200, {
        "message": "Your verification has been saved. When you are done, let Michael Berger know.",
        "record": record,
    })


def handler(event, context):
    # --- OPTIONS preflight ---
    method = event.get("requestContext", {}).get("http", {}).get("method", "")
    if not method:
        method = event.get("httpMethod", "")
    if method == "OPTIONS":
        return _response(200, {"message": "OK"})

    if method == "GET":
        return _handle_get(event)
    elif method == "POST":
        return _handle_post(event)
    else:
        return _response(405, {"error": f"Method {method} not allowed"})
