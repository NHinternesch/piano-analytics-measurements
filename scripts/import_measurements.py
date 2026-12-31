#!/usr/bin/env python3
"""
Validate and import measurement data via the Piano Analytics Measurements API.
Standard library only (Python 3.8+).

Usage:
    # Validate without sending (put --dry-run first, see SKILL.md allowed-tools)
    python3 import_measurements.py --dry-run --region eu --scope site \
        --granularity day --value-keys clicks,impressions --batch --input data.ndjson

    # Import: same command without --dry-run. Use --input - for stdin.

Authentication: PA_API_KEY environment variable, or --proxy-auth when a proxy
adds the x-api-key header (Claude Code cloud network secrets).

Exit codes:
    0  accepted by the API (or valid, with --dry-run)
    1  invalid input, nothing sent
    2  wrong arguments or missing API key, nothing sent
    3  request failed, records rejected, or result could not be confirmed
"""

import argparse
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime

ENDPOINTS = {
    "eu": "https://analytics-api-eu.piano.io/import/v1/measurements",
    "us": "https://analytics-api-us.piano.io/import/v1/measurements",
    "ap": "https://analytics-api-ap.piano.io/import/v1/measurements",
}

# API size limits
RECORD_MAX_BYTES = 100 * 1024
BATCH_MAX_BYTES = 1024 ** 3

# Documented volume limits: (records, window)
VOLUME_LIMITS = {
    "minute": (140_000, "day"),
    "hour": (24_000, "day"),
    "day": (100_000, "day"),
    "month": (100_000, "month"),
}

DATE_FORMATS = ("%Y-%m-%d", "%Y%m%d")
PERIOD_FORMATS = {
    "minute": ("%Y-%m-%dT%H:%M:00",),
    "hour": ("%Y-%m-%dT%H:%M:00",),
    "day": DATE_FORMATS,
    "month": DATE_FORMATS,
}

# From https://docs.piano.io/en/analytics/measurements_.md
BLOCKED_PROPERTIES = frozenset("""
event_time event_time_utc hit_time_utc device_timestamp_utc visit_id visit_time
visitor_id app_sessionid av_session_id av_session_time av_session_time_utc
rm_session_id transaction_id cart_id user_id event_id av_duration
av_cursor_difference page_duration event_duration event_position visit_duration
visit_page_views visit_sales rm_last_duration av_buffer_duration
av_content_duration page_position src_url src_url_full rm_content_duration
av_playback_duration av_rebuffer_duration rm_playback_duration
av_buffer_total_duration av_content_duration_range av_playback_total_duration
av_rebuffer_total_duration av_session_content_duration date date_week
date_yearofweek date_month date_day date_year date_monthnumber date_daynumber
date_firstdateofweek date_firstdateofmonth event_second visit_second evo_second
event_minute visit_minute evo_minute event_hour visit_hour evo_hour evo_day
""".split())

# Seconds without network activity. Generous because large batches take time to process.
REQUEST_TIMEOUT = 120
# Retrying is safe: re-sending a record overwrites it.
MAX_ATTEMPTS = 3
RETRY_STATUSES = {429, 500, 502, 503, 504}
MAX_ERRORS_SHOWN = 20


def fail(message, code):
    print(f"Error: {message}", file=sys.stderr)
    sys.exit(code)


def reject_constant(name):
    raise ValueError(f"{name} is not valid JSON")


