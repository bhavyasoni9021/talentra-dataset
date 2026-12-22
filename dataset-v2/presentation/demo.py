"""Offline, read-only demonstration for the Talentra v2 snapshot."""
import argparse,sys,csv
from pathlib import Path
BASE=Path(__file__).resolve().parent
if sys.version_info[:2]==(3,12) and sys.platform=='darwin':
 sys.path.insert(0,str(BASE/'.runtime'))
import duckdb
def connect(folder):
 db=duckdb.connect(':memory:')
 db.execute("SET threads=4;SET memory_limit='1400MB';SET TimeZone='UTC'")
 for t in 'job_offer job_position lookup_value application_rejection candidate_joining job_requirement job_application'.split():
  db.read_parquet(str(folder/(t+'.parquet'))).create_view(t)
 db.execute((BASE/'offers.sql').read_text())
 return db
def query(db,q,*args):
 cur=db.execute(q,args)
 return [dict(zip([d[0] for d in cur.description],r)) for r in cur.fetchall()]
def validate(db):
 s=query(db,'from score')[0]
 checks={
 'Each offer appears once':db.execute('select count(*)=count(distinct offer_id) and count(*)=(select count(*) from job_offer) from offer_events').fetchone()[0],
 'Every offer status counted':s['issued']==s['accepted']+s['declined']+s['expired']+s['awaiting'],
 'Each acceptance reconciles to a join or a recorded withdrawal':s['accepted']==s['joined']+s['withdrawals'],
 'Confirmed starts match joining records':s['joined']==db.execute('select count(*) from candidate_joining').fetchone()[0],
 'One pending offer per open position in the queue':db.execute('select count(*)=count(distinct position_id) and count(*)=? and min(days_left)>0 from pending',[s['awaiting']]).fetchone()[0],
 'Application and position refer to the same job':db.execute('select count(*)=0 from offer_events e left join job_application a on e.application_id=a.id where e.job_id is distinct from a.job_requirement_id').fetchone()[0],
 'Replacement offers involve different candidates':db.execute('select count(*)=0 from follow_up f join job_application a on a.id=f.prior_application join job_application b on b.id=f.application_id where a.candidate_profile_id=b.candidate_profile_id').fetchone()[0],
 'All recorded offer dates precede the snapshot cutoff':db.execute("select count(*)=0 from offer_events where offered_at is null or offered_at>=date '2026-12-19'").fetchone()[0]}
 if not all(checks.values()):raise ValueError([k for k,v in checks.items() if not v])
 return s,checks
def show(db,h):
 r=query(db,"select count(*) n, count(distinct position_id) filter(where prior_application is not null) r from pending where days_left between 1 and ?",h)[0]
 print(f"\nNEXT {h} DAY(S)   |   {r['n']:,} pending offers due   |   {r['r']:,} on positions with a prior withdrawal")
 print('First five replacement offers by deadline')
 print('Position   Role                         Expires      Application')
 for x in query(db,'from follow_up where days_left<=? order by expiry_date,position_id limit 5',h):
  print(f"{x['position_id']:<10} {x['job_title'][:28]:<28} {x['expiry_date']}   {x['application_id']}")
def main():
 ap=argparse.ArgumentParser()
 ap.add_argument('--data',type=Path,default=BASE.parent/'data')
 ap.add_argument('--days',type=int,choices=range(1,31),default=3)
 ap.add_argument('--live',action='store_true');ap.add_argument('--export',action='store_true')
 args=ap.parse_args()
 db=connect(args.data);s,checks=validate(db)
 print('\nTALENTRA   /   OFFER REVIEW   /   18 DEC 2026 UTC   /   SYNTHETIC')
 print(f"{s['issued']:,} offers issued     {s['awaiting']:,} still pending")
 print(f"{s['accepted']:,} accepted    {s['joined']:,} joined    {s['withdrawals']:,} withdrew after accepting")
 print(f"Acceptance among explicit decisions   {s['accepted']/(s['accepted']+s['declined']):.2%}")
 print(f"Joining among acceptances            {s['joined']/s['accepted']:.2%}")
 print(f"Reconciliation checks passed         {sum(checks.values())}/{len(checks)}")
 gap=query(db,'from recovery')[0]
 print(f"New offer within 30 days of withdrawal    {gap['within_30_days']:,} of {gap['eligible']:,} eligible cases")
 print(f"Median wait for next offer                {gap['median_days']:g} days")
 print(f"First replacement offers in December      {gap['in_december']:,} of {gap['reoffered']:,}  (synthetic timing pattern)")
 show(db,args.days)
 print('\nPOSITION 68   /   Outreach Specialist')
 for x in query(db,'from case_history order by offer_date'):
  event='withdrew '+str(x['closed']) if x['close_reason']=='withdrawn_after_acceptance' else 'expires '+str(x['expiry_date'])
  print(f"Application {x['application_id']}   |   offered {x['offer_date']}   |   {x['offer_state']}   |   {event}")
 if args.export:
  (BASE/'results').mkdir(exist_ok=True)
  for name,rows in [('Recovery',[gap]),('Checks',[dict(test=k,passed=v) for k,v in checks.items()]),('Windows',query(db,'from workload order by horizon')),('Position-68',query(db,'from case_history order by offer_date')),('Follow-up-3-days',query(db,'from follow_up where days_left<=3 order by expiry_date,position_id'))]:
   with (BASE/'results'/(name+'.csv')).open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
 if args.live:
  while True:
   try:ans=input('\nDays ahead (1 to 30, Enter to finish) > ').strip()
   except EOFError:break
   if not ans:break
   if ans.isdecimal() and 1<=int(ans)<=30:show(db,int(ans))
   else:print('Choose a whole number from 1 to 30.')
 db.close()
if __name__=='__main__':main()
