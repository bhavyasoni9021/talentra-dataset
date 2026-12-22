"""Project-specific acceptance rubric. All thresholds fixed in this module, independent of version."""
from engine import *
from decimal import Decimal
import operator
weights={'Business validity':15,'Referential integrity':15,'Production realism':20,'Completeness':10,'Uniqueness':5,'Cross-module consistency':10,'Temporal realism':10,'Distribution and diversity':5,'Synthetic data safeguards':5,'Reproducibility':5}
assert sum(weights.values())==100
def rows(p):
 with p.open() as f:return list(csv.DictReader(f))
def grade(score):
 return 'Excellent' if score>=8.5 else 'Pass' if score>7 else 'Review' if score>=5 else 'Red'
def assess(folder,report,replay):
 db=connect()
 for t in model:register(db,folder,t)
 checks=rows(report/'checks.csv'); manifest=rows(report/'manifest.csv'); rebuilt=rows(replay)
 assert len(checks)==1325 and len(manifest)==len(rebuilt)==144 and {r['table_name'] for r in manifest}==set(model)=={r['table_name'] for r in rebuilt}
 passed={r['check']:r['result']=='PASS' for r in checks}
 detail=[]
 def test(name,op,target,query,critical=False):
  x=db.execute(query).fetchone()[0] if isinstance(query,str) else query
  ok=x is not None and {'=':operator.eq,'>=':operator.ge,'<=':operator.le,'>':operator.gt}[op](x,target)
  detail.append(dict(category=cat,test=name,observed=x,rule=f'{op} {target}',passed=bool(ok),gate=critical,sql=query if isinstance(query,str) else 'See quality.py and evidence files'))
 def zero(name,q):test(name,'=',0,q,True)
 def group(label,select,n=None):
  a=[v for k,v in passed.items() if select(k)]
  assert a and (n is None or len(a)==n),(label,len(a))
  test(label,'=',len(a),sum(a),True)
 cat='Business validity'
 for label,names in [('Offer eligibility and salary',['Offer experience fits vacancy','Offer covers mandatory skills','Offer salary fits published band','Offer qualification fits at least one option']),('State machine and rejection reasons',['Permitted transitions','Latest application event','Rejected status and reason']),('Money and non-overlap rules',['Running ledger','Refund limits','Subscription overlap','Gig windows'])]:group(label,lambda k:k in names,len(names))
 zero('Impossible pay ranges',"select count(*) from job_salary where is_disclosed and (minimum_salary<0 or maximum_salary<minimum_salary)")
 cat='Referential integrity'
 group('Declared foreign keys',lambda k:' -> ' in k,666)
 group('Lookup values in the correct category',lambda k:k.startswith('Lookup domain '))
 cat='Production realism'
 test('Channels with both hires and non-hires','>=',3,"select count(*) from (select application_source_id from job_application a join lookup_value l on l.id=a.application_status_id group by 1 having countif(code='joined') between 1 and count(*)-1)")
 test('Accepted offers without a joining (%)','>=',1,"select 100.0*countif(j.id is null)/count(*) from job_offer o join lookup_value v on v.id=o.offer_status_id left join candidate_joining j on j.job_offer_id=o.id where v.code='accepted'")
 test('Active seat holders with a recent session (%)','>=',10,"with a as (select distinct user_account_id from licence_seat where revoked_at is null) select 100.0*count(distinct s.user_account_id)/count(distinct a.user_account_id) from a left join identity_session s on a.user_account_id=s.user_account_id and s.started_at>=timestamp '2026-11-19' and s.started_at<timestamp '2026-12-19'")
 test('Different hire counts among hiring employers','>=',3,'select count(distinct n) from (select organisation_key,count(*) n from fact_hiring group by 1)')
 test('Different gig applicant counts','>=',5,'select count(distinct n) from (select gig_request_id,count(*) n from gig_application group by 1)')
 test('Different active seat counts per licence','>=',3,'select count(distinct n) from (select licence_id,count(*) n from licence_seat where revoked_at is null group by 1)')
 test('Most frequent cover letter (%)','<=',10,'select 100.0*max(n)/sum(n) from (select cover_letter,count(*) n from job_application where cover_letter is not null group by 1)')
 test('Jobs posted per active posting organisation, distinct counts','>=',5,'select count(distinct n) from (select organisation_id,count(*) n from job_requirement where published_at is not null group by 1)')
 cat='Completeness'
 for label,tab,fields in [('Core candidate fields','candidate_profile','full_name date_of_birth city_id user_account_id'),('Core application fields','job_application','candidate_profile_id job_requirement_id application_status_id applied_at application_source_id'),('Core job fields','job_requirement','organisation_id job_title job_role_id vacancy_count job_status_id'),('Core offer fields','job_offer','job_application_id job_position_id offered_at currency_code offered_salary')]:
  zero(label+' missing (rows)','select count(*) from '+tab+' where '+' or '.join('nullif(trim('+f+'::varchar),\'\') is null' for f in fields.split()))
 zero('Incomplete disclosed salaries','select count(*) from job_salary where is_disclosed and (minimum_salary is null or maximum_salary is null or currency_code is null)')
 cat='Uniqueness'
 group('Primary keys',lambda k:k.endswith(' key'),144)
 group('Natural and composite keys',lambda k:k.startswith('Unique '),32)
 cat='Cross-module consistency'
 group('Application and hiring facts',lambda k:k in ('Application fact lineage','Successful hires in facts','Accepted offers and positions'),3)
 group('Job and organisation totals',lambda k:k.startswith(('aggregate_job_performance ','aggregate_organisation_performance ')) and not k.endswith((' schema',' key',' time order')),7)
 zero('Referral applications without matching referral',"select count(*) from job_application a join lookup_value l on l.id=a.application_source_id anti join candidate_referral r using(candidate_profile_id,job_requirement_id) where l.code='referral'")
 zero('Ledger recharges unlike payment amount',"select count(*) from wallet_ledger l left join payment_transaction p on l.reference_id=p.id where l.reference_type='payment_transaction' and l.amount is distinct from p.amount")
 zero('Unexplained accepted offers without a join',"""select count(*) from job_offer o join lookup_value v on v.id=o.offer_status_id left join candidate_joining j on j.job_offer_id=o.id left join application_rejection r on r.job_application_id=o.job_application_id left join lookup_value w on w.id=r.rejection_reason_id where v.code='accepted' and j.id is null and w.code is distinct from 'withdrawn_after_acceptance'""")
 cat='Temporal realism'
 group('Audit timestamp ordering',lambda k:k.endswith(' time order'),144)
 zero('Answers created before application','select count(*) from application_answer b join job_application a on a.id=b.job_application_id where b.created_at<a.applied_at')
 test('Distinct application-to-join day counts','>=',20,"select count(distinct date_diff('day',applied_at,joining_date)) from job_application a join job_offer o on o.job_application_id=a.id join candidate_joining j on j.job_offer_id=o.id")
 test('Distinct application-to-offer day counts','>=',10,"select count(distinct date_diff('day',applied_at,offered_at)) from job_application a join job_offer o on o.job_application_id=a.id")
 test('Distinct refund request days','>=',30,"select count(distinct requested_at::date) from refund")
 test('Current offers by distinct application day','>=',15,"select count(distinct applied_at::date) from job_application a join lookup_value v on v.id=a.application_status_id where code='offered'")
 test('Largest share of offers issued in one month (%)','<=',50,"select 100.0*max(n)/sum(n) from (select date_trunc('month',offered_at),count(*) n from job_offer group by 1)")
 cat='Distribution and diversity'
 for label,tab,field,target in [('Distinct closing balances','wallet','current_balance',50),('Distinct refund amounts','refund','refund_amount',20),('Distinct notification titles','notification','notification_title',20),('Distinct completion scores','profile_completion','completion_percentage',20)]:
  test(label,'>=',target,f'select count(distinct {field}) from {tab}')
 test('Distinct applicant counts by job','>=',30,'select count(distinct n) from (select job_requirement_id,count(*) n from job_application group by 1)')
 cat='Synthetic data safeguards'
 zero('Emails outside reserved domain',"select count(*) from (select email from user_account union all select email from candidate_contact) where email is null or not ends_with(email,'@talentra.invalid')")
 zero('Unexpected credential markers',"select count(*) from user_credential where password_hash is null or not starts_with(password_hash,'!synthetic-disabled!')")
 zero('Identifiers without test prefix',"select count(*) from organisation_identifier where identifier_value is null or not starts_with(identifier_value,'TEST-')")
 zero('Non-fictional phone format',"select count(*) from user_account where phone_number is not null and not regexp_full_match(phone_number,'[+]120255501[0-9]{2}')")
 cat='Reproducibility'
 test('Files matching SHA-256 manifest','=',144,sum(sha(folder/(r['table_name']+'.parquet'))==r['sha256'] for r in manifest),True)
 test('Rebuilt logical table fingerprints','=',144,sum(int(r['match']) for r in rebuilt),True)
 db.close()
 scores={}
 for cat,w in weights.items():
  checks_here=[r['passed'] for r in detail if r['category']==cat]
  scores[cat]={'weight':w,'passed':sum(checks_here),'total':len(checks_here),'score':10*sum(checks_here)/len(checks_here)}
 score=sum(v['weight']*v['score']/100 for v in scores.values())
 gate=all(passed.values()) and all(r['passed'] for r in detail if r['gate'])
 return dict(score=score,gate=gate,status=grade(score) if gate else 'Blocked',scores=scores,detail=detail)
if __name__=='__main__':
 folder,report,rebuild,out=map(Path,sys.argv[1:])
 data=assess(folder,report,rebuild)
 out.write_text(json.dumps(data,indent=2,default=str))
 print(data['score'],data['status'],[(r['test'],r['observed']) for r in data['detail'] if not r['passed']])
 if not data['gate'] or data['score']<=7:sys.exit(1)
