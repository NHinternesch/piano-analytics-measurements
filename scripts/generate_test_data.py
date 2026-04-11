#!/usr/bin/env python3
"""
Generate test measurement data for Piano Analytics.

Produces valid JSON or NDJSON payloads that can be piped directly
into import_measurements.py or saved to a file.

Usage:
    # Generate 10 daily records as NDJSON
    python generate_test_data.py --key weather --granularity day \
        --values temperature,humidity --count 10 --format ndjson

    # Generate with properties
    python generate_test_data.py --key gsc_data --granularity day \
        --values impressions,clicks --properties device:desktop,mobile,tablet \
        --count 5 --site-id 123456

    # Generate a single JSON record
    python generate_test_data.py --key test_metric --granularity hour \
        --values score --count 1 --format json

    # Generate and pipe directly to import
    python generate_test_data.py --key test --granularity day \
        --values val1 --count 5 --format ndjson | \
        python import_measurements.py --region eu --batch --input -
"""

import argparse
import json
import random
import sys
from datetime import datetime, timedelta


def generate_period(granularity, base_date, offset):
    if granularity == "month":
        d = base_date.replace(day=1) - timedelta(days=30 * offset)
        return d.strftime("%Y-%m-%d")
    elif granularity == "day":
        d = base_date - timedelta(days=offset)
        return d.strftime("%Y-%m-%d")
    elif granularity == "hour":
        d = base_date - timedelta(hours=offset)
        return d.strftime("%Y-%m-%dT%H:00:00")
    elif granularity == "minute":
        d = base_date - timedelta(minutes=offset)
        return d.strftime("%Y-%m-%dT%H:%M:00")


def generate_records(key, granularity, value_keys, property_spec, count, site_id):
    base_date = datetime.now().replace(second=0, microsecond=0)
    records = []

    # Parse property spec: "device:desktop,mobile,tablet;country:US,UK,DE"
    properties_options = {}
    if property_spec:
        for prop in property_spec.split(";"):
            prop_name, values_str = prop.split(":")
            properties_options[prop_name.strip()] = [v.strip() for v in values_str.split(",")]

    # Generate combinations or iterate
    if properties_options:
        prop_keys = list(properties_options.keys())
        prop_values_lists = [properties_options[k] for k in prop_keys]

        # Generate records cycling through property combinations
        combo_index = 0
        combos = _cartesian(prop_values_lists)

        for i in range(count):
            period = generate_period(granularity, base_date, i)
            for combo in combos:
                props = dict(zip(prop_keys, combo))
                values = {vk: round(random.uniform(1, 1000), 2) for vk in value_keys}
                record = {"key": key, "period": period, "values": values, "properties": props}
                if site_id:
                    record["site_id"] = site_id
                records.append(record)
    else:
        for i in range(count):
            period = generate_period(granularity, base_date, i)
            values = {vk: round(random.uniform(1, 1000), 2) for vk in value_keys}
            record = {"key": key, "period": period, "values": values}
            if site_id:
                record["site_id"] = site_id
            records.append(record)

    return records


def _cartesian(lists):
    if not lists:
        return [()]
    result = [()]
    for pool in lists:
        result = [x + (y,) for x in result for y in pool]
    return result


def main():
    parser = argparse.ArgumentParser(description="Generate test measurement data")
    parser.add_argument("--key", required=True, help="Measurement key")
    parser.add_argument("--granularity", required=True, choices=["minute", "hour", "day", "month"])
    parser.add_argument("--values", required=True, help="Comma-separated metric key names")
    parser.add_argument("--properties", default=None,
                        help="Property spec: 'name:val1,val2;name2:val3,val4'")
    parser.add_argument("--count", type=int, default=10, help="Number of time periods to generate")
    parser.add_argument("--site-id", type=int, default=None, help="Site ID for site-scoped measurements")
    parser.add_argument("--format", choices=["json", "ndjson"], default="ndjson", help="Output format")
    args = parser.parse_args()

    value_keys = [v.strip() for v in args.values.split(",")]
    records = generate_records(args.key, args.granularity, value_keys, args.properties, args.count, args.site_id)

    if args.format == "ndjson":
        for record in records:
            print(json.dumps(record))
    else:
        if len(records) == 1:
            print(json.dumps(records[0], indent=2))
        else:
            print(json.dumps(records, indent=2))

    print(f"\nGenerated {len(records)} records.", file=sys.stderr)


if __name__ == "__main__":
    main()
