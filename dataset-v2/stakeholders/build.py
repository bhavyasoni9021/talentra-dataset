"""Compute operational KPIs on both local releases. Requires duckdb 1.4.4."""
from pathlib import Path
import json,csv,duckdb,re
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
metrics=[]
def group(name,owner,cadence,decision,missing):
 global context
 context=dict(role=name,owner=owner,cadence=cadence,decision=decision,missing=missing)
def add(title,target,definition,action,q,unit='%'):
 sql='SELECT '+q if not q.startswith(('WITH ','SELECT ')) else q
 metrics.append(dict(**context,id='K%02d'%(len(metrics)+1),title=title,target=target,definition=definition,action=action,unit=unit,sql=sql.strip()))
def rate(title,target,base,condition,definition,action):
 add(title,target,definition,action,f'count(*) FILTER (WHERE {condition}) AS numerator, count(*) AS denominator FROM {base}')
def stat(title,target,unit,base,expression,definition,action):
 add(title,target,definition,action,f'{expression} AS value, count(*) AS observations FROM {base}',unit)
def old(metric,target,action):
 r=business[metric]
 add(metric,target,r['definition'],action,r['sql'].strip().rstrip(';'),r['unit'])
with (ROOT/'dataset-v2/reports/business-kpis.csv').open(encoding='utf-8-sig') as f:
 business={r['metric']:r for r in csv.DictReader(f)}
