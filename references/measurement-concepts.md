# Piano Analytics Measurements — Concepts & Configuration

## What Are Measurements?

A data import feature that lets you bring numerical, time-linked, aggregated data from any external source into Piano Analytics for unified reporting and cross-analysis with your web analytics data.

**Three rules** — measurement data must be:
1. **Numerical** — quantifiable values (counts, rates, amounts)
2. **Time-linked** — associated with a specific time period
3. **Aggregated** — global/aggregate data, not individual user-level

Measurements are not for user-level enrichment — use DMP for that.

## Structural Components

### Measurement

- **Display Label** — name in the interface
- **Description** — what the measurement tracks
- **Scope** — Organization (replicated across sites) or Site (varies per site)
- **Category** — optional grouping
- **Granularity** — Minute, Hour, Day, or Month
- **Measurement Key** — snake_case API identifier, **cannot be changed after creation**

### Metrics (Values)

Each measurement can have multiple metrics. Each has:
- **Display Label** — name in the interface
- **Metric Key** — GUI auto-prefixes with `m_`. Enter only the suffix. In API/Data Query, use the full key.
- **Display Type** — Integer, Decimal, Currency, Duration, DurationMs, Percent
- **Precision** — 0-4 decimal digits
- **Time Aggregation** — Sum, Avg, Median, or Last value
- **Property Aggregation** — Sum, Avg, or Median
- **Visibility** — Private (creator-only) or Public (organization-wide)

### Properties (Dimensions)

Enable cross-analysis:
- **Standard** — existing PA dimensions (country, device_type, etc.)
- **Custom** — user-defined, including array-type for multi-value

## GUI Walkthrough

### Navigate to Measurements

**Direct URL:**
```
https://analytics.piano.io/datamanagement/#/data-model/measurements/list/
```

**Fallback navigation:**
1. Go to `https://analytics.piano.io/` and sign in
2. Hover over the narrow icon strip on the far left to open the sidebar
3. Click the **Settings** tab at the top of the sidebar
4. Click **Data Management**
5. Click **Measurements** in the left nav

### Create a Measurement

1. Click the **"+"** button at the top of the Measurements list
2. In the "Create a Measurement" panel, fill in **Metadata**:
   - Display name, Description, Level (Org/Site), Categories, Granularity
3. Fill in **Configuration** (same panel, below):
   - Measurement key (snake_case, permanent)
   - Value key (first metric identifier; add more with "+")
4. Click **Save**

### Add Associated Metrics

After saving, the panel shows the measurement details:

1. Click **Associated metrics** tab
2. Click **"+"** to add a metric
3. Fill in: Display name, Metric key (suffix only — `m_` auto-added), Display type, Precision, Time aggregation, Properties aggregation, Visibility
4. Click **Save metric**
5. Repeat for additional metrics

Once a metric is associated, the status changes from "Waiting for metric" to **Validated**.

## Use Cases

- Search Console data — impressions, clicks, position by page/keyword/device
- Social media metrics — followers, engagement rates across platforms
- Podcast analytics — streams, downloads by platform
- Sales & revenue — targets, actuals, forecasts from CRM systems
- Weather data — temperature, conditions correlated with traffic
- Email campaigns — sends, opens, clicks
- Offline metrics — foot traffic, POS transactions
- Historical imports — migrating data from other analytics platforms
- Ad campaign performance — spend, impressions, conversions
- Financial data — stock indices, exchange rates, market indicators

## Design Process

1. **Metrics** — what numerical values to track?
2. **Dimensions** — what properties enable meaningful cross-analysis?
3. **Granularity** — how frequently does the data change?
4. **Scope** — organization-wide or site-specific?
5. **Harmonize** — map source values to PA conventions
6. **Automate** — one-off, manual, scheduled, or fully automated?

## Data Availability

**Appears in:** Explorer, Data Query, Workspaces, anywhere configured properties exist

**Does NOT appear in:** Data Flow, Data Sharing
