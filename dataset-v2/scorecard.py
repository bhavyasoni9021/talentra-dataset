"""Render the measured snapshot from the saved evidence. Requires reportlab."""
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth
import csv,json
base=Path(__file__).resolve().parent
out=base/'reports'
def get(k):return json.loads((base/'evidence'/f'{k}.json').read_text())
def export(name,rows):
 with (out/(name+'.csv')).open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader();w.writerows(rows)
q1,q=[get('quality_'+v) for v in ('v1','v2')]
if not q['gate'] or round(q['score'],2)!=9.51 or round(q1['score'],2)!=6.64:
 raise ValueError('This report includes commentary specific to the 2.0 release. Review it before rendering a new dataset.')
b1,b=[get('business_'+v) for v in ('v1','v2')]
p1,pu,p=[get('bench_'+v) for v in ('v1','unsorted','v2')]
summary=json.loads((out/'summary.json').read_text())
pairs=list(zip(q1['detail'],q['detail'],strict=True))
assert all(a['test']==z['test'] and a['rule']==z['rule'] for a,z in pairs)
kpis=list(zip(b1['metrics'],b['metrics'],strict=True))
assert all(a['metric']==z['metric'] for a,z in kpis)
export('quality-rules',[dict(category=z['category'],test=z['test'],threshold="'"+z['rule'],critical=z['gate'],v1=a['observed'],v2=z['observed'],v1_pass=a['passed'],v2_pass=z['passed'],query=z['sql']) for a,z in pairs])
export('scorecard',[dict(category=k,weight_pct=x['weight'],v1=q1['scores'][k]['score'],v2=x['score'],passed=x['passed'],tests=x['total'],points=x['score']*x['weight']/100) for k,x in q['scores'].items()]+[dict(category='Total',weight_pct=100,v1=q1['score'],v2=q['score'],passed=sum(z['passed'] for _,z in pairs),tests=len(pairs),points=q['score'])])
export('business-kpis',[dict(module=z['module'],suggested_owner=z['owner'],metric=z['metric'],unit=z['unit'],definition=z['definition'],snapshot_UTC='2026-12-18',v1=a['value'],v2=z['value'],v1_n=a['numerator'],v1_d=a['denominator'],v2_n=z['numerator'],v2_d=z['denominator'],sql=z['sql']) for a,z in kpis])
export('query-performance',[dict(version=k,**x) for k,run in [('v1',p1),('v2 before sorting',pu),('v2',p)] for x in run['measurements']])
export('pipeline',[dict(version=v,stage=s,current=d['snapshot'][s],ever_reached=d['ever'][s]) for v,d in [('v1',b1),('v2',b)] for s in ['applied','shortlisted','interviewed','offered','joined','rejected']])
export('sources',[dict(version=v,channel=c,applications=n,joins=h,conversion_pct=h*100/n) for v,d in [('v1',b1),('v2',b)] for c,n,h in d['sources']])
W,H=720,960
c=Canvas(str(base/'Talentra-KPI-Scorecard.pdf'),pagesize=(W,H))
c.setTitle('Talentra 2.0 | Dataset KPI scorecard');c.setAuthor('Talentra project team')
ink='142C41';mut='485F70';teal='006D60';blue='225CA2';light='E6F4EF';rule='D7E2E6';paper='F3F7F9';amber='904800';red='A32F3E';white='FFFFFF'
def box(x,y,w,h,col):
 c.setFillColor(HexColor('#'+col));c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def txt(x,y,s,size=11,color=ink,bold=False,right=False,limit=None):
 font='Helvetica-Bold' if bold else 'Helvetica'
 s=str(s)
 if limit:
  size=min(size,size*limit/max(stringWidth(s,font,size),1))
  assert size>7.5,(s,size)
 width=stringWidth(s,font,size)
 assert x-width>=0 if right else x+width<=W,(s,width)
 c.setFont(font,size);c.setFillColor(HexColor('#'+color));(c.drawRightString if right else c.drawString)(x,H-y,s)
