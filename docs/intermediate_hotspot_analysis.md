# Intermediate Layer Hotspot Analysis

The intermediate hotspot workflow is a manually triggered architecture review
for the dbt project. It inspects dbt SQL, YAML metadata, tests, manifest
lineage, and lightweight DuckDB metadata, then produces a structured register of
candidate architecture hotspots for human review.

It does not create models, modify SQL or YAML, retire models, change
materializations, run recommendations, or participate in `dbt build`, CI, or any
scheduled production workflow.

## Manual Command

From the repository root:

```powershell
python -m marginguard.hotspot_analysis
```

Useful options:

```powershell
python -m marginguard.hotspot_analysis --no-sheets
python -m marginguard.hotspot_analysis --skip-dbt-parse
python -m marginguard.hotspot_analysis --artifacts-dir artifacts/hotspot_analysis
```

The command is intentionally manual. Nothing in the normal production dbt
pipeline invokes it.

## Configuration

Google Sheets sync is optional. Local JSON artifacts are always written first.
The default command attempts Sheets sync when `MG_HOTSPOT_SPREADSHEET_ID` is
configured, or when `MG_HOTSPOT_SYNC_SHEETS` is enabled.

Environment variables:

| Variable | Required | Purpose |
| --- | --- | --- |
| `MG_HOTSPOT_SYNC_SHEETS` | No | Set to `1`, `true`, or `yes` to attempt Sheets sync by default. |
| `MG_HOTSPOT_SPREADSHEET_ID` | Yes for sync | Target Google spreadsheet ID. |
| `MG_HOTSPOT_GOOGLE_CREDENTIALS` | Usually | Path to a Google service-account JSON file. If omitted, application-default credentials are attempted. |
| `MG_HOTSPOT_CURRENT_REVIEW_TAB` | No | Defaults to `Current Review`. |
| `MG_HOTSPOT_ANALYSIS_RUNS_TAB` | No | Defaults to `Analysis Runs`. |
| `MG_HOTSPOT_CANDIDATE_HISTORY_TAB` | No | Defaults to `Candidate History`. |

Install the optional Google dependency set before syncing:

```powershell
pip install -e ".[sheets]"
```

Authenticate either by setting `MG_HOTSPOT_GOOGLE_CREDENTIALS` to a
service-account file that has access to the spreadsheet, or by configuring
Google application-default credentials for the same scopes.

## Inspected Context

The runner gathers:

* staging, intermediate, and mart SQL under `marginguard_analytics/models`;
* dbt YAML metadata, descriptions, and tests;
* `target/manifest.json`, generating it with `dbt parse` if missing unless
  `--skip-dbt-parse` is used;
* lightweight local DuckDB relation metadata where `data/marginguard.duckdb` is
  available.

If warehouse metadata, dbt parsing, or manifest context is unavailable, the
analysis continues and records the limitation in the artifact.

## Generated Artifacts

Each run creates a unique `analysis_run_id` and writes:

* `analysis_result.json`, the canonical machine-readable output;
* `candidate_register.json`, the current run candidate list;
* `summary.md`, a concise human-readable review summary.

Artifacts are stored under:

```text
artifacts/hotspot_analysis/<analysis_run_id>/
```

Generated artifacts are git-ignored.

## Google Sheet Tabs

`Current Review` is replaced with the latest candidate register, one candidate
per row. Machine-generated columns are refreshed, while `reviewer_decision` and
`reviewer_notes` are preserved when the same `candidate_id` can be matched from
the existing sheet.

`Analysis Runs` appends one row per execution with run metadata, counts, status,
and missing context.

`Candidate History` appends one row per candidate per run. Historical rows are
never overwritten. This first version uses run-based snapshot history keyed by
`analysis_run_id + candidate_id`, not an SCD Type 2 table.

If Google Sheets synchronization fails, the local analysis remains valid and the
command reports the sync warning. A Sheets-sync failure exits with code `2`;
analysis failure exits with code `1`.

## End-to-End Example

```powershell
$env:MG_HOTSPOT_SYNC_SHEETS='1'
$env:MG_HOTSPOT_SPREADSHEET_ID='your-spreadsheet-id'
$env:MG_HOTSPOT_GOOGLE_CREDENTIALS='C:\path\to\service-account.json'
python -m marginguard.hotspot_analysis
```

Review the latest findings in the `Current Review` tab. Add human decisions in
`reviewer_decision` and context in `reviewer_notes`. Future runs preserve those
fields when a candidate can be matched by stable `candidate_id`.
