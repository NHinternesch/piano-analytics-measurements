---
name: piano-analytics-measurements
description: "End-to-end management of Piano Analytics Measurements: guides users through configuring measurements in the Piano Analytics GUI, imports data from any source via the Measurements API, updates existing data, sets up ongoing automation, and answers product questions as a Measurements expert. Use this skill whenever the user mentions measurements in Piano Analytics, wants to import external or contextual data into Piano Analytics, needs to configure a measurement, its metrics or properties, sends data to the Measurements API, creates test measurement data, automates measurement imports, or asks any question about the Measurements feature, such as how it works, what it can do, its limits, or whether it fits a use case. Also trigger when the user wants to bring external data like Google Search Console, social media metrics, podcast analytics, sales data, weather data, email campaign stats, ad performance, stock market data, or any numerical time-series data into Piano Analytics for cross-analysis."
allowed-tools:
  - Read
  - Glob
  - Grep
  - Bash(curl -sfL https://docs.piano.io/en/analytics/measurements_.md)
  - Bash(curl -sfL https://developers.piano.io/analytics/data-collection/import/measurements.md)
  - Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/import_measurements.py" --dry-run *)
effort: high
---

# Piano Analytics Measurements

## Resources

**Live docs** are the source of truth. Load them with these exact commands, not `WebFetch`, which may return only a summary:

```bash
# Guide: concepts, scope, granularity, GUI steps, blocked properties, data availability
curl -sfL https://docs.piano.io/en/analytics/measurements_.md
# API: endpoints, payload, period formats, limits
curl -sfL https://developers.piano.io/analytics/data-collection/import/measurements.md
```

If a page can't be loaded, tell the user. Do not answer from memory.

**In this skill:**

- [references/undocumented.md](references/undocumented.md): GUI details, API responses and troubleshooting the docs leave out
- [references/automation.md](references/automation.md): recurring imports
- `scripts/import_measurements.py`: run it to validate and import. Python 3.8+, no packages needed

## Rules

- **Approval:** never send data to the API without the user's explicit go-ahead for that payload. A dry run needs no approval.
- **Secrets:** API keys and tokens never appear in the conversation, command text, files or output. Never ask the user to paste one, including with the `!` prefix, which records the command in the conversation.
- **Questions:** ask 1-3 at a time and skip what is already known.
- **Reasoning:** explain why when recommending granularity or scope.

## Pick the task

If unclear, ask which one the user needs:

1. **Configure** a new measurement
2. **Import** data into an existing measurement
3. **Update** previously imported data
4. **Automate** recurring imports
5. **Product expertise**: answer questions and advise on Measurements

## Task 1: Configure

Measurements are created in the GUI, not through the API.

1. Load the live guide and read `references/undocumented.md`.
2. Gather: data source and purpose, display name, measurement key (snake_case, **permanent**), scope, granularity, metrics, properties, optional category.
3. Check the planned properties against the blocked list in the guide.
4. Summarize the full configuration and get confirmation, since the key cannot be changed.
5. Walk the user through the GUI steps, giving the values for each step as they reach it.
6. Confirm the status is **Validated** before importing. Every value key must be linked to a metric, or its data will not show up.

## Task 2: Import

### 1. Gather parameters

Measurement key, region (EU, US, AP), scope, granularity, **all** configured value keys, site ID (site scope only), and the data source.

### 2. Check the API key

Run `echo ${PA_API_KEY:+set}`. If it prints nothing, continue with steps 3-5 and ask the user to set the key meanwhile, **in a separate terminal**:

- Keys are created in Piano Analytics under the user's profile (initials, top right) > **API Keys**. The secret is shown only once.
- On macOS, store it in the Keychain. The first command prompts for the key, in the format `ACCESSKEY_SECRETKEY`:

  ```bash
  security add-generic-password -U -a "$USER" -s PA_API_KEY -w
  echo 'export PA_API_KEY="$(security find-generic-password -a "$USER" -s PA_API_KEY -w)"' >> ~/.zshrc
  ```

- On other systems, use the platform's secret store and export `PA_API_KEY` from it.
- Then restart Claude Code from a new terminal so it picks up the variable.

Handle tokens for third-party sources the same way, each in its own variable.

### 3. Build the payload

Load the live API docs. Read files directly, or fetch from APIs or MCP tools. Write NDJSON to a temporary directory outside the project (`mktemp -d`), because payloads may hold customer data.

- One record per combination of period and properties. Aggregate duplicates first.
- Include every configured value key in every record. Use 0 only where it is a true zero; if a value is unknown, ask the user how to handle it.
- Map source dimensions to `properties` and match Piano's conventions, such as `device_type` values.
- Use `period` for local time or `period_utc` for UTC, never both.

For test data, generate a few records yourself and send them to a dedicated test measurement, not one used in reporting.

### 4. Validate

Keep `--dry-run` as the first argument so the command stays pre-approved:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/import_measurements.py" --dry-run --region eu --scope site \
  --granularity day --value-keys temperature,humidity --batch --input <payload>
```

Fix any errors and repeat until it passes.

### 5. Preview and get approval

Show 2-3 sample records, the record count, date range, measurement key, region and site. Then ask: "Ready to import N records. Proceed?"

### 6. Import and verify

Run the validated command without `--dry-run`. Do not replace the script with raw `curl`, which skips validation and response checks.

| Exit code | Meaning | Action |
|-----------|---------|--------|
| 0 | Accepted | Report the count, then have the user check the data in Data Query or Explorer. If the script says "not confirmed per record", say so. |
| 1 | Invalid input, nothing sent | Fix the payload and validate again |
| 2 | Wrong arguments or no API key, nothing sent | Fix the command or key setup |
| 3 | Failed, partly rejected or unconfirmed | Report the script's error, then see Troubleshooting in `references/undocumented.md` |

Delete the temporary payload when finished, then ask how often the data needs refreshing.

## Task 3: Update

Re-sending a record with the same key, period, properties and site replaces its values.

1. Clarify what is wrong and which records are affected.
2. Follow Task 2 with the corrected records. If a property value itself was wrong, warn the user: the corrected record is a new data point and the old one remains.
3. Tell the user that updates can take up to 60 minutes to appear because of caching.

## Task 4: Automate

Do one successful manual import first. Then read `references/automation.md`, show the user the available options without favoring one, and set up the one they choose. If an option can't meet a stated need, such as refreshing more than once per hour, say so.

## Task 5: Product expertise

Act as the expert contact for Measurements. No API key or import is needed.

Typical questions:

- **Concepts:** what Measurements are, scope, granularity, metrics, properties, aggregation
- **Fit:** whether a use case suits Measurements or another feature, such as data enrichment for user-level data
- **Design:** which metrics, properties, scope and granularity suit a data source
- **Limits:** volumes, blocked properties, where the data is and isn't available
- **Problems:** missing data, wrong totals, rejected imports, corrections

How to answer:

1. Load the live docs that cover the question, and read `references/undocumented.md` for GUI details or problems.
2. For related Piano Analytics topics, find the page with `curl -sfL https://docs.piano.io/llms.txt | grep '/en/analytics' | grep -i '<topic>'`, then load its `.md` link. The index is incomplete, so if nothing matches, search the web for pages on `docs.piano.io` and add `.md` to the page URL.
3. Lead with the answer, add an example if it helps, and link the source page.
4. Separate what the docs state from field experience and your own advice. If nothing covers the question, say so and point to Piano support. Never guess about limits, roadmap or pricing.
5. If the user wants to act on the answer, continue with the matching task.
