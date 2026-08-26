# MarginGuard Agent Instructions

## Project Context

MarginGuard is a governed pricing analytics copilot built for a fictional online
grocery-delivery company named ShoppingWheels. ShoppingWheels operates in
Germany, Austria, and the Netherlands and uses frequent promotions,
personalized offers, and a free-delivery subscription model.

The primary business objective is to improve profitability. The project should
help decision-makers understand:

- which promotions generate profitable, repeat customers;
- whether promotions create incremental demand or discount existing demand;
- which customer segments should receive offers;
- which products are poor discount candidates;
- which customers may be abusing promotions; and
- how much margin is lost through promotion abuse, refunds, or poor pricing.

Treat revenue as an input to profitability analysis, not as the final measure of
success. Preserve governance, explainability, and reproducibility when adding
analytics or AI features.

## Repository Structure

- `src/marginguard/` contains the Python package for generating, loading, and
  checking synthetic data.
- `tests/` contains pytest coverage for the synthetic data generator and
  raw/ground-truth data contracts.
- `data/raw/` contains generated observable ShoppingWheels CSV source tables.
- `data/ground_truth/` contains generated hidden answer-key labels for
  evaluation only; do not use these tables in normal analysis.
- `data/marginguard.duckdb` is the local DuckDB database loaded from CSVs.
- `marginguard_analytics/` contains the dbt project.
- `marginguard_analytics/models/staging/` contains source-aligned cleaning and
  standardization models.
- `marginguard_analytics/models/intermediate/` contains reusable joins,
  aggregations, and business logic. If only a folder or YAML shell exists, add
  models intentionally as business logic emerges.
- `marginguard_analytics/models/marts/` is the intended home for business-ready
  facts, dimensions, and decision-focused outputs when that layer exists.
- `docs/` contains business rules, metric definitions, and important modeling
  decisions.

Before relying on a path not listed above, inspect the repository and confirm
that it exists. If the repository structure changes, update this section in the
same change.

## Architecture

The intended flow is raw -> staging -> intermediate -> marts -> application.

- Raw: generated observable source CSVs under `data/raw/`, loaded into the
  DuckDB `raw` schema. Hidden synthetic labels must not be present here.
- Staging: one dbt model per raw table. Cast types, standardize names, preserve
  source grain, and apply source-adjacent tests. Avoid cross-source joins and
  business-level aggregations.
- Intermediate: reusable business transformations, joins, entity resolution,
  aggregations, and metric building blocks. Aggregate or deduplicate inputs
  before joining when needed to prevent row multiplication.
- Marts: analytics-ready fact and dimension models for promotion, product,
  customer, refund, and margin analysis. Marts should serve a clear stakeholder
  and use case.
- Application: Python, notebooks, dashboards, or copilot-facing code that queries
  marts or an explicitly approved lower layer.

## Technology and Environment

- Python 3.12.4
- dbt
- DuckDB
- SQL
- Git and GitHub

Use the repository's `.venv` virtual environment when it is available. Use the
existing dependency and lock files; do not introduce another package manager or
environment system without approval.

The local dbt development target uses DuckDB. Never commit local database files,
credentials, secrets, or machine-specific profile configuration.

## Validated Setup and Commands

From the repository root, activate the virtual environment and install the
project when needed:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

Generate, load, inspect, and test the synthetic data from the repository root:

```powershell
python -m marginguard.generate_data
python -m marginguard.load_data
$env:PYTHONIOENCODING='utf-8'; python -m marginguard.check_data
pytest
```

Run dbt commands from `marginguard_analytics/` after activating the environment.
The local profile is `marginguard_analytics`, validated from
`%USERPROFILE%\.dbt\profiles.yml`, and points at `data/marginguard.duckdb`.

```powershell
.\.venv\Scripts\Activate.ps1
Set-Location marginguard_analytics
dbt debug
dbt run
dbt test
dbt build --target dev
```

For a focused model change, build the model and its downstream dependencies:

```powershell
dbt build --select <model_name>+ --target dev
```

To query DuckDB directly from the repository root:

```powershell
$env:PYTHONIOENCODING='utf-8'; python -c "import duckdb; con=duckdb.connect('data/marginguard.duckdb'); con.sql('show all tables').show(); con.close()"
```

Do not invent entry-point names, edit generated CSV files manually, or
regenerate/load data unless the requested task requires it or the user approves
it.

## Data Modeling Conventions

- Define the intended grain before creating or changing a model. Document it in
  the model description or directly above the final query.
- Every dbt model must declare its grain and unique key in its SQL header or
  YAML description. If a model intentionally has no unique key, document why and
  test the effective grain that does exist.
- Join tables only at compatible grains. Aggregate or deduplicate inputs before
  joining when necessary to prevent row multiplication.
- Staging models must clean and standardize one source each. Avoid cross-source
  joins and business-level aggregations in staging.
- Intermediate models should contain reusable joins, calculations, and business
  logic. They should not be designed around one chart.
- Mart models should provide business-ready entities or decision-focused
  outputs for a clear stakeholder and use case.
