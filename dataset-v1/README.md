# Talentra synthetic dataset · v1.0.0

[All versions](../README.md) · [Download the full v1 ZIP](https://github.com/bhavyasoni9021/talentra-dataset/releases/download/v1.0.0/talentra-dataset-v1.0.0.zip)

This package contains 1,000,000 candidate profiles, 100,000 job requirements and 5,000,000 applications. Across 144 tables there are 100,311,895 rows, including audit events, status history, reference data and analytics. The snapshot date is 18 December 2026. Use the data only for testing and the hackathon.

## Start here

Open [preview.csv](preview.csv) for a 120-row joined sample covering all six application stages. It samples each stage equally, so use the full tables to estimate prevalence. The [manifest](reports/manifest.csv) lists the row count, column count, compressed size and SHA-256 hash of each full table. The [validation results](reports/checks.csv) list all 1,325 checks.

The release ZIP includes the following folders.

- `data/` contains one Zstandard-compressed Parquet file for each table. The files retain native timestamps, integers, decimal values and nulls.
- `sample/` contains a 1,795-row subset across 144 tables with all referenced parent records. This is a small import test. Its totals do not represent the full dataset.
- `reference/` includes geography, occupations and lookup categories used by the generator.
- `reports/` contains the checks, manifest and summary.

In a Git checkout, place the full v1 Parquet files under `dataset-v1/data/`. The small sample is included in Git.

## Use the data

Run the following commands from `dataset-v1/` or the extracted v1 package. Python 3.12 and DuckDB 1.4.4 were used for generation. With a different Python version, use a compatible 3.12 environment for the pinned dependency.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python use.py verify
```

The verification command compares the data against the saved manifest. To inspect a single table in a spreadsheet, export the first thousand rows or a full table as needed.

```sh
python use.py csv job_application --limit 1000 --out preview-export
python use.py csv job_requirement --out job-export
```

Running `python use.py csv all` exports all tables. This consumes considerably more space than the ZIP. Large tables also exceed spreadsheet row limits.

### PostgreSQL

The loader requires the PostgreSQL client tools on PATH and a running server. Use a fresh local database with enough space for tables, indexes and transaction logs. The following example loads just the small subset.

```sh
createdb talentra_demo
python use.py postgres --data sample --dbname talentra_demo
psql -d talentra_demo -c 'SELECT count(*) FROM talentra.job_application'
```

Use a separate database for the full load.

```sh
createdb talentra_full
python use.py postgres --dbname talentra_full
```

The loader creates the `talentra` schema in one transaction. It stops if that schema already exists. It streams each table through a temporary compressed CSV and installs keys after loading. The two SQL files show the table definitions and post-load constraints. The Python loader runs these steps itself. The final sample was imported into PostgreSQL 14 with all 666 foreign keys validated. Full-size data checks ran against Parquet in DuckDB. Full-scale PostgreSQL import, performance benchmarking, security controls, and restore testing remain separate tasks.

### Rebuild from source

```sh
python generate.py regenerated
python validate.py regenerated --report recheck
```

The generator uses fixed seed 20261218, deterministic assignment rules, a fixed calendar and the included reference files. The validation program checks keys, ranges, distributions, time order, application transitions, interview and offer links, non-overlapping worker assignments, wallet balances and reporting totals. Parallel execution can change physical row order and file hashes. Compare logical records by ID and validate a rebuild using its own report. Use `--resume` only for an interrupted generation with unchanged code and reference files.

## Contents

| Module | Tables | Rows |
|---|---:|---:|
| 01 Master data | 22 | 8,073 |
| 02 Profile | 20 | 20,228,696 |
| 03 Jobs and applications | 21 | 27,901,840 |
| 04 Administration | 16 | 23,617,771 |
| 05 Organisations | 7 | 415,000 |
| 06 Gig marketplace | 10 | 1,530,000 |
| 07 Licences and devices | 4 | 1,404,000 |
| 08 Sourcing | 5 | 590,000 |
| 09 Subscriptions and payments | 12 | 1,954,084 |
| 10 Notifications and community | 12 | 6,145,692 |
| 11 Analytics | 15 | 16,516,739 |
| **Total** | **144** | **100,311,895** |

| Current application stage | Applications | Share |
|---|---:|---:|
| Applied | 2,500,000 | 50% |
| Shortlisted | 1,000,000 | 20% |
| Interviewed | 500,000 | 10% |
| Offered | 250,000 | 5% |
| Joined | 50,000 | 1% |
| Rejected | 700,000 | 14% |

The snapshot has 55,000 open, 10,000 paused, 15,000 closed, 10,000 expired and 10,000 draft requirements. Historical submissions on closed, paused and expired jobs predate those status changes. The 350,000 offer records include people who subsequently joined or were rejected. The 250,000 offered applications are those still in the offered stage.

## Assumptions and limits

- Candidate identity data is synthetic. There are 30,000 intentionally duplicate-like profiles with distinct accounts and 146,922 names containing non-ASCII characters. The 950,000 people who applied have unique candidate and job pairs. The remaining 50,000 have no applications. Name combinations, organisations, documents, and employment histories are simulated. Any resemblance to real people or employers is incidental.
- Emails and web references use the reserved .invalid domain. Phone examples are limited to 100 fictional numbers. Other phone fields are null. Credentials are deliberately disabled synthetic placeholders. Integration identifiers and message delivery records are simulated. No live services were contacted to create events.
- Profile completion uses a baseline of 20 points and awards points for a headline, resume, additional language, salary information, summary, project, certification and a second resume version. The experience and completion bands match the supplied target percentages. Hiring is simulated in occupational cohorts. This produces deliberate correlations and is unsuitable for drawing conclusions about real labour markets.
- Geography is real. Coordinates, region codes and country information are adapted from [GeoNames](https://www.geonames.org/export/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), via [GeoNamesCache 3.0.0](https://pypi.org/project/geonamescache/3.0.0/) and the [administrative code list](https://download.geonames.org/export/dump/admin1CodesASCII.txt). The generator selects population-ranked cities, normalises keys and uses 10 countries, 141 regions and 1,177 locations. Populations are weighted toward Indian cities.
- The source schema has 983 explicit fields before shared business columns. The extra field `licence.organisation_subscription_id` implements the proposed link in the ER diagram. Financial examples use INR. Subscription revenue counts successful subscription captures less successful refunds attributed to the original capture day. Wallet recharges are excluded. The daily job summary groups applications by submission date. The organisation summary groups events by actual event date.
- Supporting counts are design choices. Examples include 400 curated skills, 16 aliases, 500 roles, and 52,000 subscription revenue facts. These are below some suggested supporting volumes. There are 90,000 posting facts because 10,000 draft jobs were never published. Twenty languages are represented in master data. English labels and selected Hindi translations use English fallback. Analytics dimensions are current snapshots. Refresh log entries are simulated.
- The supplied design is a seed schema. The loader includes primary, foreign and selected unique and check constraints. Runtime access policies, all concurrent transaction rules, external reconciliation and retention mechanisms require application or database work. [negative-cases.csv](negative-cases.csv) contains suggested failure scenarios kept separate from the valid rows. These scenarios have not been executed against a live application.