group('Business leadership','Chief operating officer','Monthly','Is demand translating into hires across the employer base?','Margin requires acquisition and servicing costs.')
old('Hiring employers','>=70','Review employers with published jobs and no hires.')
old('Application to joining','>=1.2','Compare mature application cohorts before changing acquisition spend.')
old('Net subscription revenue',None,'Compare captures and refunds against an approved budget.')
group('Employer organisations','Employer account manager','Weekly','Where are vacancies staying open or losing applicants?','Vacancy cost needs daily cost and productivity data.')
old('Time to fill','<=60','Separate hard-to-fill roles from employers with slow decisions.')
rate('Unfilled after 90 days','<=25',"job_position p JOIN job_requirement j ON j.id=p.job_requirement_id WHERE j.published_at::date<=DATE '2026-09-19'",'p.filled_at IS NULL OR p.filled_at::date>j.published_at::date+90','Positions without a fill by day 90 / positions published at least 90 days ago, including closed vacancies.','Check cancelled positions separately before committing new headcount.')
rate('Recruiter coverage','>=95','(SELECT DISTINCT organisation_id FROM job_requirement WHERE published_at IS NOT NULL) j','EXISTS (SELECT 1 FROM recruiter_mapping r WHERE r.organisation_id=j.organisation_id AND r.revoked_at IS NULL)','Publishing organisations with an unrevoked recruiter mapping / all publishing organisations.','Assign an owner to uncovered accounts.')
group('Hiring managers','Head of talent acquisition','Weekly','Which hiring decisions delay a start?','Quality of hire needs post-start performance reviews.')
old('Decision acceptance','>=75','Review declined offers by role and compensation band.')
old('Acceptance to joining','>=95','Review withdrawal reasons before scheduling onboarding.')
rate('Starts by expected date','>=90','candidate_joining c JOIN job_offer o ON o.id=c.job_offer_id WHERE o.expected_joining_date IS NOT NULL AND c.joining_date IS NOT NULL','c.joining_date<=o.expected_joining_date','Starts on or before the expected date / starts with both dates.','Check notice periods and onboarding dependencies.')
group('Recruiters','Recruitment operations lead','Daily','Which offers should the team review today?','An offer follow-up SLA needs call and reply logs.')
old('Time to offer','<=14','Review applications delayed at interview or approval.')
rate('Offers due in three days',None,"job_offer o JOIN lookup_value l ON o.offer_status_id=l.id WHERE l.code='pending'","o.expiry_date BETWEEN DATE '2026-12-19' AND DATE '2026-12-21'",'Pending offers due 19–21 Dec / all pending offers.','Sort the queue by expiry date and check replies.')
add('Replacement offers due','', 'Distinct positions with a new pending offer due 19–21 Dec after an earlier accepted applicant withdrew.','Review the oldest withdrawal first within each deadline.',"""count(DISTINCT b.job_position_id) AS positions, count(DISTINCT b.id) AS offers
FROM job_offer b JOIN lookup_value v ON b.offer_status_id=v.id
JOIN job_offer a ON b.job_position_id=a.job_position_id AND a.job_application_id<>b.job_application_id
JOIN lookup_value av ON av.id=a.offer_status_id JOIN application_rejection r ON r.job_application_id=a.job_application_id
JOIN lookup_value reason ON r.rejection_reason_id=reason.id
WHERE av.code='accepted' AND reason.code='withdrawn_after_acceptance' AND r.rejected_at<b.offered_at AND v.code='pending'
AND b.expiry_date BETWEEN DATE '2026-12-19' AND DATE '2026-12-21'""",'positions')
group('Interview panel','Interview coordinator','Daily','Where is the panel holding up decisions?','Feedback timeliness needs a submission timestamp.')
rate('Feedback coverage','>=95','interview i WHERE completed_at IS NOT NULL','EXISTS (SELECT 1 FROM interview_feedback f WHERE f.interview_id=i.id)','Completed interviews with feedback / all completed interviews.','Ask panel members to close missing evaluations.')
rate('Cancelled interviews','<=5','interview i JOIN lookup_value l ON l.id=i.interview_status_id',"l.code='cancelled'",'Cancelled interview records / all rounds including future bookings.','Review cancellation patterns by round.')
rate('Overdue scheduled rounds','=0',"interview i JOIN lookup_value l ON l.id=i.interview_status_id WHERE l.code='scheduled'","scheduled_at<DATE '2026-12-18' AND completed_at IS NULL",'Unfinished scheduled rounds dated before 18 Dec / all scheduled rounds.','Reconcile attendance before sending reminders.')
group('Candidates','Candidate experience lead','Weekly','Are candidates moving through the process on time?','Satisfaction requires direct candidate surveys.')
old('Candidate participation','>=90','Explore onboarding obstacles for profiles with no applications.')
old('Time to join','<=60','Identify the longest interval from application to start among joiners.')
rate('Still applied after 30 days','<=15',"job_application a JOIN lookup_value l ON l.id=a.application_status_id WHERE applied_at::date<=DATE '2026-11-18'","l.code='applied'",'Applications still at applied / submissions aged at least 30 calendar days.','Review old applications for missing status updates.')
group('Learning and onboarding','Product onboarding lead','Weekly','Which onboarding steps need assistance?','Learning impact requires pre-course and post-course tests.')
old('Fully completed profiles','>=25','Check missing sections on incomplete profiles.')
rate('Course completion','>=60','course_enrolment','completion_date IS NOT NULL','Dated completions / all enrolments including ongoing courses.','Compare enrolment cohorts and course duration.')
rate('Assessment completion','>=85','candidate_assessment WHERE started_at IS NOT NULL','completed_at IS NOT NULL','Finished attempts / started attempts including repeat attempts.','Inspect incomplete attempts for timeouts.')
group('Sourcing consultants','Sourcing manager','Weekly','Which outreach requests need a response?','Attribution needs a verified campaign-to-application link.')
old('Consultant acceptance','>=60','Review declined and pending requests separately.')
old('Outreach response','>=35','Compare message templates by batch before changing volume.')
rate('Late sourcing requests','<=5',"sourcing_request WHERE due_date<DATE '2026-12-18'","closed_at IS NULL OR closed_at::date>due_date",'Open or late closures / requests due before 18 Dec, including cancellations.','Check the status of overdue briefs with their owner.')
group('Growth and referrals','Acquisition lead','Monthly','Which sources contribute applications and starts?','Cost per hire needs spend by channel. Source outcomes are simulated.')
rate('Referral application share',None,'job_application a JOIN lookup_value v ON v.id=a.application_source_id',"v.code='referral'",'Applications tagged referral / all submitted applications.','Compare source mix across job families.')
rate('Referral conversion',None,"job_application a JOIN lookup_value v ON v.id=a.application_source_id JOIN lookup_value s ON s.id=a.application_status_id WHERE v.code='referral'","s.code='joined'",'Joined referral applications / all referral applications.','Check generator bias before drawing channel conclusions.')
rate('Referral event completion','>=50','referral_event','completed_at IS NOT NULL','Completed referral events / all referral events. These are separate from job applications.','Inspect incomplete invitations by age.')
group('Gig workers','Gig worker success lead','Weekly','Do workers receive decisions and earnings records?','Payout timeliness needs settlement dates from the external provider.')
rate('Decisions within seven days','>=90',"gig_application WHERE applied_at::date<=DATE '2026-12-11'","decision_at BETWEEN applied_at AND applied_at+INTERVAL '7 days'",'Applications decided within 168 hours / applications at least seven UTC dates old.','Contact requesters with unresolved applications.')
rate('Earnings recorded','>=95','gig_assignment a WHERE completed_at IS NOT NULL','EXISTS (SELECT 1 FROM gig_earning_reference e WHERE e.gig_assignment_id=a.id)','Completed assignments with an earnings reference / completed assignments.','Reconcile missing references with the external platform.')
stat('Mean worker rating',None,'points','gig_rating WHERE rating_score IS NOT NULL','avg(rating_score)','Mean of submitted rating records, excluding unrated assignments.','Pair ratings with review coverage before comparing workers.')
group('Gig clients','Marketplace operations lead','Weekly','Is project work reaching completion?','Dispute rates need dispute records.')
old('Assignment completion','>=90','Split unfinished assignments into future and overdue work.')
rate('Assignments rated','>=60','gig_assignment a WHERE completed_at IS NOT NULL','EXISTS (SELECT 1 FROM gig_rating r WHERE r.gig_assignment_id=a.id)','Completed assignments with at least one rating / all completed assignments.','Ask clients for missing reviews.')
rate('Requests without applicants','<=10',"gig_request r WHERE r.published_at::date<=DATE '2026-12-11'",'NOT EXISTS (SELECT 1 FROM gig_application a WHERE a.gig_request_id=r.id)','Published requests at least seven days old without an application / all such requests.','Review pricing and required skills on empty requests.')
group('Licence administrators','Licence administrator','Monthly','Which paid capacity is idle?','Seat cost requires allocated licence charges.')
old('Seat utilisation','>=70','Review unused capacity before renewals.')
old('Active holders in 30 days','>=60','Confirm seat needs with inactive holders.')
rate('Above licence capacity','=0',"licence l JOIN lookup_value v ON v.id=l.licence_status_id WHERE v.code='active'",'(SELECT count(*) FROM licence_seat s WHERE s.licence_id=l.id AND revoked_at IS NULL)>l.max_users','Active licences exceeding their seat cap / active licences.','Reconcile excess seat assignments immediately.')
group('Subscription success','Customer success lead','Weekly','Which subscriptions need renewal conversations?','Recurring revenue needs billing-period normalisation and proration.')
sub="organisation_subscription s JOIN lookup_value v ON v.id=s.subscription_status_id WHERE v.code='active'"
rate('Automatic renewal enabled','>=75',sub,'s.auto_renew','Active subscriptions with auto-renewal / active subscriptions.','Check renewal preference with the account owner.')
rate('Manual renewals due',None,sub,"NOT s.auto_renew AND end_date BETWEEN DATE '2026-12-19' AND DATE '2027-01-17'",'Active subscriptions ending in the next 30 days without auto-renewal / active subscriptions.','Prepare the upcoming manual-renewal queue.')
rate('Expired subscriptions',None,'organisation_subscription s JOIN lookup_value v ON v.id=s.subscription_status_id',"v.code='expired'",'Expired subscription records / all historical subscription records. This is a stock measure, not churn.','Link consecutive contracts before estimating lost customers.')
group('Finance and billing','Finance controller','Monthly','Do captured amounts and credits reconcile?','Recognised revenue needs an accounting schedule and tax treatment.')
old('Refunds paid',None,'Review successful refunds separately from failed requests.')
rate('Payment success','>=95','payment_transaction p JOIN lookup_value v ON v.id=p.transaction_status_id',"v.code='successful'",'Successful payment transactions / all attempts including pending and recharges.','Inspect retries and provider failures separately.')
rate('Overdue invoice share','<=5',"invoice i JOIN lookup_value v ON v.id=i.invoice_status_id WHERE i.due_date<DATE '2026-12-18' AND v.code NOT IN ('draft','cancelled')","v.code='overdue'",'Invoices flagged overdue / past-due-date invoices excluding drafts and cancellations.','Review balances with collections before outreach.')
group('Wallet operations','Payments operations lead','Daily','Are credit and ledger balances consistent?','Cash settlement needs provider reconciliation files.')
rate('Negative wallets','=0','wallet','current_balance<0','Wallets below zero / all wallet records.','Audit postings on each negative wallet.')
rate('Successful credit use','>=98','credit_consumption c JOIN lookup_value v ON v.id=c.consumption_status_id',"v.code='successful'",'Successful credit consumption events / all consumption attempts.','Separate balance failures from service failures.')
rate('Negative ledger entries','=0','wallet_ledger','balance_after<0','Entries ending below zero / all ledger entries.','Trace the first negative entry per affected wallet.')
group('Identity and security','Identity operations lead','Daily','Which access failures need investigation?','Fraud attribution requires confirmed incidents.')
old('Login success','>=90','Split failed attempts by failure reason and account status.')
rate('Unmatched login accounts','<=2','login_history','user_account_id IS NULL','Attempts without a linked user ID / all login attempts.','Check unknown-account spikes by day.')
rate('Locked accounts','<=1','user_account u JOIN lookup_value v ON v.id=u.account_status_id',"v.code='locked'",'Currently locked accounts / all user accounts.','Review the recovery queue and lock reasons.')
group('Trust and privacy','Data protection lead','Weekly','Which verification and consent records need review?','Consent enforcement needs purpose-level access logs.')
old('Identifier verification','>=95','Review unverified organisation identifiers by type.')
rate('Consent withdrawals',None,'consent_record','withdrawn_at IS NOT NULL','Consent records with a withdrawal timestamp / all recorded decisions.','Check that downstream systems honour withdrawals.')
rate('Invalid consent chronology','=0','consent_record WHERE withdrawn_at IS NOT NULL','withdrawn_at<recorded_at','Withdrawals dated before recording / withdrawals with timestamps.','Isolate inconsistent consent records.')
group('Messaging','Communications lead','Daily','Do messages reach users and receive attention?','Channel impact requires controlled delivery experiments.')
old('Delivery success','>=98','Inspect unsuccessful attempts by provider and channel.')
old('Messages read','>=65','Test message relevance against an opt-in cohort.')
rate('Slow deliveries','<=5','notification_delivery WHERE delivered_at IS NOT NULL',"delivered_at>attempted_at+INTERVAL '5 minutes'",'Deliveries taking over five minutes / delivered attempts.','Inspect channel queues during delivery spikes.')
group('Customer support','Support lead','Daily','Which unresolved tickets need escalation?','First response time needs an agent reply event.')
rate('Urgent backlog over 24 hours','=0',"support_ticket t JOIN lookup_value p ON p.id=t.priority_id WHERE p.code='urgent' AND t.created_at<DATE '2026-12-18'",'resolved_at IS NULL','Unresolved urgent tickets / urgent tickets opened before 18 Dec.','Assign an escalation owner for each unresolved ticket.')
rate('Resolved within 48 hours','>=90',"support_ticket WHERE created_at<DATE '2026-12-17'","resolved_at BETWEEN created_at AND created_at+INTERVAL '48 hours'",'Tickets resolved in at most 48 hours / tickets with a full 48-hour observation window.','Review late and unresolved tickets by priority.')
stat('Median resolution time','<=24','hours','support_ticket WHERE resolved_at IS NOT NULL','median(epoch(resolved_at-created_at)/3600)','Median elapsed hours for resolved tickets only.','Review together with open tickets to avoid selection bias.')
group('Community','Community manager','Weekly','Which posts and alerts engage members?','Reach and click-through require impression events.')
rate('Posts with reactions','>=50','community_post p WHERE published_at IS NOT NULL','EXISTS (SELECT 1 FROM community_reaction r WHERE r.community_post_id=p.id)','Published posts with reactions / posts with a publication timestamp.','Review topics with no reactions.')
rate('Active job alerts',None,'job_alert_preference','is_active','Active alert configurations / all saved configurations.','Review expired preferences before outreach.')
rate('Published posts',None,'community_post','published_at IS NOT NULL','Posts ever published / all posts including drafts.','Separate draft work from moderation delays.')
group('Data stewardship','Master data owner','Weekly','Are stored identifiers and locations usable?','Real-world geographic accuracy needs an independent reference.')
old('Invalid city links','=0','Repair missing state and country links before location analysis.')
rate('Missing city coordinates','=0','city','latitude IS NULL OR longitude IS NULL','Cities missing at least one coordinate / all cities.','Verify the source before geocoding missing records.')
rate('Skills without categories','=0','skill s','NOT EXISTS (SELECT 1 FROM skill_category c WHERE c.id=s.skill_category_id)','Skills lacking a valid category / skills.','Reconcile the skill taxonomy.')
group('Reporting and analytics','Analytics engineering lead','Daily','Can summaries be reconciled to transaction records?','Freshness needs an agreed refresh schedule.')
old('Application count gap','=0','Rebuild daily job cohorts after tracing dropped rows.')
old('Hiring count gap','=0','Trace join events through organisation aggregates.')
old('Revenue gap','=0','Check capture and refund dates against finance totals.')
group('Platform reliability','Platform operations lead','Daily','Which analytics refreshes need recovery?','Uptime and API latency need live service telemetry.')
rate('Refresh success','>=99','analytics_refresh_log a JOIN lookup_value v ON v.id=a.refresh_status_id',"v.code='completed'",'Completed refresh runs / all logged refreshes.','Investigate failed runs by data mart.')
stat('Refresh p95','<=15','minutes','analytics_refresh_log WHERE refresh_completed_at IS NOT NULL','quantile_cont(epoch(refresh_completed_at-refresh_started_at)/60,0.95)','95th percentile of elapsed minutes for finished refreshes.','Check the slowest refresh jobs before resizing resources.')
rate('Errors missing trace IDs','=0','error_log','correlation_id IS NULL','Error rows without correlation IDs / all errors.','Restore trace propagation for affected modules.')
group('Dataset quality','Simulation QA lead','Per release','Which generator patterns limit operational conclusions?','Statistical realism requires a comparable independent dataset.')
stat('Early application answers','=0','rows','application_answer b JOIN job_application a ON a.id=b.job_application_id','count(*) FILTER (WHERE b.created_at<a.applied_at)','Answer rows dated before their application.','Correct the answer timestamp generator.')
stat('Profile score diversity','>=20','scores','profile_completion','count(DISTINCT completion_percentage)','Distinct profile completion scores across scored profiles.','Derive scores from more independent components.')
add('Peak offer month','<=50','Offers in the busiest UTC month / all issued offers.','Distribute pending offers across rolling windows.',"max(n) AS numerator, sum(n) AS denominator FROM (SELECT date_trunc('month',offered_at), count(*) n FROM job_offer GROUP BY 1)")
def grade(v,t):
 if v is None:return 'No data'
 if not t:return 'Monitor'
 n=float(t.lstrip('<>='))
 return 'Met' if (v>=n if t.startswith('>') else v<=n if t.startswith('<') else v==n) else 'Review'