def header(i,label,title,desc):
 box(0,0,W,7,teal)
 txt(38,39,'TALENTRA     /     '+label.upper(),10,teal,1)
 txt(682,39,'SYNTHETIC DATA     /     18 DEC 2026 UTC',9,mut,1,1)
 txt(38,83,title,30,ink,1)
 txt(38,107,desc,11.8,mut,limit=643)
 box(38,912,644,1,rule)
 txt(38,934,'TALENTRA    /    DATASET v2.0.0',9,mut,1)
 txt(682,934,f'TASK 1      /      {i} OF 4',9,teal,1,1)
def line(y,items):
 box(38,y-14,644,21,ink)
 for x,s,r in items:txt(x,y,s,9.1,white,True,r)
def row(y,h,i):box(38,y-h+5,644,h,paper if i%2==0 else white)
def note(y,title,lines):
 txt(38,y,title,14,ink,1)
 for i,s in enumerate(lines):txt(38,y+19+15*i,s,11,mut,limit=644)
def num(v):return f'{v:,.3f}'.rstrip('0').rstrip('.') if isinstance(v,float) else f'{v:,}'
def display(z):
 u=z['unit'];v=z['value']
 return (f'{v:,.0f}' if u in ['INR','rows','days'] else f'{v:,.2f}')+{'%':'%','days':' d','INR':' INR'}.get(u,'')
header(1,'Quality','Dataset KPI scorecard','The revised dataset clears the target of more than 7 out of 10. Three realism checks still need work.')
box(38,131,644,112,ink)
txt(56,157,'WEIGHTED SCORE',10,'9FE6D1',1)
txt(55,209,f"{q['score']:.2f}",45,white,1);txt(151,208,'/ 10',17,'9FE6D1',1)
txt(233,160,'v1 baseline',11,'BDCFDA');txt(233,193,f"{q1['score']:.2f}",23,white,1)
txt(233,221,'Blocked by chronology',10,'FFCC9E')
txt(390,160,'v2 criteria passed',11,'BDCFDA');txt(390,193,f"{sum(z['passed'] for _,z in pairs)} of {len(pairs)}",23,white,1)
txt(390,221,'All critical checks passed',10,'9FE6D1')
txt(555,160,'Result',11,'BDCFDA');txt(555,193,q['status'],20,'9FE6D1',1)
txt(555,221,'Project rubric',10,white)
txt(38,269,f"{summary['rows']:,} rows     /     144 tables     /     11 modules     /     666 foreign keys     /     1,325 core checks passed",11,mut,1,limit=642)
line(304,[(48,'QUALITY DIMENSION',0),(279,'WEIGHT',1),(342,'V1 / 10',1),(407,'V2 / 10',1),(446,'V2 SCORE',0),(668,'PASSED',1)])
for i,(k,x) in enumerate(q['scores'].items()):
 y=335+27*i;row(y,27,i)
 txt(48,y,k,11,ink,1);txt(279,y,str(x['weight'])+'%',11,mut,0,1)
 txt(342,y,f"{q1['scores'][k]['score']:.2f}",11,mut,0,1);txt(407,y,f"{x['score']:.2f}",11,teal,1,1)
 box(446,y-8,143,7,rule);box(446,y-8,x['score']*14.3,7,teal if x['score']>=8.5 else blue)
 txt(668,y,f"{x['passed']} / {x['total']}",11,ink,0,1)
note(620,'What changed in the hiring data',[
 'In v1, every hire came from a referral. In v2, all four channels lead to hires and unsuccessful applications.',
 'Application-to-joining time now spans 75 distinct day counts, up from one. The median is 64 days.',
 'The revised timeline corrects 225,000 early answer timestamps. Every answer now follows or matches its application.'])
note(705,'Where the simulation still looks artificial',[
 'Posting volume is narrow. Employers that publish jobs have only one or two postings each.',
 'December accounts for 71.43% of offers because the model keeps 250,000 offers pending at the snapshot.',
 'The profile completion formula produces eight scores. Add finer evidence of profile depth before using it for ranking.'])
