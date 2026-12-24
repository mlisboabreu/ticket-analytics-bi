# Data quality

## Problems found in the raw export and what is done about each

| # | Problem (injected in the synthetic export) | Rule in `clean.py` | Counted in |
|---|--------------------------------------------|--------------------|------------|
| 1 | Same ticket exported twice (~3% duplicate rows) | Keep the first row per `ticket_id` | `duplicates_removed` |
| 2 | Values that are not numbers / dates | Coerced; rows without a valid id or creation date are dropped | - |
| 3 | Ticket points to an order that does not exist | Dropped (cannot be joined to branch/product) | `orphans_removed` |
| 4 | Priority / channel / status with stray case or spaces | Trimmed and lower-cased | - |
| 5 | Reason: many spellings (`ATRASO ENTREGA`, `entrega atrasada`...), missing, or free text | Mapped to 6 canonical reasons via normalised lookup; missing -> `Não informado`; unknown -> `Outros` | `reason_missing`, `reason_unmapped` |
| 6 | Resolved / first response before creation (impossible) | Timestamp set to NULL (not guessed) and flagged | `timestamps_blanked` |
| 7 | First response not recorded | Kept as NULL, flagged, excluded from the SLA % | `first_response_missing` |
| 8 | Open ticket with a resolution date | Resolution date cleared | - |

Each affected row keeps a `quality_flags` text in `staging.tickets`, so a number can always be traced back to the rows that were adjusted.

Counts from one run (4,500 tickets generated, seed 42): 135 duplicates removed, 184 missing reasons, 83 unmapped reasons, 124 missing first responses, 70 blanked timestamps, 0 orphan tickets.

## Automated checks

`quality.py` runs these as SQL after every load (the pipeline fails if any returns offending rows). They are also pytest tests.

- `ticket_id` is unique
- reason is never null and is in the accepted list
- every ticket has a known order
- no timestamp is before creation
- open tickets have no resolution date
- the fact view keeps every ticket (joins lose nothing)
- monthly KPI tickets add up to the staging count
- reason shares add up to 100%
- SLA percentages are between 0 and 100

Constraints in `01_schema.sql` (PK, FK, CHECK) are a second line of defence; `tests/test_kpis_sql.py` proves the database rejects invalid rows.

## Reconciliation

`raw rows - duplicates removed - orphans removed = rows in staging`. It is asserted in pytest and repeated, with Excel formulas, in the `Reconciliation` sheet of `output/ticket_kpis.xlsx`.

## Not done

No dbt. The checks above play the same role as dbt tests (unique, not null, accepted values, relationships) but are plain SQL run from Python.
