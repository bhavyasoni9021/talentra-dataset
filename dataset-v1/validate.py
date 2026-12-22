"""Scan all Parquet tables. Return a nonzero status for any failing check."""
from engine import *
from collections import Counter
ap=argparse.ArgumentParser()
ap.add_argument('folder',type=Path)
ap.add_argument('--report',type=Path,default=Path('reports'))
args=ap.parse_args(); data=args.folder.resolve(); report=args.report.resolve()
report.mkdir(parents=True,exist_ok=True)
db=connect()
db.execute('set temp_directory='+lit(report/'scratch'))
q=db.execute
def one(s):return q(s).fetchone()[0]
results=[]
def check(label,observed,expected=0):
 ok=(observed==expected)
 results.append((label,observed,expected,'PASS' if ok else 'FAIL'))
 if not ok:print('FAIL',label,observed,expected,flush=True)
def rule(label,query):
 check(label,one('select count(*) from ('+query+') t_bad'))
def unique(t,cols):
 rule('Unique '+t+' ('+cols+')',f'select {cols} from {t} group by {cols} having count(*)>1')
start=time.time()
present={p.stem for p in data.glob('*.parquet')}
if present!=set(model):raise ValueError('Unexpected or missing tables '+str(present.symmetric_difference(model)))
numbers={};bounds={}; manifest=[]
for t in model:
 register(db,data,t)
 check(t+' schema',int([a[0] for a in q('describe '+t).fetchall()]!=columns(t)))
 n,nd,mn,mx,stamps=q(f'select count(*),count(distinct id),min(id),max(id),countif(created_at is null or updated_at is null or created_at>updated_at) from {t}').fetchone()
 check(t+' key',n,nd);check(t+' time order',stamps)
 if n==0 or mn<1:raise ValueError('Invalid key in '+t)
 bounds[t]=mn,mx; numbers[t]=n
 path=data/(t+'.parquet')
 manifest.append([model[t]['module'],t,n,len(columns(t)),path.stat().st_size,sha(path)])
print('Primary key scans complete',round(time.time()-start,1),flush=True)
# If every integer between the minimum and maximum occurs exactly once,
# range containment is equivalent to testing membership. Use a real anti join otherwise.
for t in model:
 fast=[];fields=[]
 for f,parent in refs(t).items():
  mn,mx=bounds[parent];label=f'{t}.{f} -> {parent}'
  col='currency_code' if f.endswith('currency_code') else 'id'
  if col=='id' and mx-mn+1==numbers[parent]:
   fast.append(f'count(*) filter(where "{f}" not between {mn} and {mx})');fields.append(label)
  else:rule(label,f'select 1 from {t} a anti join {parent} p on a."{f}"=p.{col} where a."{f}" is not null')
 if fast:
  for field,bad in zip(fields,q(f'select {",".join(fast)} from {t}').fetchone()):check(field,bad)
print('All references checked',round(time.time()-start,1),flush=True)
lookups={d:v for d,v in q('select code,id from lookup_value').fetchall()}
doms={k:(a,b) for k,a,b in q('select category_code,min(v.id),max(v.id) from lookup_category c join lookup_value v on c.id=v.lookup_category_id group by 1').fetchall()}
hist={'job_status_history':'job_status','application_status_history':'application_status','account_status_history':'account_status','device_status_history':'device_status','subscription_history':'subscription_status','support_ticket_history':'ticket_status'}
for t in model:
 for f,r in refs(t).items():
  if r!='lookup_value':continue
  g=f[:-3]
  if g in ('previous_status','new_status'):g=hist[t]
  if g=='recommendation':g='recommendation_id'
  if g=='required_proficiency_level':g='proficiency_level'
  if g=='application_status' and t=='gig_application':g='gig_application_status'
  a,b=doms[g];check('Lookup domain '+t+'.'+f,one(f'select count(*) from {t} where {f} not between {a} and {b}'))
