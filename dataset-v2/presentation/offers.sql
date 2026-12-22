-- DuckDB 1.4.4. Read the snapshot as it stood at the end of 18 December 2026 UTC.
-- The runner registers views from local Parquet files. Only temporary relations are created.
CREATE TEMP TABLE offer_events AS
SELECT o.id AS offer_id,o.job_position_id AS position_id,o.job_application_id AS application_id,
       o.offered_at, o.expiry_date, os.code AS offer_state,ps.code AS position_state,
       r.rejected_at AS closed_at, rs.code AS close_reason, j.joining_date,
       p.job_requirement_id AS job_id
FROM job_offer o
JOIN job_position p ON p.id=o.job_position_id
JOIN lookup_value os ON os.id=o.offer_status_id
JOIN lookup_value ps ON ps.id=p.position_status_id
LEFT JOIN application_rejection r ON r.job_application_id=o.job_application_id
LEFT JOIN lookup_value rs ON rs.id=r.rejection_reason_id
LEFT JOIN candidate_joining j ON j.job_offer_id=o.id;

-- Do not infer withdrawal from a missing joining. Require an explicit recorded reason.
CREATE TEMP VIEW withdrawn AS
SELECT * FROM offer_events
WHERE offer_state='accepted' AND close_reason='withdrawn_after_acceptance'
  AND joining_date IS NULL AND closed_at IS NOT NULL;

-- One row per pending offer. Only consider a different application on the same
-- still-open position with a withdrawal recorded before the new offer.
CREATE TEMP TABLE pending AS
SELECT b.offer_id,b.position_id,b.application_id,b.job_id,b.offered_at,b.expiry_date,
       a.application_id AS prior_application,a.closed_at AS prior_withdrawal,
       date_diff('day', DATE '2026-12-18', b.expiry_date) AS days_left
FROM offer_events b
LEFT JOIN withdrawn a ON a.position_id=b.position_id AND a.application_id<>b.application_id
 AND a.closed_at<b.offered_at
WHERE b.offer_state='pending' AND b.position_state='open' AND b.joining_date IS NULL
QUALIFY row_number() OVER (PARTITION BY b.offer_id ORDER BY a.closed_at DESC,a.offer_id DESC)=1;

CREATE TEMP VIEW score AS
SELECT count(*) AS issued,
       countif(offer_state='accepted') AS accepted,
       countif(offer_state='declined') AS declined,
       countif(offer_state='expired') AS expired,
       countif(offer_state='pending') AS awaiting,
       countif(offer_state='accepted' AND joining_date IS NOT NULL) AS joined,
       (SELECT count(*) FROM withdrawn) AS withdrawals
FROM offer_events;

-- The three windows overlap. Never add the three rows together.
CREATE TEMP VIEW workload AS
SELECT d.horizon, count(DISTINCT p.offer_id) AS due,
       count(DISTINCT p.position_id) FILTER (WHERE p.prior_application IS NOT NULL) AS repeat_positions,
       count(DISTINCT p.job_id) AS job_postings
FROM (VALUES (1),(3),(7)) d(horizon)
LEFT JOIN pending p ON p.days_left BETWEEN 1 AND d.horizon
GROUP BY d.horizon;

-- Select the earliest deadlines first, then use the position key for stable ordering.
CREATE TEMP VIEW follow_up AS
SELECT p.position_id,j.job_title,p.prior_application,p.prior_withdrawal::date AS withdrew,
       p.application_id,p.offered_at::date AS new_offer,p.expiry_date,p.days_left
FROM pending p JOIN job_requirement j ON j.id=p.job_id
WHERE prior_application IS NOT NULL AND days_left>0;

-- Inspect a case at position level. An offer date is not an acceptance date.
CREATE TEMP VIEW case_history AS
SELECT e.position_id,e.application_id,a.candidate_profile_id,e.offered_at::date AS offer_date,
       e.offer_state,e.close_reason,e.closed_at::date AS closed,e.joining_date,e.expiry_date
FROM offer_events e JOIN job_application a ON a.id=e.application_id
WHERE e.position_id=68;

-- At least 30 full calendar days of observation. The first later offer must
-- concern a different application and the same individual vacancy.
CREATE TEMP VIEW reoffer_wait AS
SELECT w.position_id,w.application_id,w.closed_at,min(b.offered_at) AS next_offer
FROM withdrawn w
LEFT JOIN offer_events b ON b.position_id=w.position_id AND b.application_id<>w.application_id
 AND b.offered_at>w.closed_at
WHERE w.closed_at::date<=DATE '2026-12-18'-30
GROUP BY 1,2,3;

CREATE TEMP VIEW recovery AS
SELECT count(*) AS eligible, count(next_offer) AS reoffered,
       countif(next_offer::date<=closed_at::date+30) AS within_30_days,
       median(date_diff('day',closed_at,next_offer)) AS median_days,
       quantile_disc(date_diff('day',closed_at,next_offer),0.9) AS p90_days,
       countif(next_offer::date between date '2026-12-01' and date '2026-12-18') AS in_december
FROM reoffer_wait;

SELECT * FROM recovery;
SELECT * FROM score;
SELECT * FROM workload ORDER BY horizon;
SELECT * FROM follow_up WHERE days_left<=3 ORDER BY expiry_date,position_id LIMIT 5;
SELECT * FROM case_history ORDER BY offer_date;