def build():
 for ver in ['v1','v2']:
  d=ROOT/('dataset-'+ver)/'data'
  db=duckdb.connect()
  db.execute("SET threads=4; SET TimeZone='UTC'; SET memory_limit='1600MB'")
  for f in d.glob('*.parquet'):db.read_parquet(str(f)).create_view(f.stem)
  for m in metrics:
   try:
    m['target']=m['target'] or None
    a,b=db.execute(m['sql']).fetchone()
    a=float(a) if a is not None else None
    b=float(b) if b is not None else None
    v=(100*a/b if b and a is not None else None) if m['unit']=='%' else (a/b if m['unit']=='ratio' and b else a)
    m[ver]=dict(value=v,n=a,d=b,state=grade(v,m['target']))
   except Exception as e:print(ver,m['id'],e);raise
  db.close()
 (BASE/'metrics.json').write_text(json.dumps(metrics,indent=2,ensure_ascii=False)+'\n')
 with (BASE/'scorecard.csv').open('w',newline='') as f:
  writer=csv.writer(f,lineterminator='\n')
  fields=['id','role','owner','cadence','decision','title','unit','definition','target']
  writer.writerow(fields+['v1','v2','v2_raw_first','v2_raw_second','v2_status','action','missing','sql'])
  for m in metrics:writer.writerow([m[k] for k in fields]+[m['v1']['value'],m['v2']['value'],m['v2']['n'],m['v2']['d'],m['v2']['state'],m['action'],m['missing'],m['sql']])
 print(len(metrics),'KPIs',len(set(m['role'] for m in metrics)),'perspectives')
if __name__=='__main__':build()
