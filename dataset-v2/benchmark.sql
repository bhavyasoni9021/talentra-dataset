-- Fixed literals are for the 18 December 2026 snapshot. All timestamps in UTC.
-- Register Parquet views with benchmark.py.
SET TimeZone = 'UTC';

-- Q01 City autocomplete
SELECT id, city_name, state_id FROM city
WHERE lower(city_name) LIKE 'pu%' ORDER BY lower(city_name), id LIMIT 12;

-- Q02 Candidates in one city with two to eight years of experience
SELECT id, total_experience_months FROM candidate_profile
WHERE city_id = 3 AND total_experience_months BETWEEN 24 AND 96 AND is_active
ORDER BY total_experience_months DESC, id LIMIT 20;

-- Q03 Application pipeline by current stage for a one-day intake cohort
SELECT v.code, count(*) AS applications, count(DISTINCT a.job_requirement_id) AS jobs
FROM job_application a JOIN lookup_value v ON v.id = a.application_status_id
WHERE a.applied_at >= TIMESTAMPTZ '2026-12-04 00:00:00+00'
  AND a.applied_at <  TIMESTAMPTZ '2026-12-05 00:00:00+00'
GROUP BY v.code ORDER BY v.code;

-- Q04 Account login history
SELECT attempted_at, login_status_id, failure_reason_id FROM login_history
WHERE user_account_id = 120 ORDER BY attempted_at DESC, id LIMIT 10;

-- Q05 Current recruiters for an organisation
SELECT user_account_id, assigned_at FROM recruiter_mapping
WHERE organisation_id = 1 AND revoked_at IS NULL ORDER BY assigned_at DESC, id;

-- Q06 Upcoming published gigs by city
SELECT id, gig_title, start_date, end_date, fixed_price, rate_amount FROM gig_request
WHERE city_id = 3 AND start_date >= DATE '2027-01-01' AND published_at IS NOT NULL
ORDER BY start_date, id LIMIT 15;

-- Q07 Seat usage and remaining capacity
SELECT l.id, l.max_users, count(s.id) AS in_use, l.max_users-count(s.id) AS available
FROM licence l LEFT JOIN licence_seat s ON s.licence_id=l.id AND s.revoked_at IS NULL
WHERE l.id=1 GROUP BY l.id,l.max_users;

-- Q08 Outreach responses by status for one batch
SELECT recipient_status_id, count(*) AS recipients, count(responded_at) AS responses
FROM outreach_recipient WHERE outreach_batch_id=1 GROUP BY recipient_status_id
ORDER BY recipient_status_id;

-- Q09 Latest ledger movements
SELECT id, transaction_timestamp, reference_type, amount, balance_after FROM wallet_ledger
WHERE wallet_id=1 ORDER BY transaction_timestamp DESC, id DESC LIMIT 10;

-- Q10 Delivery attempts for one message
SELECT id, channel_id, delivery_status_id, attempted_at, delivered_at
FROM notification_delivery WHERE notification_id=1 ORDER BY attempted_at DESC, id;

-- Q11 Job funnel totals from daily facts
SELECT job_key, sum(application_count) AS applied, sum(shortlist_count) AS shortlisted,
       sum(interview_count) AS interviewed, sum(offer_count) AS offered,
       sum(joining_count) AS joined
FROM aggregate_job_performance WHERE job_key=1 GROUP BY job_key;
