# Pipeline (ETL)

```mermaid
flowchart LR
  G[generate_data.py<br/>synthetic export] --> R[(raw.tickets<br/>all text)]
  G --> D[(staging.branches / products / orders)]
  R --> C[clean.py<br/>pandas rules]
  C --> S[(staging.tickets<br/>typed + constraints)]
  D --> M
  S --> M[[mart views<br/>ticket_facts, kpi_*]]
  M --> Q[quality.py<br/>SQL checks]
  M --> A[stats.py / model.py]
  M --> X[Excel + written reading]
  M --> B[Streamlit dashboard]
```

Steps (`python -m ticket_analytics.pipeline`):

1. **Extract**: generate the synthetic export; save the raw CSV to `data/`.
2. **Load raw**: the export goes into `raw.tickets` untouched (text columns).
3. **Transform (Python)**: `clean_tickets()` applies the rules in `docs/data_quality.md`.
4. **Load staging**: typed tables with keys and CHECK constraints.
5. **Transform (SQL)**: `sql/02_marts.sql` builds the fact view and indicator views (JOINs, `percentile_cont`, `FILTER`, `LAG`).
6. **Validate**: SQL quality checks; the run fails if one fails.
7. **Analyse and publish**: descriptive stats, a Mann-Whitney test, a classification model, the Excel workbook, the written reading.

The schema is dropped and rebuilt on each run, so the pipeline is repeatable.

## Statistics and model

- `describe_hours`: count, mean, median, standard deviation, coefficient of variation and p90 of resolution time per priority.
- `compare_two_groups`: Mann-Whitney U test on first-response time, WhatsApp vs e-mail (no normality assumption).
- `model.py`: logistic regression predicting "will miss the resolution SLA" from priority, reason, channel, product category, state, hour and month (information known when the ticket opens). Compared with a majority-class baseline on a held-out 20% split.