box(38,784,644,107,light)
txt(52,807,'HOW TO INTERPRET THE SCORE',10,teal,1)
for i,s in enumerate(['Each dimension earns 10 × passed criteria / applicable criteria. Multiply by its weight and sum before rounding.',
 'Any failed critical or core check blocks release. Excellent starts at 8.5. A score above 7 but below 8.5 passes.',
 'Scores from 5 to 7 need review. Below 5 is red. Business outcomes and query speed do not add points.',
 'This project rubric measures test coverage and plausibility. No real employer data was available for calibration.']):
 txt(52,828+15*i,s,10.7,ink,limit=615)
c.showPage()
header(2,'Operations','Business metrics across 11 modules','All available history through the snapshot unless specified. These describe simulated activity and carry no quality points.')
line(143,[(47,'AREA',0),(91,'METRIC',0),(345,'V1',1),(445,'V2',1),(458,'MEASURE',0)])
short=['Invalid geography links','100 points / scored profiles','Applicants / candidate profiles','Applications / published jobs','Joins / all applications','Accepted / accepted and declined','Joins / accepted offers','Median application to offer','Median posting to filled position','Median application to joining','Successes / login attempts','Verified / all identifier checks','Hiring / posting employers','Completed / all assignments','Seats in use / active capacity','Current holders with a session','Accepted / all requests','Responses / recipients','Captures less paid refunds','Successful refunds only','Delivered / all attempts','Read / all notifications','Job totals vs applications','Employer totals vs joins','Reported vs net captures']
for i,(a,z) in enumerate(kpis):
 y=170+i*21;row(y,21,i)
 txt(47,y,z['module'],9.3,blue,1);txt(91,y,z['metric'],10.6,ink,1,limit=153)
 txt(345,y,display(a),10,mut,0,1,95);txt(445,y,display(z),10,teal,1,1,96);txt(458,y,short[i],10.2,mut,limit=214)
txt(38,711,'Hiring stages at the snapshot',15,ink,1);txt(682,710,'5,000,000 APPLICATIONS',9.5,teal,1,1)
line(739,[(48,'STAGE',0),(240,'CURRENT',1),(369,'EVER REACHED',1),(392,'SHARE EVER REACHED',0)])
for i,k in enumerate(['applied','shortlisted','interviewed','offered','joined','rejected']):
 y=761+18*i;row(y,18,i);txt(48,y,k.title(),10.4,ink,1)
 txt(240,y,num(b['snapshot'][k]),10.4,mut,0,1);txt(369,y,num(b['ever'][k]),10.4,ink,1,1)
 pct=b['ever'][k]/5000000
 box(392,y-7,210,6,rule);box(392,y-7,210*pct,6,teal if k!='rejected' else amber);txt(670,y,f'{pct:.0%}',10,ink,1,1)
txt(38,878,'Current stages are mutually exclusive. Each application can reach several stages, so the final column can exceed 100% in total.',10,mut,limit=643)
txt(38,895,'Of 350,000 offers, 250,000 remain pending. Of 54,586 acceptances, 4,586 withdrew and 50,000 joined. Days use UTC dates.',10,mut,limit=643)
c.showPage()
header(3,'Audit','Evidence behind the score','Each row is one criterion. A star marks a critical check. Grouped counts show how many underlying checks passed.')
line(139,[(45,'CRITERION',0),(414,'TARGET',1),(504,'V1',1),(597,'V2',1),(669,'V2 RESULT',1)])
pos=148;old=''
for i,(a,z) in enumerate(pairs):
 if z['category']!=old:
  old=z['category'];box(38,pos,644,14.6,light);txt(45,pos+10.8,old+'   /   '+str(q['scores'][old]['weight'])+'%',9.2,teal,1);pos+=14.6
 if not z['passed']:box(38,pos,644,13.0,'FFF0DF')
 y=pos+9.8
 txt(45,y,('*  ' if z['gate'] else '   ')+z['test'],9.4,ink,limit=310)
 txt(414,y,z['rule'],9.2,mut,0,1);txt(504,y,num(a['observed']),9.4,mut if a['passed'] else amber,0,1);txt(597,y,num(z['observed']),9.4,ink,1,1)
 txt(669,y,'PASS' if z['passed'] else 'REVIEW',8.6,teal if z['passed'] else amber,1,1)
 pos+=13.0
