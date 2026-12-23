# Stakeholder KPIs

[Open the linked 25-page PDF](Stakeholder-Scorecards.pdf) · [Open the CSV with SQL](scorecard.csv) · [Open the browser workspace](../../frontend/README.md)

Each of the 24 scorecards answers one decision question with three measures. The report assigns a suggested owner, review frequency and follow-up action. The snapshot covers all simulated history through 18 December 2026 UTC unless a measure specifies a shorter window. The cadence is a proposed review schedule.

## Interpretation

| V2 category | Count | Meaning |
| --- | ---: | --- |
| Met | 36 | The result meets the proposed threshold. |
| Review | 22 | The owner should inspect the result and simulation assumptions. |
| Monitor | 12 | Volume, mix or outcome without an agreed direction or defensible numeric target. |
| No data | 2 | No eligible past-due sourcing requests or recorded consent withdrawals for the chronology check. |

These measures describe operational behaviour. The [9.51/10 dataset quality grade](../Talentra-KPI-Scorecard.pdf) has a separate rubric. Do not interpret target attainment as data accuracy. A realistic simulation can contain delays, failures and unused capacity.

Thresholds are proposed for an internal demonstration. The team has no independent employer benchmark, approved SLAs or production cohort. Zero-tolerance checks flag impossible states or ledger discrepancies. Other numeric goals are hypotheses for the named owner to test against a comparable cohort, staffing and cost constraints. For example, a lower time to fill can coexist with many unfilled positions. Review K04 and K05 together. No weighted business total is implied.

## How to audit a number

For percentages, divide the first raw value by the second and multiply by 100. For ratios, divide the two values. Scalar SQL returns the measured value first and an observation count or placeholder one second. The records in metrics.json retain both versions. Targets apply to the unrounded results. Windows use UTC calendar dates where specified. A zero denominator produces no data. Monitoring and missing results are excluded from eligible targets.

For example, 50,000 confirmed starts divided by 54,586 acceptances gives 91.60% in v2. The 4,586 withdrawals remain in that denominator. Acceptance among explicit decisions instead uses 54,586 divided by 77,275 accepts and declines. Pending and expired offers are excluded from that metric.

The simulation assigns some outcomes by construction. Referral performance cannot establish channel effectiveness. The concentrated December offers and limited posting volumes affect turnaround measures. Satisfaction, profitability, post-hire retention, actual worker settlement and service uptime require additional sources.

## Rebuild

Use Python 3.12 with the pinned dependencies in [requirements.txt](../requirements.txt) and both full data folders present. Run from this directory.

```sh
python3 build.py
python3 report.py
```

The generator reuses business definitions in the v2 business KPI report and calculates additional measures directly from Parquet. Review the commentary and demonstration thresholds after changing the simulation. Build the frontend again to refresh its saved results.
