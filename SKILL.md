---
name: pa-measurements
description: "End-to-end management of Piano Analytics Measurements — guide users through configuring measurements in the Piano Analytics GUI, import data from any source via the Measurements API, update existing data, and set up ongoing automation. Use this skill whenever the user mentions measurements in Piano Analytics, wants to import external or contextual data into Piano Analytics, needs to set up or configure a measurement, configure measurement metrics or properties, send data to the Measurements API, create test measurement data, automate measurement imports, or asks any question about the Piano Analytics Measurements feature. Also trigger when the user wants to bring external data like Google Search Console, social media metrics, podcast analytics, sales data, weather data, email campaign stats, ad performance, stock market data, or any numerical time-series data into Piano Analytics for cross-analysis."
allowed-tools: Read, Write, Bash, Edit, Glob, Grep
effort: high
---

# Piano Analytics Measurements

Manage the full lifecycle of Piano Analytics Measurements: configuration, data import, updates, ongoing automation, and feature expertise.

## Reference Files

Consult as needed during execution:

- `references/api-reference.md` — API endpoints, authentication, payload formats, limits, examples
- `references/measurement-concepts.md` — Feature concepts, GUI walkthrough, use cases

## Bundled Scripts

- `scripts/import_measurements.py` — Single JSON and batch NDJSON imports with validation and dry-run
- `scripts/generate_test_data.py` — Randomized test payloads for any measurement schema

## Authentication

Store the PA API key in the `PA_API_KEY` environment variable. Never write keys to files or display them in output.

### Setup

1. Check: `echo ${PA_API_KEY:+set}` via Bash
2. If not available, try sourcing the shell profile: `source ~/.zshrc 2>/dev/null; echo ${PA_API_KEY:+set}`
3. If still not set, instruct the user to run: `! export PA_API_KEY='<ACCESSKEY>_<SECRETKEY>'`
   - Keys are found in Piano Analytics under Settings > API Keys
   - For persistence: add the export to `~/.zshrc` or `~/.bashrc`

### Executing API Calls

Always attempt to run API calls directly via Bash, sourcing `~/.zshrc` first if needed. If the key is still unavailable, construct the full curl command and have the user execute it via `!`:

```
! curl -s -X POST "https://analytics-api-eu.piano.io/import/v1/measurements/batch" \
  -H "Content-Type: application/x-ndjson" \
  -H "x-api-key: <KEY>" \
  --data-binary @/path/to/payload.ndjson
```

This approach keeps the key in an ephemeral shell process. For scripts that need multiple tokens, chain exports:

```
! export PA_API_KEY='...' && python3 scripts/import_measurements.py --region eu --input payload.ndjson --batch
```

## Workflow Entry Point

Determine which task the user needs. If unclear, ask and present these options:

1. **Configure** a new measurement
2. **Import** data into an existing measurement
3. **Update** previously imported data
4. **Automate** — set up recurring imports
5. **Ask a question** about how Measurements work

---

## Task 1: Configure a New Measurement

Guide the user through creating the measurement in the Piano Analytics GUI, providing the right information at each step.

### Step 1: Gather Inputs

Collect progressively — 1-3 questions at a time:

1. **What data are you importing?** — Understand the source and purpose
2. **Measurement name** — Display label
3. **Measurement key** — snake_case identifier for API calls. Warn: cannot be changed after creation.
4. **Scope** — Organization (same data for all sites) or Site (varies per site, requires `site_id` during import)
5. **Granularity** — Monthly, Daily, Hourly, or Minute. Determines period format and volume limits.
6. **Metrics** — For each value: display label, metric key suffix (GUI auto-prefixes with `m_`), display type (Integer/Decimal/Currency/Duration/Percent), precision, time aggregation (Sum/Average), property aggregation (Sum/Average)
7. **Properties** — Dimensions for cross-analysis (standard PA properties or custom)
8. **Category** — Optional grouping

### Step 2: Walk Through the GUI

Read `references/measurement-concepts.md` for the field-by-field walkthrough.

Direct the user to:

> **https://analytics.piano.io/datamanagement/#/data-model/measurements/list/**
>
> Fallback: https://analytics.piano.io/ > left sidebar > **Settings** tab > **Data Management** > **Measurements**

Guide them through:

1. Click **"+"** to open the Create panel
2. **Metadata**: Display name, Description, Level, Categories, Granularity
3. **Configuration**: Measurement key, Value key(s)
4. **Save**
5. **Associated metrics tab** > **"+"** to add a metric: Display name, Metric key (suffix only — `m_` is auto-added), Display type, Precision, Time aggregation, Properties aggregation, Visibility
6. **Save metric**
7. Status should change from "Waiting for metric" to **"Validated"**

