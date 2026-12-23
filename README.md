# Talentra

Synthetic recruitment data across 11 modules and 144 relational tables. Both releases include one million candidate profiles, five million applications and 50,000 confirmed hires.

| Release | Rows | Contents | Full data |
| --- | ---: | --- | --- |
| [Dataset v2](dataset-v2/) | 101,514,358 | Revised hiring patterns, [KPI scorecard](dataset-v2/Talentra-KPI-Scorecard.pdf), [query benchmarks](dataset-v2/reports/query-performance.csv) and [offer review demo](dataset-v2/presentation/) | [v2.0.0 ZIP](https://github.com/bhavyasoni9021/talentra-dataset/releases/download/v2.0.0/talentra-dataset-v2.0.0.zip) |
| [Dataset v1](dataset-v1/) | 100,311,895 | Original generator, schema, [validation results](dataset-v1/reports/checks.csv) and [sample](dataset-v1/sample/) | [v1.0.0 ZIP](https://github.com/bhavyasoni9021/talentra-dataset/releases/download/v1.0.0/talentra-dataset-v1.0.0.zip) |

## Explore in the browser

[Launch instructions](frontend/README.md) · [Stakeholder scorecards](dataset-v2/stakeholders/Stakeholder-Scorecards.pdf) · [KPI definitions and SQL](dataset-v2/stakeholders/scorecard.csv)

Compare 72 metrics for 24 stakeholder groups. The browser runs SQL directly against local Parquet tables through DuckDB-Wasm. The local preview serves static files. No database service or upload is required.

## Start with v2

For a quick look, open the [application preview](dataset-v2/preview.csv) or [offer review](dataset-v2/presentation/Offer-Review.pdf). The small samples test relationships. Use the full release for population metrics.

For local queries, extract the matching ZIP from [GitHub Releases](https://github.com/bhavyasoni9021/talentra-dataset/releases). Place its `data/` folder inside the corresponding version folder, for example `dataset-v2/data/job_offer.parquet`. Skip this step if the 144 full tables are already there. Keep each version’s IDs and lookup tables together.

Run from the repository root using Python 3.12.

```sh
cd dataset-v2
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python use.py verify
python presentation/demo.py --live
```

The demo runs local SQL against the synthetic snapshot of 18 December 2026. The full Parquet tables and ZIPs stay outside Git. Each release folder contains its own source, sample, reference data and reports. The [v2 guide](dataset-v2/README.md) explains the quality rubric and its limits.
