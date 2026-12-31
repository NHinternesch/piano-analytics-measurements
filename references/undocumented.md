# What the live docs don't cover

Field experience, not official documentation. If the live docs disagree, trust them.

## GUI

- Open https://analytics.piano.io/datamanagement/#/data-model/measurements/list/ (or sidebar > **Settings** > **Data Management** > **Measurements**).
- The measurement key cannot be changed after creation.
- Metric keys get the prefix `m_` automatically: enter `price_usd`, query `m_price_usd`.
- Time aggregation: Sum, Average, Median or Last value. Property aggregation: Sum, Average or Median. Sum is wrong for prices, rates and positions.
- Status changes from "Waiting for metric" to **Validated** once a metric is associated.

## API responses

- **HTTP 200:** can still contain rejected records, so check `metadata.errors`: `{"errors":[],"metadata":{"successes":7,"errors":0,"requestId":"..."}}`
- **HTTP 204, empty:** accepted, but not confirmed per record.

## Troubleshooting

| Symptom | Check |
|---------|-------|
| Accepted, but no data visible | Measurement key and value keys match the configuration exactly; every configured value key is in the payload and linked to a metric; site ID, date and region; cache (up to 60 minutes) |
| Data only appears when all properties are selected | The metric's property aggregation |
| Old value after a correction | Cache, or the properties differ from the original record |
| HTTP 401 or 403 | Key format `ACCESSKEY_SECRETKEY`, region, the user's data rights |
| HTTP 429 | Volume limits; split the import |
