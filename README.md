# Walmart Sales Data Pipeline

An end-to-end batch data engineering pipeline: **CDC ingestion → Databricks medallion
architecture (bronze/silver/gold)**, transformed with **dbt**, orchestrated by
**Airflow**, running in **Docker Compose**.

New to the project or want the full "why does every layer exist" walkthrough?
Read **[PIPELINE_EXPLAINED.md](./PIPELINE_EXPLAINED.md)** — a stage-by-stage,
beginner-friendly explanation.

---

## How this was built

I built this by following [this YouTube walkthrough](https://www.youtube.com/watch?v=ZEE-jNAthB0)
stage by stage — never copy-pasting a layer and moving on, but implementing it,
then proving to myself it actually worked before touching the next one. That
verification step turned into [`learning_lab/`](./learning_lab): a self-contained
harness with real data-mutation scripts and layer-by-layer queries that let me
push a change through raw → bronze → silver_t → silver_b → gold and watch each
layer react — including a flagship exercise that forces a customer to move
cities twice and confirms `fact_orders` picks the *correct historical version*
of that customer for each of their orders (see [Exercise 1](./learning_lab/README.md#exercise-1--scd2-history-the-flagship-exercise)).

Past the tutorial, I extended the pipeline with a few things I wanted to own
end-to-end rather than take on faith:

- **A data-quality reconciliation flag on the fact table** —
  `(fs.line_amount = round(fs.quantity * fs.unit_price, 2)) as is_line_amount_reconciled`
  in [`fact_orders.sql`](./DBT_BE_1/models/gold/fact/fact_orders.sql). It's not
  enough for a number to *exist* on a fact row; this asserts it's internally
  consistent, at the grain where it can actually be checked (the line item),
  and surfaces the answer as a queryable column instead of a one-off audit
  query. [`Exercise 2`](./learning_lab/README.md#exercise-2--a-new-order-end-to-end-plus-a-data-quality-flag)
  deliberately inserts one clean and one broken line item to prove the flag
  catches it.
- **Point-in-time dimension joins**, not current-state joins — every fact row
  joins each `dim_*` SCD2 snapshot on
  `order_timestamp BETWEEN dbt_valid_from AND dbt_valid_to`, so a customer who
  moved cities gets attributed to the city they lived in *when the order
  happened*, not their city today. A warn-severity test
  ([`test_fact_orders_dimension_match.sql`](./DBT_BE_1/tests/test_fact_orders_dimension_match.sql))
  watches for rows that can't find a valid dimension version at all, instead of
  silently returning nulls.
- **A metaprogrammed join layer** — [`obt_b.sql`](./DBT_BE_1/models/silver_b/obt_b.sql)
  builds the one-big-table join from a Jinja `configs` list (table, columns,
  alias, join condition per source) and loops over it to emit both the
  `SELECT` and the `FROM`/`LEFT JOIN` chain. Adding a new source table to the
  OBT is a config entry, not a hand-copied join block.
- **A real incident, fixed at the source.** The incremental models and CDC
  layer key off `updated_timestamp` as a high-water mark — strictly greater
  than the last value seen. A manual `UPDATE` during testing (customer 522)
  used a timestamp equal to a prior test value already ingested downstream,
  and the change got silently dropped — no error, just a row that never
  updated. Rather than patch around it in dbt, I fixed it where it belonged:
  a `BEFORE UPDATE` trigger on every raw table
  (`raw.set_updated_timestamp`, in
  [`create_schema_tables.py`](./schema_table_creation/create_schema_tables.py))
  that overwrites `updated_timestamp` with `clock_timestamp()` — microsecond
  precision, monotonically increasing, no caller can get it wrong again.
- **Business flags computed once, not per-dashboard** — `is_return`,
  `is_cancelled`, `is_completed` are derived from `order_status` directly on
  `fact_orders`, so every BI tool downstream reads the same boolean instead of
  re-implementing its own string comparison.

## Architecture

```
CSV files ──▶ Postgres "raw" schema (simulated OLTP source system)
                     │
                     ▼
        Databricks CDC job (external, triggered + monitored by Airflow)
                     │
                     ▼
              Databricks "bronze" (walmart.bronze.*, Unity Catalog)
                     │  dbt source
                     ▼
        silver_t  (technical: dedupe + incremental cleanse, one model per source table)
                     │
                     ▼
        silver_b  (business: obt_b — wide denormalized join across all silver_t tables)
                     │
              ┌──────┴──────┐
              ▼             ▼
     gold/ephemeral   gold snapshots (dbt snapshot, SCD2)
     (per-entity views  (dim_customers, dim_products, dim_stores,
      used only to        dim_employees, dim_orders — full change history)
      build snapshots)
              │
              ▼
        gold/fact  (fact_orders — order-line grain, point-in-time joined
                     to each SCD2 dimension)
```

Every task in the pipeline is chained in a single Airflow DAG
(`dags/orchestrate.py`), with each dbt stage gated behind the previous stage's
tests passing — a failed test stops the run rather than letting bad data flow
downstream.

## Tech stack

| Layer | Tool |
|---|---|
| Orchestration | Apache Airflow 3.x (CeleryExecutor), Docker Compose |
| Transformation | dbt (dbt-databricks) |
| Warehouse | Databricks (Unity Catalog) |
| Simulated source system | PostgreSQL |
| CDC trigger/monitor | Airflow → Databricks Jobs API (`databricks-sdk`) |

## Repo structure

```
dags/                    Airflow DAG (dags/orchestrate.py)
DBT_BE_1/                dbt project (medallion models, snapshots, tests)
  models/silver_t/       technical cleanse layer, one model per source table
  models/silver_b/       business layer — obt_b (one big table, Jinja-generated joins)
  models/gold/ephemeral/ per-entity views feeding the SCD2 snapshots
  models/gold/fact/      fact_orders — point-in-time joined to every dim_* snapshot
  snapshots/             SCD2 dimension snapshots (dim_customers, dim_products, ...)
  tests/                 custom data tests (dimension-match warning, OBT sanity)
schema_table_creation/   scripts to create the raw Postgres schema and load CSVs into it
walmart_dataset/         seed CSVs + raw DDL
learning_lab/            hands-on exercises that push a real change through every
                          layer and query the result — see learning_lab/README.md
config/, plugins/        Airflow config/plugins mounted into the containers
```

## Running it locally

1. Copy `.env.example` to `.env` and fill in your Postgres connection string,
   Databricks host/token/HTTP path, and CDC job ID.
2. Seed the simulated source system:
   ```bash
   python schema_table_creation/create_schema_tables.py
   python schema_table_creation/load_data_to_db.py
   ```
3. Start the stack:
   ```bash
   docker compose up airflow-init
   docker compose up
   ```
4. Open the Airflow UI at `localhost:8080` and trigger the `orchestrate` DAG.
5. Want to see the pipeline actually react to a change instead of just
   running it once? Walk through [`learning_lab/README.md`](./learning_lab/README.md).

## Pipeline in action

**DAG graph — the full ingest → silver → gold chain:**

![DAG graph](<images/Screenshot 2026-08-18 113801.png>)

**A completed run — every task green, zero failures:**

![Successful DAG run](<images/Screenshot 2026-08-18 113356.png>)

**The full Docker Compose stack running (scheduler, workers, triggerer, API server, Postgres, Redis):**

![Docker containers](<images/Screenshot 2026-08-18 113713.png>)

## What's deliberately non-trivial here

- **SCD2 dimensions** via `dbt snapshot`, joined into `fact_orders` at the correct
  point in time (`order_timestamp` between `dbt_valid_from`/`dbt_valid_to`) rather
  than against current-state dimensions — see `PIPELINE_EXPLAINED.md` §5 for why
  that distinction matters, and `learning_lab/` Exercise 1 for proof it works.
- **Incremental models** in the technical silver layer, so each run only
  reprocesses changed rows instead of rebuilding from scratch, backed by a
  Postgres trigger that guarantees the high-water-mark column can't regress.
- **A circuit-breaker DAG**: dbt tests run between layers, and a failure halts
  the chain rather than letting bad data reach gold.
- **Row-level reconciliation, not just table-level tests**: `is_line_amount_reconciled`
  checks the *math* of every line item, not just its presence.

## Known limitations / honest gaps

Documenting these here rather than pretending they don't exist:

- **Soft deletes aren't special-cased.** Setting `is_active = 'N'` on a product
  flows through as an ordinary SCD2 change — `dim_products` gets a new version
  like any other update, and nothing on `fact_orders` surfaces "this product
  was discontinued." See `learning_lab/` Exercise 3 for a hands-on look at this
  gap.
- **No task retries or failure alerting in Airflow.** A transient failure (a
  network blip, a momentary lock) fails the whole DAG run instead of retrying;
  a failure at 2am is only visible if someone checks the Airflow UI.
- **`orchestrate.py`'s `gold_ephermeral` task is a harmless no-op** — it
  targets a misspelled selector (`gold.ephermeral` vs. the real
  `gold/ephemeral` folder), but ephemeral models never materialize via
  `dbt run` anyway, so nothing is actually lost by it.

## What's next

- Wire up alerting (`on_failure_callback`) and retries on the Airflow DAG.
- Add an explicit `is_discontinued`/current-flag pattern for soft-deleted
  dimension rows instead of letting them look like ordinary updates.
- Broaden test coverage past the current not-null/unique/relationships/
  reconciliation set (e.g. row-count parity between silver_t and its source).
- A thin consumption-layer dashboard on top of `fact_orders` + the `dim_*`
  snapshots, to close the loop from raw CSV to an actual chart.
