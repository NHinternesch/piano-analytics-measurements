# Piano Analytics Measurements API Reference

## Endpoints

| Region | Single Import | Batch Import |
|--------|--------------|-------------|
| EU | `https://analytics-api-eu.piano.io/import/v1/measurements` | `.../measurements/batch` |
| US | `https://analytics-api-us.piano.io/import/v1/measurements` | `.../measurements/batch` |
| AP | `https://analytics-api-ap.piano.io/import/v1/measurements` | `.../measurements/batch` |

## Authentication

Single header on every request:
```
x-api-key: <ACCESSKEY>_<SECRETKEY>
```
Keys are in Piano Analytics under Settings > API Keys. Store as `PA_API_KEY` environment variable.

## Payload Format

### Single Import (`Content-Type: application/json`)

```json
{
  "key": "my_measurement",
  "period": "2024-01-15",
  "values": {"metric_a": 5000, "metric_b": 250},
  "properties": {"dimension_1": "value_1"},
  "site_id": 123456
}
```

### Batch Import (`Content-Type: application/x-ndjson`)

One JSON object per line, no outer array:
```
{"key":"my_measurement","period":"2024-01-15","values":{"metric_a":5000},"properties":{"dimension_1":"value_1"},"site_id":123}
{"key":"my_measurement","period":"2024-01-16","values":{"metric_a":4800},"properties":{"dimension_1":"value_1"},"site_id":123}
```

## Required Parameters

| Parameter | Required | Type | Details |
|-----------|----------|------|---------|
| `key` | Yes | String | Measurement key from configuration |
| `period` or `period_utc` | Yes (exactly one) | String | Timestamp — format depends on granularity |
| `values` | Yes | Object | Value key to number pairs |
| `properties` | No | Object | Dimension key-value pairs for cross-analysis |
| `site_id` | Conditional | Integer | Required for site-scoped, omit for org-scoped |

## Period Format

| Granularity | Format | Example |
|-------------|--------|---------|
| Minute | `YYYY-MM-DDTHH:MM:00` | `2024-01-15T14:30:00` |
| Hour | `YYYY-MM-DDTHH:MM:00` | `2024-01-15T14:00:00` |
| Day | `YYYY-MM-DD` | `2024-01-15` |
| Month | `YYYY-MM-DD` | `2024-01-01` |

`period` = local time, `period_utc` = UTC. Exactly one required.

## Limits

| Constraint | Limit |
|------------|-------|
| Single JSON body | 100 KB |
| NDJSON total payload | 1 GB |
| NDJSON per line | 100 KB |

| Granularity | Rate Limit | Daily Limit |
|-------------|-----------|-------------|
| Minute | 100/min | 140,000/day |
| Hour | 1,000/hour | 24,000/day |
| Day | — | 100,000/day |
| Month | — | 100,000/month |

## Data Correction

Re-submitting for the same key + period + properties combination overwrites previous values. Updates may take up to 60 minutes to appear (hourly cache).

## Blacklisted Properties

Cannot be used: `visit_id`, `visitor_id`, `user_id`, `transaction_id`, `event_time`, `date_daynumber`, and other temporal/user-level dimensions.

## Response Format

Successful import (HTTP 200):
```json
{"errors":[],"metadata":{"successes":7,"errors":0,"requestId":"..."}}
```
A 200 can still contain partial failures — always check `metadata.errors`.

## curl Examples

### Single import
```bash
curl -s -X POST "https://analytics-api-eu.piano.io/import/v1/measurements" \
  -H "Content-Type: application/json" \
  -H "x-api-key: ${PA_API_KEY}" \
  -d '{"key":"my_measurement","period":"2024-01-15","values":{"metric_a":100},"site_id":123456}'
```

### Batch import
```bash
curl -s -X POST "https://analytics-api-eu.piano.io/import/v1/measurements/batch" \
  -H "Content-Type: application/x-ndjson" \
  -H "x-api-key: ${PA_API_KEY}" \
  --data-binary @payload.ndjson
```

## Import Script

```bash
# Batch import (recommended)
python scripts/import_measurements.py --region eu --input payload.ndjson --batch

# Dry run (validate without sending)
python scripts/import_measurements.py --region eu --input payload.ndjson --batch --dry-run

# Single import
python scripts/import_measurements.py --region eu --input payload.json

# From stdin
cat payload.ndjson | python scripts/import_measurements.py --region eu --batch --input -
```
