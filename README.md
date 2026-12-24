# Support Ticket Analytics (SQL + Python + BI)

An end-to-end data project: customer-service tickets for an agribusiness company go from a messy export to cleaned tables in PostgreSQL, documented SQL indicators (SLA, first response, resolution, reopen rate, seasonality), a dashboard, an Excel workbook with reconciliation formulas, a written reading of the numbers, and a small prediction model.

> **The data is synthetic.** `generate_data.py` creates it, with deliberate problems (duplicates, missing reasons, reasons spelled in several ways, impossible timestamps, missing first responses) so the cleaning and quality checks have real work to do. Nothing here describes a real company.

![Dashboard](docs/dashboard.png)

## What it shows

| Skill | Where |
|-------|-------|
| SQL: JOINs, aggregation, `percentile_cont`, `FILTER`, window functions (`LAG`, `SUM() OVER`), views | `sql/02_marts.sql`, `sql/queries/` |
| Schema design: raw / staging / mart layers, keys, CHECK constraints | `sql/01_schema.sql` |
| Python (pandas) cleaning and ETL, repeatable run | `src/ticket_analytics/clean.py`, `pipeline.py` |
| Data quality: duplicates, missing values, badly typed categories, tests | `quality.py`, `docs/data_quality.md` |
| Indicator definitions and written analysis | `docs/indicators.md`, `output/reading.md` |
| Descriptive statistics (mean, median, std, CV, p90) and a group comparison test | `stats.py` |
| Machine learning: classification vs a baseline, honest metrics | `model.py` |
| Dashboard | `dashboard.py` (Streamlit) |
| Excel deliverable with formulas and a reconciliation sheet | `excel_export.py` |
| Automated tests (pytest), Docker, CI | `tests/`, `docker-compose.yml`, `.github/workflows/ci.yml` |

## Run it

Requires Docker.

```bash
cp .env.example .env                 # set POSTGRES_PASSWORD
docker compose run --rm pipeline     # generate, load, clean, build marts, checks, outputs
docker compose up dashboard          # http://localhost:8501
docker compose --profile test run --rm tests   # pytest
```

Outputs are written to `output/`: `ticket_kpis.xlsx`, `reading.md`, `quality_checks.csv`, `resolution_time_by_priority.csv`, `summary.json`. The raw export is saved to `data/tickets_raw.csv`.

The analysis queries in `sql/queries/` can be run with:

```bash
docker compose exec -T db psql -U analytics -d analytics < sql/queries/02_worst_branches_sla.sql
```

## Results of one run (seed 42, 4,500 tickets)

- Cleaning: 4,635 raw rows -> 4,500 tickets (135 duplicates removed); 184 missing and 83 unmapped reasons flagged; 70 impossible timestamps blanked; all 10 quality checks pass.
- Indicators: first response in SLA 84.8%, resolved in SLA 80.7%, reopen rate 10.6%.
- WhatsApp vs e-mail first response (Mann-Whitney): medians 0.78 h vs 2.67 h, p < 0.001.
- Model (logistic regression, predicts SLA miss, 20% held-out test): precision 0.40, recall 0.70, F1 0.51, ROC AUC 0.81; the majority-class baseline gets recall 0 and AUC 0.50. Strongest driver: reason "Falha no equipamento". These data were generated with that relationship built in, so this proves the method works, not that it would on real tickets.

## Tests (24)

- Cleaning rules, one test per rule (duplicates, spellings, missing, impossible timestamps, orphans, open tickets).
- **SQL indicators checked against numbers calculated by hand** on a 4-ticket dataset (medians, SLA %, reopen rate, month-over-month change, NULL handling).
- Database constraints reject invalid rows.
- Quality checks pass on the pipeline output, **and fail** when a row is deliberately broken.
- Raw -> staging reconciliation.
- Statistics, model vs baseline, Excel formulas, written reading, and the dashboard (Streamlit `AppTest`, including a filter).

## What is not here

- **No Power BI / Looker Studio / Tableau.** The dashboard is Streamlit because it runs anywhere from Docker. The indicators are views in the `mart` schema, so a Power BI connection to PostgreSQL could use them directly (not tried).
- **No dbt.** Quality checks are plain SQL (see `docs/data_quality.md`).
- No cloud warehouse (BigQuery/GCP) and no real data source or API extraction.
- The Excel workbook was written with `openpyxl` and its formulas were checked by reading them back; it was not opened and recalculated in Excel.

More detail: [`docs/pipeline.md`](docs/pipeline.md), [`docs/indicators.md`](docs/indicators.md), [`docs/data_quality.md`](docs/data_quality.md).
