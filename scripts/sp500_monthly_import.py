#!/usr/bin/env python3
"""
Monthly S&P 500 import for Piano Analytics.

Fetches the previous full month of daily closing prices from Yahoo Finance
and imports them as a measurement into Piano Analytics.

Usage:
    python sp500_monthly_import.py

Requires:
    PA_API_KEY environment variable (or set in ~/.zshrc)
"""

import json
import os
import sys
import urllib.request
import urllib.error
from datetime import datetime, timezone, timedelta


def get_previous_month_range():
    today = datetime.now(tz=timezone.utc)
    first_of_this_month = today.replace(day=1)
    last_of_prev_month = first_of_this_month - timedelta(days=1)
    first_of_prev_month = last_of_prev_month.replace(day=1)
    return first_of_prev_month.strftime("%Y-%m"), first_of_prev_month, last_of_prev_month


def fetch_sp500(month_prefix, start_date, end_date):
    url = "https://query2.finance.yahoo.com/v8/finance/chart/%5EGSPC?range=3mo&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    resp = urllib.request.urlopen(req)
    data = json.loads(resp.read())

    result = data["chart"]["result"][0]
    timestamps = result["timestamp"]
    closes = result["indicators"]["quote"][0]["close"]

    records = []
    for ts, close in zip(timestamps, closes):
        if close is None:
            continue
        day = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")
        if not day.startswith(month_prefix):
            continue
        records.append({
            "key": "sp500_index",
            "period": day,
            "values": {"close": round(close, 2)},
        })

    return records


def import_to_pa(records, api_key):
    endpoint = "https://analytics-api-eu.piano.io/import/v1/measurements/batch"
    ndjson = "\n".join(json.dumps(r) for r in records).encode("utf-8")

    req = urllib.request.Request(endpoint, data=ndjson, headers={
        "Content-Type": "application/x-ndjson",
        "x-api-key": api_key,
    }, method="POST")

    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    api_key = os.environ.get("PA_API_KEY")
    if not api_key:
        print("Error: PA_API_KEY not set", file=sys.stderr)
        sys.exit(1)

    month_prefix, start, end = get_previous_month_range()
    print(f"Importing S&P 500 closing prices for {month_prefix}...")

    records = fetch_sp500(month_prefix, start, end)
    if not records:
        print(f"No trading data found for {month_prefix}.")
        sys.exit(0)

    print(f"Found {len(records)} trading days.")
    result = import_to_pa(records, api_key)
    successes = result.get("metadata", {}).get("successes", 0)
    errors = result.get("metadata", {}).get("errors", 0)
    print(f"Import complete: {successes} successes, {errors} errors.")


if __name__ == "__main__":
    main()