assert pos<872
txt(38,886,'The numerical targets are project choices. A production comparison would require representative reference data and agreed tolerances.',10,mut,limit=642)
txt(38,900,'See reports/quality-rules.csv for the tests and reports/checks.csv for all 1,325 underlying validations. Values here are rounded.',10,mut,limit=642)
c.showPage()
header(4,'Performance','Local query performance','DuckDB reads the full Parquet dataset. Each row reports 100 measured executions after two warm-up runs per reader.')
a=pu['measurements'][2];z=p['measurements'][2]
box(38,129,644,107,ink)
txt(54,153,'ONE-DAY HIRING QUERY     /     SINGLE READER     /     P95',10,'9FE6D1',1)
txt(54,194,f"{a['p95_ms']:.3f} ms   to   {z['p95_ms']:.3f} ms",29,white,1)
txt(666,193,f"{1-z['p95_ms']/a['p95_ms']:.1%} lower",22,'9FE6D1',1,1)
txt(54,219,'Sorting v2 applications by date improved this query. The unsorted and sorted builds matched on all 144 table fingerprints.',10.4,white,limit=609)
line(274,[(47,'QUERY',0),(321,'READERS',1),(396,'V1 P95',1),(460,'V2 P50',1),(525,'V2 P95',1),(591,'V2 P99',1),(670,'V2 Q/S',1)])
labels=['City autocomplete','Candidates by experience','One-day application pipeline','One-day application pipeline','Recent account logins','Organisation recruiters','Upcoming gigs by city','Licence seat capacity','Outreach responses','Wallet movements','Notification attempts','Job funnel totals']
for i,(v,x) in enumerate(zip(p1['measurements'],p['measurements'])):
 y=304+25*i;row(y,25,i)
 txt(47,y,x['case'],9.6,blue,1);txt(80,y,labels[i],10.5,ink,1)
 txt(321,y,x['readers'],10,mut,0,1)
 for ix,n in enumerate([v['p95_ms'],x['p50_ms'],x['p95_ms'],x['p99_ms'],x['completed_per_second']]):
  txt([396,460,525,591,670][ix],y,f'{n:,.3f}',10.6,teal if ix==2 else ink,ix==2,1)
note(627,'How to read the timings',[
 'Latency is in milliseconds. P95 is the time at or below which 95 of the 100 runs finished. Lower is faster.',
 'Q/s counts completed reads per wall-clock second, including setup and warm-up time. Four readers each run 25 queries.',
 'All 1,200 timed v2 reads completed and returned stable results. Other queries can get slower when data order changes.'])
note(712,'Test environment',[
 f"{p['engine']} on {p['platform']}. The machine reported {p['logical_cpus']} logical CPUs. DuckDB used four threads and a 2,600 MB limit.",
 f"Peak process memory was {p['peak_process_RSS_MiB']} MiB. Each execution includes fetching results. The application cohort is 4 December 2026 UTC.",
 'These are local, warm-cache read tests. They do not measure writes, API calls, network latency or PostgreSQL performance.'])
note(797,'Before a production trial',[
 'Run the same workload with realistic traffic on the target PostgreSQL server. The local test environment blocked shared memory.',
 'Test simultaneous applications, seat allocation and wallet debits. Compare volumes and seasonality with an approved reference.',
 'The project includes query text, raw timings and the score calculation so another team can repeat the measurements.'])
c.showPage();c.save()