for t,v in dict(candidate_profile=1000000,job_requirement=100000,job_application=5000000,user_account=1067105,fact_hiring=50000,application_rejection=700000,fact_job_application=5000000).items():check(t+' rows',numbers[t],v)
for t,key in [('user_account','email'),('candidate_contact','candidate_profile_id'),('candidate_profile','user_account_id'),('candidate_skill','candidate_profile_id,skill_id'),('candidate_language','candidate_profile_id,language_id'),('skill','lower(skill_name)'),('job_role','lower(role_name)'),('skill_alias','lower(alias_name)'),('candidate_shortlist','candidate_profile_id,job_requirement_id'),('job_application','candidate_profile_id,job_requirement_id'),('job_position','job_requirement_id,position_number'),('job_role_skill','job_role_id,skill_id'),('industry_job_role','job_role_id,industry_id'),('candidate_joining','job_position_id'),('application_rejection','job_application_id'),('resume_version','candidate_profile_id,version_number'),('gig_application','gig_request_id,gig_worker_profile_id'),('gig_assignment','gig_application_id'),('gig_rating','gig_assignment_id,rated_by'),('gig_earning_reference','external_system_id,external_earning_reference'),('outreach_recipient','outreach_batch_id,candidate_profile_id'),('credit_consumption','reference_type,reference_id'),('ui_translation','ui_label_id,language_id'),('lookup_value','lookup_category_id,code'),('payment_transaction','provider_transaction_reference'),('invoice','invoice_number'),('identity_session','session_token_hash'),('registered_device','device_identifier_hash'),('saved_job','candidate_profile_id,job_requirement_id'),('user_role','user_account_id,access_role_id,organisation_id'),('recruiter_mapping','user_account_id,organisation_id'),('community_reaction','community_post_id,user_account_id')]:unique(t,key)
for t,f,counts in [('job_requirement','job_status_id',{'draft':10000,'published':55000,'paused':10000,'closed':15000,'expired':10000}),('job_application','application_status_id',{'applied':2500000,'shortlisted':1000000,'interviewed':500000,'offered':250000,'joined':50000,'rejected':700000})]:
 got=dict(q(f'select code,count(*) from {t} j join lookup_value v on v.id=j.{f} group by code').fetchall())
 for k,n in counts.items():check(t+' status '+k,got.get(k,0),n)
for col,tab,ranges,expected in [('total_experience_months','candidate_profile',[0,24,60,120,999],[300000,250000,200000,150000,100000]),('completion_percentage','profile_completion',[25,50,75,99,100],[100000,200000,300000,250000,150000])]:
 lo=-1
 for hi,n in zip(ranges,expected):
  check(tab+' through '+str(hi),one(f'select count(*) from {tab} where {col}>{lo} and {col}<={hi}'),n);lo=hi