- Use `source()` for raw sources and `ref()` for dbt model dependencies. Do not
  hard-code warehouse relation names.
- Preserve source identifiers as strings unless arithmetic is genuinely needed.
- Use fixed-precision decimal types for money. Do not use floating-point types
  for financial calculations.
- Make the treatment of cancelled orders, refunds, discounts, quantities,
  promotion redemptions, and missing values explicit.
- Avoid double-counting refunds, discounts, costs, orders, customers, or
  promotion assignments after joins.
- Do not silently redefine revenue, net revenue, cost, margin, promotion cost,
  incrementality, retention, or abuse. State assumptions and update the relevant
  documentation and tests when a definition changes.
- Do not invent join keys, surrogate relationships, customer segments, promotion
  definitions, abuse labels, margin formulas, incrementality definitions, or
  other business semantics. Use observable raw fields, `docs/business_rules.md`,
  `docs/metric_definitions.md`, and existing model contracts. Ask for approval
  before adding unstated business definitions.
- Prefer reusable base measures over repeatedly implementing the same metric in
  multiple marts.
- Do not use `data/ground_truth/` or the DuckDB `ground_truth` schema in normal
  analytical models. These tables are evaluation answer keys only. Keep
  synthetic ground-truth fields out of stakeholder-facing marts unless the field
  is explicitly required for model evaluation.

## Coding Conventions

- Use lowercase `snake_case` for SQL models, columns, CTEs, tests, and Python
  functions.
- Give CTEs names that describe the entity or transformation they represent.
- Prefer readable, explicit SQL over compressed or clever SQL.
- Avoid `select *` in durable models; name the intended columns.
- Keep transformations deterministic and reproducible.
- Reuse existing macros and project patterns before adding new abstractions.
- Add comments for non-obvious business reasoning, not for syntax the code
  already makes clear.
- Keep changes focused. Do not perform unrelated refactors while implementing a
  requested feature.
- Update model descriptions and column documentation when behavior or output
  changes.
- When writing SQL, always use leading commas for both selected columns and CTE declarations. Never use trailing commas between SQL list items. Follow this style:


```sql
with orders as (
    select
        order_id
        , customer_id
        , order_total
    from raw_orders
)

, customers as (
    select
        customer_id
        , country
    from raw_customers
)

select
    o.order_id
    , o.order_total
    , c.country
from orders o
	left join customers c
	    on o.customer_id = c.customer_id
  left join promotions p 
      on o.promotion_id = p.promotion_id
```

## Testing and Verification

- Every new or changed dbt model requires YAML documentation with model and
  column descriptions.
- Add `unique` and `not_null` tests for genuine primary keys.
- Add `relationships` tests for required foreign-key relationships.
- Add `accepted_values` tests for controlled categorical fields.
- Add business-rule or singular tests for assumptions that generic tests cannot
  express, especially grain, non-negative amounts, date validity, and prevention
  of duplicate financial values.
- Prefer explicit generic dbt tests before custom SQL tests.
- Run a focused `dbt build` while developing and a full `dbt build --target dev`
  before declaring dbt work complete.
- For dbt changes, run both `dbt run` and `dbt test` before declaring work
  complete.
- For generator or loader changes, run `pytest`, regenerate/load data only if
  approved or required by the task, and run the DuckDB check.
- If Python code changes, run the repository's existing formatter, linter, and
  tests when configured.
- Inspect representative output rows and row counts when a change affects joins,
  aggregation, or financial metrics.
- Report which commands were run, whether they passed, and anything that could
  not be verified.

Work is complete only when the requested behavior is implemented, relevant
documentation and tests are updated, and the appropriate verification passes.

Relevant verification commands include:

```powershell
pytest
.\.venv\Scripts\Activate.ps1; Set-Location marginguard_analytics; dbt run
.\.venv\Scripts\Activate.ps1; Set-Location marginguard_analytics; dbt test
$env:PYTHONIOENCODING='utf-8'; .\.venv\Scripts\python.exe -m marginguard.check_data
```

## Safety and Working Boundaries

- Inspect relevant files and the current Git diff before editing.
- Preserve unrelated user changes and do not overwrite work outside the task.
- Do not delete data, reset Git history, force-push, commit, push, or open a pull
  request unless the user explicitly requests it.
- Do not commit `.env` files, credentials, API keys, local DuckDB databases,
  virtual environments, logs, or generated build artifacts.
- Ask before adding major dependencies, changing the architecture, changing a
  public interface, or altering an established metric definition.
- Never change the synthetic data generator merely to make a failing test pass
  unless the user explicitly approves that change. Treat generator failures as
  contract signals first.
- Treat data as synthetic unless repository documentation explicitly states
  otherwise. If real customer data is ever introduced, stop and confirm the
  applicable privacy and security requirements before using it.
- Explain material assumptions and tradeoffs in plain business language.
- When instructions conflict, follow the most specific applicable `AGENTS.md`
  or `AGENTS.override.md` file and call out any unresolved conflict.