def is_number(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def valid_period(value, granularity):
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        return False
    text = str(value)
    for fmt in PERIOD_FORMATS[granularity]:
        try:
            # The round trip rejects unpadded dates that strptime tolerates
            if datetime.strptime(text, fmt).strftime(fmt) == text:
                return True
        except ValueError:
            pass
    return False


def validate_record(record, granularity, scope, value_keys):
    if not isinstance(record, dict):
        return ["must be a JSON object (use --batch with NDJSON for several records)"]
    errors = []

    if not isinstance(record.get("key"), str) or not record["key"]:
        errors.append("'key' must be a non-empty string")

    periods = [f for f in ("period", "period_utc") if f in record]
    if len(periods) != 1:
        errors.append("exactly one of 'period' or 'period_utc' is required")
    for field in periods:
        if not valid_period(record[field], granularity):
            errors.append(f"'{field}' {record[field]!r} is not a valid {granularity} period")

    values = record.get("values")
    if not isinstance(values, dict) or not values:
        errors.append("'values' must be a non-empty object")
    else:
        for name, value in values.items():
            if not is_number(value):
                errors.append(f"value '{name}' must be a finite number, got {value!r}")
        if value_keys is not None:
            missing = sorted(value_keys - set(values))
            unknown = sorted(set(values) - value_keys)
            if missing:
                errors.append(f"missing value keys {missing} (send 0 if there is no data)")
            if unknown:
                errors.append(f"unexpected value keys {unknown}")

    properties = record.get("properties", {})
    if not isinstance(properties, dict):
        errors.append("'properties' must be an object")
    else:
        blocked = sorted(BLOCKED_PROPERTIES & set(properties))
        if blocked:
            errors.append(f"blocked properties {blocked}")

    site_id = record.get("site_id")
    if scope == "site" and (not isinstance(site_id, int) or isinstance(site_id, bool)):
        errors.append("'site_id' must be an integer for site scope")
    if scope == "org" and "site_id" in record:
        errors.append("'site_id' must be absent for org scope")

    return errors


def identity(record):
    """Fields that identify a data point; a later record with the same ones overwrites it."""
    return json.dumps(
        [record.get(f) for f in ("key", "period", "period_utc", "site_id")]
        + [record.get("properties") or {}],
        sort_keys=True,
    )


def parse_and_validate(raw, batch, granularity, scope, value_keys):
    """Return (records, errors)."""
    if batch:
        chunks = [(f"line {n}", c) for n, c in enumerate(raw.split("\n"), 1) if c.strip()]
    else:
        chunks = [("record", raw)] if raw.strip() else []
    if not chunks:
        return [], ["input contains no records"]

    records, errors, seen = [], [], {}
    for label, text in chunks:
        try:
            record = json.loads(text, parse_constant=reject_constant)
        except ValueError as e:
            errors.append(f"{label}: invalid JSON: {e}")
            continue
        if len(encode(record)) > RECORD_MAX_BYTES:
            errors.append(f"{label}: exceeds 100 KB")
        # Without an explicit list, every record must match the first one
        if value_keys is None and isinstance(record, dict):
            if isinstance(record.get("values"), dict) and record["values"]:
                value_keys = set(record["values"])
        problems = validate_record(record, granularity, scope, value_keys)
        errors.extend(f"{label}: {p}" for p in problems)
        if not problems:
            point = identity(record)
            if point in seen:
                errors.append(f"{label}: duplicates {seen[point]} and would overwrite it")
            else:
                seen[point] = label
        records.append(record)
    return records, errors


def encode(record):
    return json.dumps(record, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def post(url, body, content_type, api_key):
    """POST with retries. Return (status, response text)."""
    headers = {"Content-Type": content_type}
    if api_key:
        headers["x-api-key"] = api_key
    for attempt in range(1, MAX_ATTEMPTS + 1):
        request = urllib.request.Request(url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as response:
                return response.status, response.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            problem = f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')}"
            retry = e.code in RETRY_STATUSES
        except OSError as e:  # includes URLError and timeouts
            problem = f"request failed: {e}"
            retry = True
        if not retry or attempt == MAX_ATTEMPTS:
            fail(problem, 3)
        delay = 2 ** attempt
        print(f"{problem}. Retrying in {delay}s.", file=sys.stderr)
        time.sleep(delay)


def check_response(status, text, expected):
    """Return (ok, message). A 2xx status alone does not prove records were stored."""
    if not text.strip():
        return True, (
            f"Accepted (HTTP {status}, empty response) but not confirmed per record. "
            "Check the data in Data Query."
        )
    try:
        body = json.loads(text)
        metadata = body.get("metadata") or {}
        rejected = metadata.get("errors") or len(body.get("errors") or [])
        successes = metadata.get("successes")
    except (ValueError, AttributeError, TypeError):
        return False, f"Could not read the response (HTTP {status}): {text}"
    if rejected:
        return False, f"{rejected} of {expected} records rejected: {text}"
    if successes is None:
        return False, f"Response does not confirm the import (HTTP {status}): {text}"
    if successes != expected:
        return False, f"Sent {expected} records but the API confirmed {successes}: {text}"
    return True, f"Imported {successes} records: {text}"


def main():
    parser = argparse.ArgumentParser(description="Import measurements into Piano Analytics")
    parser.add_argument("--dry-run", action="store_true", help="validate without sending")
    parser.add_argument("--region", required=True, choices=sorted(ENDPOINTS))
    parser.add_argument("--scope", required=True, choices=["org", "site"])
    parser.add_argument("--granularity", required=True, choices=list(PERIOD_FORMATS))
    parser.add_argument("--value-keys",
                        help="comma-separated value keys configured for the measurement")
    parser.add_argument("--input", required=True, help="file path, or '-' for stdin")
    parser.add_argument("--batch", action="store_true", help="input is NDJSON")
    parser.add_argument("--proxy-auth", action="store_true",
                        help="send no key; a proxy adds the x-api-key header")
    args = parser.parse_args()

    try:
        if args.input == "-":
            raw = sys.stdin.read()
        else:
            with open(args.input, encoding="utf-8-sig") as f:
                raw = f.read()
    except (OSError, UnicodeDecodeError) as e:
        fail(f"cannot read input: {e}", 1)

    value_keys = None
    if args.value_keys:
        value_keys = {k.strip() for k in args.value_keys.split(",") if k.strip()}
    records, errors = parse_and_validate(
        raw, args.batch, args.granularity, args.scope, value_keys)
    if errors:
        print(f"Validation failed with {len(errors)} error(s). Nothing was sent.", file=sys.stderr)
        for error in errors[:MAX_ERRORS_SHOWN]:
            print(f"  - {error}", file=sys.stderr)
        if len(errors) > MAX_ERRORS_SHOWN:
            print(f"  ... and {len(errors) - MAX_ERRORS_SHOWN} more", file=sys.stderr)
        sys.exit(1)

    body = b"\n".join(encode(r) for r in records)
    if len(body) > BATCH_MAX_BYTES:
        fail("payload exceeds 1 GB; split it", 1)

    print(f"Validated {len(records)} records.")
    limit, window = VOLUME_LIMITS[args.granularity]
    if len(records) > limit:
        print(f"Warning: over the documented limit of {limit} records per {window} for "
              f"{args.granularity} granularity. Consider splitting the import.", file=sys.stderr)
    if args.dry_run:
        print("Dry run: no data sent.")
        return

    api_key = None
    if not args.proxy_auth:
        api_key = os.environ.get("PA_API_KEY")
        if not api_key:
            fail("PA_API_KEY is not set", 2)

    url = ENDPOINTS[args.region] + ("/batch" if args.batch else "")
    content_type = "application/x-ndjson" if args.batch else "application/json"
    status, text = post(url, body, content_type, api_key)
    ok, message = check_response(status, text, len(records))
    if not ok:
        fail(message, 3)
    print(message)


if __name__ == "__main__":
    main()