Provide information as the user reaches each step. Confirm creation before proceeding to import.

---

## Task 2: Import Data

Handle any data source, transform it to valid Measurements API payloads, and execute the import seamlessly.

### Step 1: Gather Import Parameters

Collect (skip what is already known from Task 1):

- **Measurement key**
- **Region** — EU, US, or AP
- **Site ID** — Required for site-scoped measurements
- **Data source** — Where the data comes from

### Step 2: Ingest the Data

Flexibly handle whatever the user provides:

| Source | Approach |
|--------|----------|
| **File** (CSV, Excel, JSON, NDJSON) | Read and parse directly |
| **API** (any third-party) | Fetch via curl or Python, using auth tokens as env vars |
| **MCP tool** | Query the relevant MCP, extract the data |
| **Spreadsheet** | Read or have user export, then parse |
| **Manual entry** | User provides values, construct payload |
| **Test data** | Use `scripts/generate_test_data.py` |

For third-party APIs requiring authentication, collect the token from the user and handle it the same way as `PA_API_KEY` — environment variable, never written to disk.

### Step 3: Transform to Measurement Format

Read `references/api-reference.md` for the exact payload spec. Every record must be a JSON object with:

```json
{"key": "<measurement_key>", "period": "<date>", "values": {"<value_key>": <number>}, "site_id": <int>}
```

Transformation checklist:
- Map source fields to value keys in the `values` object
- Map source dimensions to the `properties` object
- Convert dates to the correct period format for the granularity
- Ensure all values are numerical
- Add `site_id` for site-scoped measurements
- Harmonize source values to PA conventions where needed

### Step 4: Preview and Confirm

Before any import:
1. Write the payload to a temporary NDJSON file in the project directory
2. Show the user 2-3 sample records and the total count
3. Ask for approval: "Ready to import N records. Proceed?"

### Step 5: Execute the Import

Try the Bash tool first with the import script or curl. If `PA_API_KEY` is unavailable in the shell, write the NDJSON payload file and construct a `!` command for the user:

```
! export PA_API_KEY='<key>' && curl -s -X POST "<endpoint>/batch" \
  -H "Content-Type: application/x-ndjson" -H "x-api-key: $PA_API_KEY" \
  --data-binary @payload.ndjson
```

Prefer batch NDJSON over single-record imports for any dataset with more than one record.

### Step 6: Confirm

- Report successes and errors from the API response
- A successful response: `{"errors":[],"metadata":{"successes":N,"errors":0}}`
- Suggest verifying in Piano Analytics Explorer
- If errors occurred, diagnose and offer to retry

---

## Task 3: Update Existing Data

Re-importing for the same key + period + properties combination overwrites previous values.

1. Clarify what needs correction
2. Prepare corrected payloads (same process as Task 2)
3. Warn: "Updates may take up to 60 minutes to appear due to cache clearing"
4. Execute and confirm

---

## Task 4: Ongoing Maintenance & Automation

After a successful import, ask how often the data needs refreshing. Propose the appropriate solution:

| Cadence | Solution |
|---------|----------|
| **One-off** | Done — no further action |
| **Manual** | Save a reusable script the user can re-run |
| **Cloud routine** | Use `/schedule` to create a routine that runs on Anthropic-managed infrastructure — supports scheduled (hourly/daily/weekly), API-triggered, and GitHub event-triggered runs. Best for recurring imports that should run unattended even when your machine is off. The routine prompt must be self-contained: include the measurement key, region, site ID, source details, and all parameters this skill would normally ask for interactively. Set `PA_API_KEY` and any source API keys in the routine's cloud environment. |
| **Cron job** | Write a standalone script + crontab entry |
| **GitHub Actions** | Generate a workflow YAML with cron trigger and secrets |
| **Other** | Propose a solution based on what the user describes |

For any automated solution: keep secrets in environment variables or a secrets manager, include error handling and logging, and ensure failures are visible.

---

## Task 5: Feature Expertise

Answer questions about Measurements using the reference files. Common topics:

- What measurements are and when to use them vs. other Piano features
- Scope (org vs. site) and its effect on data visibility
- Granularity selection and volume limits
- Property strategy for cross-analysis
- Where measurement data appears and doesn't appear
- Data correction via re-import
- Schema design for specific use cases

---

## Interaction Style

- **Progressive** — 1-3 questions at a time, not walls of configuration fields
- **Preview before execute** — Always show payload samples and get approval before importing
- **Seamless API execution** — Handle the API call end-to-end; fall back to `!` commands only when env vars are inaccessible
- **Explain why** — When recommending granularity, scope, or automation, explain the reasoning
- **Recover gracefully** — Diagnose errors, suggest fixes, offer to retry
- **Security first** — Keys and tokens in environment variables only, never in files or output
