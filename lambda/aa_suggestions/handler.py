"""
Lambda: pdr-aa-suggestion-handler
Runtime: Python 3.12 | 256 MB | 15 s timeout

Receives AA mapping change suggestions via POST (Lambda Function URL).
Writes each suggestion as a JSON file to s3://pdr-aa-suggestions-sandbox
in the SANDBOX account (304507007699).

Key pattern: suggestions/{timestamp}_{action}_{facility_id}.json
"""

import json
import os
from datetime import datetime, timezone

import boto3

BUCKET = os.environ.get("S3_BUCKET", "pdr-aa-suggestions-sandbox")
s3 = boto3.client("s3")

CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "POST,OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
}

REQUIRED_FIELDS = [
    "action",
    "qe",
    "hospital_name",
    "nys_facility_id",
    "data_type",
    "assigning_authority",
]


def _response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {**CORS_HEADERS, "Content-Type": "application/json"},
        "body": json.dumps(body),
    }


def handler(event, context):
    # --- OPTIONS preflight ---------------------------------------------------
    method = event.get("requestContext", {}).get("http", {}).get("method", "")
    if not method:
        method = event.get("httpMethod", "")
    if method == "OPTIONS":
        return _response(200, {"message": "OK"})

    # --- Parse body ----------------------------------------------------------
    raw = event.get("body", "")
    if event.get("isBase64Encoded"):
        import base64

        raw = base64.b64decode(raw).decode("utf-8")

    try:
        body = json.loads(raw) if raw else {}
    except (json.JSONDecodeError, TypeError):
        return _response(400, {"error": "Invalid JSON body"})

    # --- Validate required fields --------------------------------------------
    missing = [f for f in REQUIRED_FIELDS if not body.get(f, "").strip()]
    if missing:
        return _response(400, {"error": f"Missing required fields: {', '.join(missing)}"})

    action = body["action"].strip().lower()
    if action not in ("add", "remove"):
        return _response(400, {"error": "action must be 'add' or 'remove'"})

    # --- Build suggestion record ---------------------------------------------
    now = datetime.now(timezone.utc)
    timestamp = now.strftime("%Y%m%dT%H%M%SZ")

    facility_id = body["nys_facility_id"].strip()
    suggestion = {
        "action": action,
        "qe": body["qe"].strip(),
        "hospital_name": body["hospital_name"].strip(),
        "nys_facility_id": facility_id,
        "data_type": body["data_type"].strip().upper(),
        "assigning_authority": body["assigning_authority"].strip(),
        "submitted_by": body.get("submitted_by", "").strip(),
        "notes": body.get("notes", "").strip(),
        "timestamp": now.isoformat(),
    }

    # --- Write to S3 ---------------------------------------------------------
    key = f"suggestions/{timestamp}_{action}_{facility_id}.json"
    try:
        s3.put_object(
            Bucket=BUCKET,
            Key=key,
            Body=json.dumps(suggestion, indent=2),
            ContentType="application/json",
        )
    except Exception as exc:
        return _response(500, {"error": f"Failed to write to S3: {str(exc)}"})

    return _response(200, {
        "message": f"Suggestion recorded: {action} {suggestion['data_type']} AA "
                   f"'{suggestion['assigning_authority']}' for facility {facility_id}",
        "key": key,
    })
