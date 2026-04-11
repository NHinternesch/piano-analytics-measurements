#!/usr/bin/env python3
"""
Piano Analytics Measurements Import Script

Imports measurement data via the Piano Analytics Measurements API.
Supports single JSON and batch NDJSON imports.

Authentication: Reads API key from PA_API_KEY environment variable.

Usage:
    # Single import from JSON file
    python import_measurements.py --region eu --input data.json

    # Batch import from NDJSON file
    python import_measurements.py --region eu --input data.ndjson --batch

    # Read from stdin
    cat data.ndjson | python import_measurements.py --region eu --batch --input -

    # Dry run (validate payload without sending)
    python import_measurements.py --region eu --input data.json --dry-run
"""

import argparse
import json
import os
import sys
import urllib.request
import urllib.error

ENDPOINTS = {
    "eu": "https://analytics-api-eu.piano.io/import/v1/measurements",
    "us": "https://analytics-api-us.piano.io/import/v1/measurements",
    "ap": "https://analytics-api-ap.piano.io/import/v1/measurements",
}

REQUIRED_FIELDS = {"key", "values"}
PERIOD_FIELDS = {"period", "period_utc"}
SINGLE_MAX_BYTES = 100 * 1024  # 100 KB
BATCH_LINE_MAX_BYTES = 100 * 1024  # 100 KB per line
BATCH_TOTAL_MAX_BYTES = 1 * 1024 * 1024 * 1024  # 1 GB


def get_api_key():
    key = os.environ.get("PA_API_KEY")
    if not key:
        print("Error: PA_API_KEY environment variable is not set.", file=sys.stderr)
        print("Set it with: export PA_API_KEY='<ACCESSKEY>_<SECRETKEY>'", file=sys.stderr)
        sys.exit(1)
    return key


def validate_record(record, index=None):
    prefix = f"Record {index}: " if index is not None else ""
    errors = []

    if not isinstance(record, dict):
        errors.append(f"{prefix}Must be a JSON object")
        return errors

    for field in REQUIRED_FIELDS:
        if field not in record:
            errors.append(f"{prefix}Missing required field '{field}'")

    if not PERIOD_FIELDS & set(record.keys()):
        errors.append(f"{prefix}Must include either 'period' or 'period_utc'")

    if "values" in record:
        if not isinstance(record["values"], dict):
            errors.append(f"{prefix}'values' must be an object")
        else:
            for k, v in record["values"].items():
                if not isinstance(v, (int, float)):
                    errors.append(f"{prefix}Value '{k}' must be a number, got {type(v).__name__}")

    if "properties" in record and not isinstance(record["properties"], dict):
        errors.append(f"{prefix}'properties' must be an object")

    if "site_id" in record and not isinstance(record["site_id"], int):
        errors.append(f"{prefix}'site_id' must be an integer")

    return errors


def send_single(endpoint, api_key, payload):
    data = json.dumps(payload).encode("utf-8")
    if len(data) > SINGLE_MAX_BYTES:
        print(f"Error: Payload exceeds 100 KB limit ({len(data)} bytes)", file=sys.stderr)
        sys.exit(1)

    req = urllib.request.Request(
        endpoint,
        data=data,
        headers={
            "Content-Type": "application/json",
            "x-api-key": api_key,
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req) as resp:
            body = resp.read().decode("utf-8")
            print(f"Success ({resp.status}): {body}")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8")
        print(f"Error ({e.code}): {body}", file=sys.stderr)
        sys.exit(1)


def send_batch(endpoint, api_key, ndjson_data):
    if len(ndjson_data) > BATCH_TOTAL_MAX_BYTES:
        print(f"Error: Payload exceeds 1 GB limit ({len(ndjson_data)} bytes)", file=sys.stderr)
        sys.exit(1)

    batch_endpoint = endpoint + "/batch"
    req = urllib.request.Request(
        batch_endpoint,
        data=ndjson_data,
        headers={
            "Content-Type": "application/x-ndjson",
            "x-api-key": api_key,
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req) as resp:
            body = resp.read().decode("utf-8")
            print(f"Success ({resp.status}): {body}")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8")
        print(f"Error ({e.code}): {body}", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Import measurements into Piano Analytics")
    parser.add_argument("--region", required=True, choices=["eu", "us", "ap"], help="API region")
    parser.add_argument("--input", required=True, help="Input file path, or '-' for stdin")
    parser.add_argument("--batch", action="store_true", help="Treat input as NDJSON for batch import")
    parser.add_argument("--dry-run", action="store_true", help="Validate without sending")
    args = parser.parse_args()

    # Read input
    if args.input == "-":
        raw = sys.stdin.read()
    else:
        with open(args.input, "r") as f:
            raw = f.read()

    endpoint = ENDPOINTS[args.region]
    api_key = None if args.dry_run else get_api_key()

    if args.batch:
        lines = [line.strip() for line in raw.strip().split("\n") if line.strip()]
        all_errors = []
        for i, line in enumerate(lines):
            if len(line.encode("utf-8")) > BATCH_LINE_MAX_BYTES:
                all_errors.append(f"Line {i}: Exceeds 100 KB per-line limit")
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as e:
                all_errors.append(f"Line {i}: Invalid JSON — {e}")
                continue
            all_errors.extend(validate_record(record, index=i))

        if all_errors:
            print("Validation errors:", file=sys.stderr)
            for err in all_errors:
                print(f"  - {err}", file=sys.stderr)
            sys.exit(1)

        print(f"Validated {len(lines)} records.")

        if args.dry_run:
            print("Dry run — no data sent.")
            return

        ndjson_data = "\n".join(lines).encode("utf-8")
        send_batch(endpoint, api_key, ndjson_data)
    else:
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as e:
            print(f"Invalid JSON: {e}", file=sys.stderr)
            sys.exit(1)

        errors = validate_record(payload)
        if errors:
            print("Validation errors:", file=sys.stderr)
            for err in errors:
                print(f"  - {err}", file=sys.stderr)
            sys.exit(1)

        print("Validated 1 record.")

        if args.dry_run:
            print("Dry run — no data sent.")
            return

        send_single(endpoint, api_key, payload)


if __name__ == "__main__":
    main()
