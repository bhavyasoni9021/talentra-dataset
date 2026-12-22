"""Create a 120-row balanced preview plus a small foreign-key-closed import fixture."""
from engine import *
from collections import defaultdict
db=connect()
for t in model:register(db,BASE/'data',t)
q=db.execute
q("""create temp table picks as select id from job_application qualify row_number() over(partition by application_status_id order by id)<=20""")
q("""copy (select a.id application_id,c.id candidate_id,full_name,city_name candidate_city,total_experience_months,j.id job_id,job_title,organisation_name,v.code application_status,applied_at::date application_date,w.code application_source
from picks x join job_application a using(id) join candidate_profile c on c.id=a.candidate_profile_id join city d on d.id=c.city_id join job_requirement j on j.id=a.job_requirement_id join organisation o on o.id=j.organisation_id join lookup_value v on v.id=a.application_status_id join lookup_value w on w.id=a.application_source_id order by a.id) to """+lit(BASE/'preview.csv')+" (format csv,header true)")
todo=defaultdict(set);done=defaultdict(set)
for t in model:
 todo[t].add(q(f'select min(id) from {t}').fetchone()[0])
for t in ['job_application','application_status_history','candidate_shortlist','interview','job_offer','application_rejection']:
 key='id' if t=='job_application' else 'job_application_id'
 todo[t].update(x for x, in q(f'select id from {t} where {key} in (select id from picks)').fetchall())
todo['candidate_joining'].update(x for x, in q('select id from candidate_joining where job_offer_id in (select id from picks)').fetchall())
todo['currency'].update(x for x, in q('select id from currency').fetchall())
def ids(s):return ','.join(map(str,sorted(s)))
while any(todo.values()):
 for t in model:
  current=todo[t]-done[t];todo[t].clear()
  if not current:continue
  done[t].update(current)
  mapping={f:p for f,p in refs(t).items() if not f.endswith('currency_code')}
  if mapping:
   result=q(f"select {','.join(mapping)} from {t} where id in ({ids(current)})").fetchall()
   assert len(result)==len(current)
   for row in result:
    for p,x in zip(mapping.values(),row):
     if x is not None and x not in done[p]:todo[p].add(x)
dest=BASE/'sample';dest.mkdir(exist_ok=True)
for t in model:
 q(f"copy (select * from {t} where id in ({ids(done[t])}) order by id) to {lit(dest/(t+'.parquet'))} (format parquet,compression zstd)")
 register(db,dest,t)
for t in model:
 for f,p in refs(t).items():
  key='currency_code' if f.endswith('currency_code') else 'id'
  assert q(f'select count(*) from {t} a anti join {p} b on a.{f}=b.{key} where a.{f} is not null').fetchone()[0]==0,(t,f)
print(sum(len(s) for s in done.values()),'sample rows, all foreign keys checked.')