check('Controlled duplicate-like pairs',one("select count(*) from candidate_profile a join candidate_profile b on b.id=a.id+970000 and b.full_name=a.full_name and b.date_of_birth=a.date_of_birth and a.city_id=b.city_id"),30000)
print('Distribution and unique keys checked',round(time.time()-start,1),flush=True)
rules={
'Offer experience fits vacancy':"select 1 from job_offer f join job_application a on a.id=f.job_application_id join job_requirement j on j.id=a.job_requirement_id join candidate_profile p on p.id=a.candidate_profile_id where p.total_experience_months not between j.minimum_experience_months and j.maximum_experience_months",
'Offer covers mandatory skills':"select 1 from job_offer f join job_application a on a.id=f.job_application_id join job_skill s on s.job_requirement_id=a.job_requirement_id and s.is_mandatory anti join candidate_skill u on u.candidate_profile_id=a.candidate_profile_id and u.skill_id=s.skill_id and u.proficiency_level_id>=s.proficiency_level_id",
'Offer salary fits published band':"select 1 from job_offer f join job_application a on a.id=f.job_application_id join job_salary j on j.job_requirement_id=a.job_requirement_id where j.is_disclosed and f.offered_salary not between j.minimum_salary and j.maximum_salary",
'Offer qualification fits at least one option':"select 1 from job_offer f join job_application a on a.id=f.job_application_id where exists (select 1 from job_qualification j where j.job_requirement_id=a.job_requirement_id) and not exists(select 1 from job_qualification j join candidate_education e on e.qualification_id=j.qualification_id and e.grade_value>=j.minimum_percentage where e.candidate_profile_id=a.candidate_profile_id and j.job_requirement_id=a.job_requirement_id)",

'Country and state agree':"select 1 from city c join state s on c.state_id=s.id where s.country_id<>c.country_id",
'Non-routable account emails':"select 1 from user_account where email<>lower(email) or not ends_with(email,'@talentra.invalid')",
'Candidate ages':"select 1 from candidate_profile where date_of_birth not between date '1950-12-19' and date '2008-12-18'",
'Education pairing':"select 1 from candidate_education e anti join qualification_specialisation b using(qualification_id,specialisation_id)",
'Education timeline':"select 1 from candidate_education where start_date>end_date or grade_value>grade_maximum",
'Experience timeline':"select 1 from candidate_experience where start_date>end_date or is_current<>(end_date is null)",
'Experience totals':"""select 1 from candidate_profile p left join (select candidate_profile_id,sum(date_diff('month',start_date,coalesce(end_date,date '2026-12-01'))) m from candidate_experience group by 1) e on p.id=e.candidate_profile_id where coalesce(m,0)<>p.total_experience_months""",
'Primary resume':"select candidate_profile_id from resume_version group by 1 having countif(is_primary)<>1",
'Application resume ownership':"select 1 from job_application a join resume_version r on a.resume_version_id=r.id where r.candidate_profile_id<>a.candidate_profile_id or r.uploaded_at>a.applied_at",
'Application dates':"select 1 from job_application a join job_requirement j on j.id=a.job_requirement_id where j.published_at is null or a.applied_at<j.published_at or a.applied_at::date>j.application_deadline",
'Published vacancy capacity':"select j.id from job_requirement j left join job_position p on j.id=p.job_requirement_id group by j.id,j.vacancy_count having count(p.id)<>j.vacancy_count",
'Latest application event':"""select 1 from job_application a join (select job_application_id,arg_max(new_status_id,changed_at) latest,min(changed_at) initial from application_status_history group by 1) h on a.id=h.job_application_id where a.application_status_id<>latest or a.applied_at<>initial""",
'Initial application history coverage':"select 1 from job_application a anti join (select job_application_id from application_status_history where previous_status_id is null) h on h.job_application_id=a.id",
'Permitted transitions':"""select 1 from application_status_history h join lookup_value s on s.id=h.new_status_id left join lookup_value p on p.id=h.previous_status_id where case when p.code is null then s.code<>'applied' when p.code in ('joined','rejected') then true else s.code<>'rejected' and h.new_status_id<>h.previous_status_id+1 end""",
'Event ordering and previous state':"""select 1 from (select previous_status_id,lag(new_status_id) over(partition by job_application_id order by changed_at) prior_value from application_status_history) t where previous_status_id is distinct from prior_value""",
'Answers match questions and jobs':"""select 1 from application_answer x join job_application a on x.job_application_id=a.id join questionnaire_question q on q.id=x.questionnaire_question_id join job_questionnaire j on j.id=q.job_questionnaire_id left join question_option opt on x.question_option_id=opt.id where a.job_requirement_id<>j.job_requirement_id or opt.questionnaire_question_id<>q.id""",
'Mandatory answers':"""select 1 from (select a.id x,q.id y from job_application a join job_questionnaire j using(job_requirement_id) join questionnaire_question q on q.job_questionnaire_id=j.id where q.is_required) r anti join application_answer b on b.job_application_id=r.x and b.questionnaire_question_id=r.y""",
'Interviews follow application':"select 1 from interview i join job_application a on a.id=i.job_application_id where i.scheduled_at<a.applied_at or i.completed_at<i.scheduled_at",
'Accepted offers and positions':"""select 1 from candidate_joining j join job_offer f on j.job_offer_id=f.id join job_application a on a.id=f.job_application_id join job_position p on p.id=j.job_position_id join lookup_value l on l.id=f.offer_status_id join lookup_value s on s.id=a.application_status_id where f.job_position_id<>p.id or p.job_requirement_id<>a.job_requirement_id or l.code<>'accepted' or s.code<>'joined' or j.joining_date<f.offered_at::date or p.filled_at::date<>j.joining_date""",
'Offer windows':"select 1 from job_offer f join lookup_value l on l.id=f.offer_status_id where offered_at::date>expiry_date or l.code='pending' and expiry_date<date '2026-12-18'",
'Rejected status and reason':"select 1 from application_rejection r join job_application a on a.id=r.job_application_id join lookup_value l on l.id=a.application_status_id where l.code<>'rejected' or r.rejection_reason_id is null",
'Recruiter ownership':"select 1 from candidate_shortlist s join job_requirement j on s.job_requirement_id=j.id anti join recruiter_mapping r on r.organisation_id=j.organisation_id and r.user_account_id=s.shortlisted_by",
'Sourcing scope':"select 1 from sourcing_request s join job_requirement j on s.job_requirement_id=j.id where not j.is_open_to_consultants or j.organisation_id<>s.organisation_id",
'Sourcing shortlist link':"select 1 from sourcing_request_shortlist b join sourcing_request s on b.sourcing_request_id=s.id join candidate_shortlist l on l.id=b.candidate_shortlist_id where l.job_requirement_id<>s.job_requirement_id",
'Accepted gig handoff':"select 1 from gig_application a join lookup_value v on a.application_status_id=v.id left join gig_assignment g on g.gig_application_id=a.id where (v.code='accepted')<>(g.id is not null)",
'Gig windows':"""select 1 from (select start_date,lag(end_date) over(partition by gig_worker_profile_id order by start_date) prior_end from gig_assignment s join gig_application a on a.id=s.gig_application_id join gig_request r on r.id=a.gig_request_id) x where start_date<=prior_end""",
'Completed gig ratings':"select 1 from gig_rating r join gig_assignment s on r.gig_assignment_id=s.id where completed_at is null or rated_at<completed_at or rating_score not between 1 and 5",
'Licence ownership':"select 1 from licence l join organisation_subscription s on s.id=l.organisation_subscription_id where l.organisation_id<>s.organisation_id",
'Active seat limits':"select l.id from licence l join licence_seat s on s.licence_id=l.id where revoked_at is null group by l.id,l.max_users having count(*)>l.max_users or count(*)<>count(distinct user_account_id)",
'Device and session identity':"select 1 from identity_session s join registered_device d on d.id=s.registered_device_id where s.user_account_id<>d.user_account_id or s.started_at>=s.expires_at or d.registered_at>s.started_at",
'Login status and account state':"select 1 from login_history a join lookup_value v on v.id=a.login_status_id join user_account u on u.id=a.user_account_id join lookup_value z on z.id=u.account_status_id where v.code='success' and z.code<>'active'",
'Subscription overlap':"select 1 from (select start_date,lag(end_date) over(partition by organisation_id order by start_date) p from organisation_subscription) t where p>=start_date",
'Refund limits':"select p.id from refund r join payment_transaction p on p.id=r.payment_transaction_id group by p.id,p.amount,p.currency_id having sum(r.refund_amount)>p.amount or min(r.currency_id)<>p.currency_id",
'Wallet closing balances':"select w.id from wallet w join wallet_ledger l on w.id=l.wallet_id group by w.id,w.current_balance having sum(l.amount)<>w.current_balance or w.current_balance<0",
'Running ledger':"select 1 from (select balance_after,sum(amount) over(partition by wallet_id order by transaction_timestamp,id) s from wallet_ledger) q where balance_after<>s or s<0",
'Profile download debits':"select 1 from profile_download_history h join wallet_ledger l on h.wallet_ledger_id=l.id where l.reference_id<>h.id or l.reference_type<>'profile_download_history' or l.wallet_id<>h.organisation_id or -l.amount<>h.credits_consumed",
'Outreach debits':"select 1 from outreach_batch b anti join credit_consumption c on c.reference_type='outreach_batch' and c.reference_id=b.id and c.credits_consumed=b.total_recipients",
'Application fact lineage':"select 1 from fact_job_application f join job_application a on f.application_id=a.id where f.candidate_key<>a.candidate_profile_id or f.job_key<>a.job_requirement_id or a.application_status_id<>f.application_status_id",
'Successful hires in facts':"select 1 from fact_hiring f anti join (select o.job_application_id from candidate_joining j join job_offer o on j.job_offer_id=o.id) h on h.job_application_id=f.application_id",
'Correct publication grain':"select 1 from job_requirement j left join fact_job_posting f on f.job_requirement_id=j.id where (j.published_at is null)<>(f.id is null)",
}
for label,query in rules.items():rule(label,query)
for t,col,n in [('aggregate_organisation_performance','application_count',5000000),('aggregate_organisation_performance','hiring_count',50000),('aggregate_job_performance','application_count',5000000),('aggregate_job_performance','joining_count',50000),('aggregate_job_performance','offer_count',numbers['job_offer']),('aggregate_job_performance','shortlist_count',numbers['candidate_shortlist']-30000),('aggregate_organisation_performance','revenue_amount',one('select sum(amount) from fact_subscription_revenue'))]:
 check(t+' '+col,one(f'select sum({col}) from {t}'),n)
for fname,header,listing in [('checks',['check','observed','expected','result'],results),('manifest',['module','table_name','rows','columns','bytes','sha256'],manifest)]:
 with (report/(fname+'.csv')).open('w',encoding='utf8',newline='') as f:
  w=csv.writer(f);w.writerow(header);w.writerows(listing)
summary={'tables':len(model),'rows':sum(numbers.values()),'parquet_bytes':sum(m[-2] for m in manifest),'relationships_checked':sum(len(refs(t)) for t in model),'checks':len(results),'failed':sum(r[-1]=='FAIL' for r in results)}
(report/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(summary,round(time.time()-start,1),'seconds')
if summary['failed']:sys.exit(1)
