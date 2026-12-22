-- Talentra 2.0 / December 18, 2026 UTC / use SET search_path=talentra,pg_catalog in PostgreSQL.
-- Each row returns numerator, denominator. Scalar metrics use denominator 1.
-- M01|Master data|Invalid city links|rows|Cities without a valid country or matching state, allowing a null state for Singapore
SELECT count(*),1 FROM city c LEFT JOIN state s ON s.id=c.state_id AND s.country_id=c.country_id LEFT JOIN country y ON y.id=c.country_id WHERE y.id IS NULL OR (s.id IS NULL AND (c.state_id IS NOT NULL OR y.country_code<>'SG'));
-- M02|Candidate success|Fully completed profiles|%|Profiles at 100 points / all scored profiles
SELECT count(*) FILTER (WHERE completion_percentage=100),count(*) FROM profile_completion;
-- M02|Candidate success|Candidate participation|%|Distinct applicants / total candidate profiles
SELECT count(DISTINCT candidate_profile_id),(SELECT count(*) FROM candidate_profile) FROM job_application;
-- M03|Recruitment|Applications per posting|ratio|Applications / all ever-published requirements, including closed jobs
SELECT count(*),(SELECT count(*) FROM job_requirement WHERE published_at IS NOT NULL) FROM job_application;
-- M03|Recruitment|Application to joining|%|Confirmed joins / all applications, including unresolved cases
SELECT count(*),(SELECT count(*) FROM job_application) FROM candidate_joining;
-- M03|Recruitment|Decision acceptance|%|Accepted offers / accepted plus declined, excluding pending and expired
SELECT count(*) FILTER (WHERE v.code='accepted'),count(*) FILTER (WHERE v.code IN ('accepted','declined')) FROM job_offer o JOIN lookup_value v ON v.id=o.offer_status_id;
-- M03|Recruitment|Acceptance to joining|%|Confirmed joins / accepted offers, including later withdrawals
SELECT (SELECT count(*) FROM candidate_joining),count(*) FROM job_offer o JOIN lookup_value v ON v.id=o.offer_status_id WHERE v.code='accepted';
-- M03|Recruitment|Time to offer|days|Median calendar days from application to offer, all issued offers
SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY CAST(o.offered_at AS date)-CAST(a.applied_at AS date)),1 FROM job_offer o JOIN job_application a ON a.id=o.job_application_id;
-- M03|Recruitment|Time to fill|days|Median calendar days from publication to filling a position, filled positions only
SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY CAST(p.filled_at AS date)-CAST(j.published_at AS date)),1 FROM job_position p JOIN job_requirement j ON j.id=p.job_requirement_id WHERE p.filled_at IS NOT NULL;
-- M03|Recruitment|Time to join|days|Median calendar days from application to confirmed start, joiners only
SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY j.joining_date-CAST(a.applied_at AS date)),1 FROM candidate_joining j JOIN job_offer o ON o.id=j.job_offer_id JOIN job_application a ON a.id=o.job_application_id;
-- M04|Identity|Login success|%|Successful attempts / all attempts including unknown accounts
SELECT count(*) FILTER (WHERE code='success'),count(*) FROM login_history h JOIN lookup_value v ON h.login_status_id=v.id;
-- M05|Employer operations|Identifier verification|%|Verified identifier records / all verification records
SELECT count(*) FILTER (WHERE code='verified'),count(*) FROM organisation_verification h JOIN lookup_value v ON h.verification_status_id=v.id;
-- M05|Employer operations|Hiring employers|%|Distinct employers with confirmed hires / organisations that published
SELECT count(DISTINCT organisation_key),(SELECT count(DISTINCT organisation_id) FROM job_requirement WHERE published_at IS NOT NULL) FROM fact_hiring;
-- M06|Gig operations|Assignment completion|%|Completed assignments / all assignments including future starts
SELECT count(*) FILTER (WHERE completed_at IS NOT NULL),count(*) FROM gig_assignment;
-- M07|Licensing|Seat utilisation|%|Unrevoked seats / capacity on active licences, weighted by capacity
WITH live AS (SELECT l.id,max_users FROM licence l JOIN lookup_value v ON v.id=l.licence_status_id WHERE v.code='active') SELECT (SELECT count(*) FROM licence_seat s JOIN live l ON s.licence_id=l.id WHERE revoked_at IS NULL),sum(max_users) FROM live;
-- M07|Licensing|Active holders in 30 days|%|Unique current holders with a session starting Nov 19 to Dec 18 / unique current holders
WITH a AS (SELECT DISTINCT user_account_id FROM licence_seat WHERE revoked_at IS NULL) SELECT count(DISTINCT s.user_account_id),count(DISTINCT a.user_account_id) FROM a LEFT JOIN identity_session s ON s.user_account_id=a.user_account_id AND s.started_at>=DATE '2026-11-19' AND s.started_at<DATE '2026-12-19';
-- M08|Sourcing|Consultant acceptance|%|Accepted requests / all consultant requests including pending
SELECT count(*) FILTER (WHERE code='accepted'),count(*) FROM consultant_request h JOIN lookup_value v ON v.id=h.request_status_id;
-- M08|Sourcing|Outreach response|%|Recipients who responded / all recipients
SELECT count(responded_at),count(*) FROM outreach_recipient;
-- M09|Finance|Net subscription revenue|INR|Successful subscription captures less successful refunds, excluding wallet recharges
SELECT sum(amount),1 FROM fact_subscription_revenue;
-- M09|Finance|Refunds paid|INR|Sum of successful refund amounts only
SELECT sum(refund_amount),1 FROM refund r JOIN lookup_value v ON v.id=r.refund_status_id WHERE code='successful';
-- M10|Communications|Delivery success|%|Delivered attempts / all channel attempts
SELECT count(delivered_at),count(*) FROM notification_delivery;
-- M10|Communications|Messages read|%|Read messages / all notifications, counted once per notification
SELECT count(read_at),count(*) FROM notification;
-- M11|Reporting|Application count gap|rows|Absolute difference between job cohort totals and source applications
SELECT abs(sum(application_count)-(SELECT count(*) FROM job_application)),1 FROM aggregate_job_performance;
-- M11|Reporting|Hiring count gap|rows|Absolute difference between organisation totals and actual joins
SELECT abs(sum(hiring_count)-(SELECT count(*) FROM candidate_joining)),1 FROM aggregate_organisation_performance;
-- M11|Reporting|Revenue gap|INR|Absolute difference between reported revenue and captured subscriptions net of paid refunds
WITH sales AS (SELECT sum(t.amount) a FROM payment_transaction t JOIN payment_order p ON t.payment_order_id=p.id JOIN lookup_value v ON v.id=t.transaction_status_id WHERE v.code='successful' AND p.organisation_subscription_id IS NOT NULL), credits AS (SELECT sum(r.refund_amount) a FROM refund r JOIN lookup_value v ON v.id=r.refund_status_id JOIN payment_transaction t ON t.id=r.payment_transaction_id JOIN payment_order p ON p.id=t.payment_order_id WHERE v.code='successful' AND p.organisation_subscription_id IS NOT NULL) SELECT abs(sum(revenue_amount)-(SELECT a FROM sales)+(SELECT a FROM credits)),1 FROM aggregate_organisation_performance;
