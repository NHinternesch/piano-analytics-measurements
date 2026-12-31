# Automating Measurement Imports

## Available options

| Option | Runs | Needs |
|--------|------|-------|
| Reusable script | By hand, whenever needed | A computer with Python and the API key |
| Claude Code cloud scheduled task (`/schedule`) | Unattended, at most once per hour | A claude.ai account with scheduled tasks; can use connectors and handle sources that need judgment |
| GitHub Actions | Unattended, on a cron schedule | A GitHub repository and a repository secret |
| Cron job | Unattended, at any interval | A computer or server that is always on |

Show the user these options and let them choose. Other schedulers, such as AWS Lambda or an ETL tool, work too if they meet the requirements below.

## Requirements for every option

- Use `import_measurements.py` for sending where possible. It exits non-zero on failed, rejected or unconfirmed imports, so the job fails visibly. Do not hide its exit code with `|| true` or a pipe.
- The skill folder does not exist on other machines. Copy the script into the automation repository, or for a cloud scheduled task without a repository, put a compact script in the prompt.
- Re-import a rolling window (for example the last 3 days) when the source delivers late data. Overwriting makes this safe.
- Set the time zone explicitly when calculating dates.
- Keep keys in a secret store and make sure failures notify someone.

## GitHub Actions

Store `PA_API_KEY` as a repository secret. Cron times are in UTC unless configured otherwise.

```yaml
name: Import measurements
on:
  schedule:
    - cron: "15 5 * * *"
  workflow_dispatch:
permissions:
  contents: read
jobs:
  import:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v4  # use the current major version
      - run: python3 build_payload.py > "$RUNNER_TEMP/payload.ndjson"
      - run: >
          python3 import_measurements.py --region eu --scope site --granularity day
          --value-keys clicks,impressions --batch --input "$RUNNER_TEMP/payload.ndjson"
        env:
          PA_API_KEY: ${{ secrets.PA_API_KEY }}
```

`build_payload.py` stands for the source-specific script to write.

## Cron job

Cron does not load the shell profile, so the wrapper script must fetch the key from a secret store. Use absolute paths, log output, and alert on a non-zero exit code.

## Claude Code cloud scheduled task

Created with `/schedule`; formerly called routines. In research preview, so check the [current docs](https://code.claude.com/docs/en/routines) before setting one up.

- **Frequency:** at most once per hour.
- **API key:** do not use environment variables, since anyone using the environment can read them. In an Anthropic-hosted environment, the user adds a [network secret](https://code.claude.com/docs/en/cloud-environments#add-network-secrets) at claude.ai/code:
  - Host: the regional API host, for example `analytics-api-eu.piano.io`
  - Header: `x-api-key`, with no prefix
- **Import command:** add `--proxy-auth`, because the key is attached outside the session and `PA_API_KEY` is not set there.
- **Network access:** hosts listed on a network secret are normally reachable. Other source APIs must be added under **Allowed domains**.
- **Prompt:** must be self-contained, because nobody is there to answer. Include the measurement key, region, scope, granularity, value keys, site ID, source, transformation rules, date window and import command. State that this import is authorized, and what to do on failure.
- **Repository:** optional. Without one, put a complete, tested script in the prompt and tell the task to run it unchanged. It must exit non-zero unless the API confirms every record.

Network secrets are not available in self-hosted environments or with customer-managed encryption keys.
