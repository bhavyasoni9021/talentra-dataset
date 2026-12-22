# Talentra synthetic recruitment dataset · v2.0.0

[All versions](../README.md) · [Download the full v2 dataset (ZIP)](https://github.com/bhavyasoni9021/talentra-dataset/releases/download/v2.0.0/talentra-dataset-v2.0.0.zip) · [View the KPI scorecard](Talentra-KPI-Scorecard.pdf) · [Browse all releases](https://github.com/bhavyasoni9021/talentra-dataset/releases)

Talentra models recruitment from a candidate’s first application to joining an employer. It includes 1,000,000 candidate profiles, 100,000 job requirements and 5,000,000 applications across 11 modules.

## Getting started

For the full dataset, choose **talentra-dataset-v2.0.0.zip** under the v2 release assets. Extract it and place its `data/` directory inside `dataset-v2/`. Run the commands below from `dataset-v2/`. The main branch and GitHub’s automatic source archives include the generator, SQL, KPI evidence and small sample only. The full dataset contains 144 Parquet files in `data/`.

## Quality and coverage

**Start with [the four-page KPI scorecard](Talentra-KPI-Scorecard.pdf).** The 18 December 2026 UTC snapshot has 101,514,358 synthetic rows across 144 tables in 11 modules. The score rose from **6.64 to 9.51 out of 10** under one project rubric. The brief set a target above seven. The [scoring rules](quality.py) apply the same thresholds to both versions.

The [original v1 release](https://github.com/bhavyasoni9021/talentra-dataset/releases/tag/v1.0.0) remains available for comparison. Use one version at a time. IDs and lookup codes can change between releases. The [preview](preview.csv) deliberately selects 20 applications in each of six stages. The [sample](sample) contains 2,358 rows with all declared parent references and serves as a small import fixture. Neither sample represents the full population.

## Offer review demo

Open the [KPI brief](presentation/Offer-Review.pdf) or follow the [three-minute guide](presentation/Presenter-Guide.pdf). After installing the dependencies and verifying the full dataset, run `python3 presentation/demo.py --live`. Enter a window from 1 to 30 calendar days to see pending offers and positions with a previous withdrawal. Press Enter to exit. The [SQL](presentation/offers.sql) and [example results](presentation/results/) accompany this checkout. The original release archive predates the demo.

## What the team can demonstrate

The project preserves one million profiles, 100,000 requirements, five million applications, 50,000 confirmed joins and the six required stage totals. The generator now varies demand within industries, hiring volume, decision delays, referral outcomes, withdrawals, licence activity, gig demand, wallet credits, refunds, notification titles and delivery times. It orders applications by date for local scans.

- Start with [the source breakdown](reports/sources.csv). In v1, every referral turned into a hire. In v2, 2,289 of 51,334 referrals joined. Direct applications, campus hiring and search produced hires too. These outcomes reflect generator choices.
- Show the difference between current and historical stages in [the pipeline](reports/pipeline.csv). Of 350,000 offers issued, 250,000 remain pending, 54,586 were accepted, 22,689 were declined and 22,725 expired. Of the acceptances, 4,586 later withdrew. The application closes as rejected with the explicit reason withdrawn_after_acceptance. Offer acceptance excludes pending and expired offers. The snapshot includes unresolved cases, so conversion can change over time.
- Open [the business measures](reports/business-kpis.csv) for 25 definitions, proposed owners, units, numerators, denominators and SQL. Each count or sum uses a denominator of one. Rates use the stated population. Job summaries group by application day, organisation summaries by event day. Net subscription revenue uses capture dates, excludes recharges and deducts only successfully paid refunds. Counts of applications and hires and the revenue total reconcile to the source records.
- Show [local read performance](reports/query-performance.csv). Q03 counts applications and distinct jobs per stage for the 4 December intake. Ordering the same v2 records by application date lowered single-reader p95 from 70.522 ms to 11.635 ms in this run. V1 took 7.020 ms. The data distributions differ between versions. The sort comparison within v2 is more informative. Times vary by machine and workload.

## How the grade works

[Scorecard totals](reports/scorecard.csv) link to [44 criteria](reports/quality-rules.csv) and [1,325 validation checks](reports/checks.csv). Within each dimension, divide the number of passed criteria by the total and multiply by ten. Multiply each dimension by its percentage weight and sum the unrounded results. Groups of related assertions pass only if every assertion passes. Core validations and critical criteria must all pass, even when the weighted score is high. Green starts above 7, excellent at 8.5, amber covers 5 through 7, red is below 5. A failed critical check overrides the grade. V1 failed the answer chronology check even though all core checks passed. V2 passed 41 of 44 criteria including every critical check.

Integrity and validity get 30% together because broken joins or impossible transactions undermine reports. Behaviour, time and diversity get 35% together to expose repetitive patterns. The remaining 35% covers completeness, uniqueness, consistency, synthetic safeguards and repeatability. The realism thresholds test for variety and excessive concentration. They are project judgements chosen for this simulation. They do not establish statistical similarity to a real employer population. The score excludes the business outcomes and timing measurements.

Three issues remain. Posting organisations publish only one or two jobs. December contains 71.43% of offers. Completion has only eight scores. A future version could vary employer size, move pending offers into realistic rolling windows and break completion into finer components. Other limitations include fixed target counts, template text, 30,000 intentional lookalike profile pairs, a single billing currency and synthetic authentication data. The privacy checks cover selected fields only. These records should not guide real hiring or labour-market decisions.

## Repeat the checks

Use Python 3.12 and run these commands from this directory. The checked-in evidence files contain the measured release results. The commands below write separate audit results so the original measurements stay available.

```sh
python3 -m pip install -r requirements.txt
python3 use.py verify
python3 validate.py data --report audit
python3 quality.py data audit evidence/rebuild_v2.csv audit/quality.json
python3 business.py data audit/business.json
python3 benchmark.py data audit/benchmark
```

The quick check reuses the recorded second-build comparison. To independently test reproducibility, allow space for another full build and temporary sorting files. The generator uses seed 20261218. The manifest verifies the exact release files. Regenerated physical file hashes may differ with row ordering. The comparison uses counts, XOR and sums of DuckDB row hashes over all columns. These are practical reproducibility checks, not a proof of equality.

```sh
python3 generate.py rebuilt
python3 compare.py data rebuilt audit/rebuild.csv
python3 quality.py data audit audit/rebuild.csv audit/quality.json
```

To repeat the baseline comparison with v1 extracted into a neighbouring directory named `dataset-v1`, use the following commands. The quality command deliberately returns a failing exit status for v1.

```sh
python3 validate.py ../dataset-v1/data --report audit-v1
python3 business.py ../dataset-v1/data audit-v1/business.json
python3 quality.py ../dataset-v1/data audit-v1 evidence/rebuild_v1.csv audit-v1/quality.json
```

The [evidence folder](evidence) stores baseline and revised results, repeat-build comparisons, the before-sort timings and the raw read tests. Run `python3 scorecard.py` with ReportLab installed to render this release's PDF and CSVs from the saved evidence. The narrative is specific to v2.0.0. Review it after any data changes.

## PostgreSQL and scope

[Schema](postgres-schema.sql), [constraints](postgres-constraints.sql) and [business SQL](business.sql) accompany the dataset. To test the sample, use an empty PostgreSQL database and `python3 use.py postgres --data sample --dbname talentra_demo`. Use a different fresh database for a full load. The loader creates a schema named talentra. Set the search path to talentra and pg_catalog, and the session time zone to UTC before using the queries.

This run checked v2 with DuckDB 1.4.4. The isolated PostgreSQL test could not initialise shared memory. No v2 PostgreSQL validation, write throughput, service latency, recovery, real access control or live integration is claimed. [Negative cases](negative-cases.csv) are proposed application tests.

The geography reference data is adapted from [GeoNames](https://www.geonames.org/export/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) via GeoNamesCache and the administrative code list. The project selects cities and normalises keys. Singapore has no state in this model. Names and employers are simulated. Emails use the reserved .invalid suffix and example identifiers are synthetic.
