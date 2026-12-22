"""Generate deterministic Talentra seed files with Python 3.12 and DuckDB."""
from engine import *
from datetime import date
import random
ap=argparse.ArgumentParser()
ap.add_argument('folder',type=Path)
ap.add_argument('--resume',action='store_true',help='Resume an interrupted build from completed tables')
args=ap.parse_args()
out=args.folder.resolve()
out.mkdir(parents=True,exist_ok=True)
if not args.resume and list(out.glob('*.parquet')):sys.exit('Choose a fresh directory or pass --resume.')
c=connect()
c.execute("set temp_directory="+lit(out/'scratch'))
started=time.monotonic()
run=c.execute
ids={}
def expand(q):
 return re.sub(r'@([a-z_]+)\.([a-z_0-9]+)',lambda m:m[0] if m[1]=="talentra" else str(ids[m.groups()]),q)
def sql(q):return run(expand(q))
def temp(t,q):sql(f'create or replace temp table _{t} as {q}')
def put(t,q,actor='1067105',stamp=None,active='true',up=None):
 path=out/(t+'.parquet')
 if not args.resume or not path.exists():
  fs=model[t]['columns']
  count=sql('describe '+q).fetchall()
  if len(count)!=len(fs):raise ValueError((t,fs,[a[0] for a in count]))
  names=','.join('"'+a+'"' for a in fs)
  tm=stamp or next((x for x in fs if x.endswith('_at') or x.endswith('_timestamp')),None)
  default="'2026-12-18 12:00:00+00'" if model[t]['module']==11 else "'2022-01-01 00:00:00+00'"
  ts=f"coalesce(({tm})::timestamptz,{default}::timestamptz)" if tm else default
  add=dict(created_at=ts,updated_at=up or ts,is_active=active,deleted_at='null',created_by=actor,updated_by=actor)
  fields=[]
  for a in columns(t):
   exp='"'+a+'"' if a in fs else add[a]
   fields.append(f'({exp})::{sqltype(t,a)} as "{a}"')
  query=f"select {','.join(fields)} from ({q}) as v({names})"
  # Cluster submissions for local date-range scans. IDs and timestamps stay unchanged.
  if t=='job_application':query+=' order by applied_at,id'
  tmp=path.with_suffix('.partial')
  try:sql(f"COPY ({query}) TO {lit(tmp)} (FORMAT PARQUET, COMPRESSION ZSTD, COMPRESSION_LEVEL 5, ROW_GROUP_SIZE 65536)")
  except Exception:
   print('Failed on',t,expand(q),file=sys.stderr);raise
  tmp.replace(path)
 register(c,out,t)
 rows=run(f'select count(*) from "{t}"').fetchone()[0]
 print(f'{time.monotonic()-started:6.1f}s   {t:<36} {rows:>11,}  {path.stat().st_size/1e6:6.2f} MB',flush=True)
def vals(t,rows,**options):
 def val(x):return 'null' if x is None else lit(x)
 q=','.join('('+str(i)+','+','.join(map(val,row))+')' for i,row in enumerate(rows,1))
 put(t,'select * from (values '+q+')',**options)
def rng(n):return f'range(1,{n+1}) r(i)'
def vec(items):return '['+','.join(map(lit,items))+']'
def config(q):sql(q)
for t in ['country','state','city','currency']:
 put(t,f"select * from read_csv({lit(BASE/'reference'/(t+'.csv'))},header=true,all_varchar=true)")
domains={}
def domain(name,s):domains[name]=s.split()
for line in (BASE/'reference/domains.txt').read_text().splitlines():
 if line.strip():domain(*line.split(' ',1))
cats=[];look=[];labels=[];translations=[]
def lab(k,s,hindi=None):
 labels.append((k,s));n=len(labels)
 translations.append((n,1,s))
 if hindi:translations.append((n,2,hindi))
 return n
hi=dict(applied='आवेदन किया',shortlisted='चयनित सूची',interviewed='साक्षात्कार हुआ',offered='प्रस्ताव मिला',joined='कार्यभार ग्रहण किया',rejected='अस्वीकृत',active='सक्रिय',inactive='निष्क्रिय',published='प्रकाशित',draft='मसौदा',open='खुला',closed='बंद',pending='लंबित',approved='स्वीकृत',completed='पूर्ण',verified='सत्यापित',failed='असफल',expired='समाप्त',success='सफल',cancelled='रद्द',new='नया',remote='दूरस्थ')
for g,vs in domains.items():
 cats.append((g.replace('_',' ').title(),g))
 for j,v in enumerate(vs,1):
  look.append((len(cats),v,lab(g+'.'+v,v.replace('_',' ').title(),hi.get(v)),j))
  ids[g,v]=len(look)
vals('lookup_category',cats)
langs='English,en,English|Hindi,hi,हिन्दी|Marathi,mr,मराठी|Tamil,ta,தமிழ்|Bengali,bn,বাংলা|Telugu,te,తెలుగు|Gujarati,gu,ગુજરાતી|Kannada,kn,ಕನ್ನಡ|Malayalam,ml,മലയാളം|Punjabi,pa,ਪੰਜਾਬੀ|Urdu,ur,اردو|Odia,or,ଓଡ଼ିଆ|Assamese,as,অসমীয়া|Spanish,es,Español|French,fr,Français|German,de,Deutsch|Arabic,ar,العربية|Japanese,ja,日本語|Chinese,zh,中文|Portuguese,pt,Português'
vals('language',[s.split(',') for s in langs.split('|')])
def code(s):return s.lower().replace(' ','_').replace('-','_')
for t,a in [('employment_type','Permanent|Contract|Temporary|Apprenticeship|Internship|Part time|Freelance'),('work_type','On site|Hybrid|Remote'),('qualification_level','Secondary|Higher secondary|Diploma|Undergraduate|Postgraduate|Doctoral|Vocational|Certificate')]:
 row=[]
 for i,s in enumerate(a.split('|'),1):
  row.append([code(s),s]+([] if t=='qualification_level' else [s+' arrangement'])+[lab(t+'.'+code(s),s,hi.get(code(s))),i])
 vals(t,row)
roles='Super Admin|Admin|Account Admin|Guest|Candidate|Employer|Recruiter|Consultant|Placement Officer'.split('|')
vals('access_role',[(s,code(s),s+' access scope',lab('role.'+code(s),s),i) for i,s in enumerate(roles,1)])
vals('ui_label',labels);vals('ui_translation',translations)
vals('lookup_value',look,active="code <> 'legacy'")
occs=(BASE/'reference/occupations.txt').read_text().splitlines()
industries=[];skills=[];jobs=[];maps=[];bridges=[];levels=[];spec=[];pairs=[]
for j,s in enumerate(occs,1):
 name,rs,sk=s.split('|');rs=rs.split(',');sk=sk.split(',')
 assert len(rs)==5 and len(sk)==8
 industries.append((name,'IND%03d'%j))
 for v in sk:skills.append((j,v,f'{name} skills in {v}'))
 for title in rs+['Senior '+x for x in rs]:
  jobs.append((title,'Work in '+name.lower()+' with a focus on '+sk[(len(jobs)%5)]+'.'))
  k=len(jobs);maps.append((j,k))
  for z in range(6):bridges.append((k,8*(j-1)+(z+k-1)%8+1))
 for level,typ in [(4,'Bachelor'),(5,'Master')]:
  levels.append((level,typ+' of Applied Studies in '+name,'Q'+str(len(levels)+1).zfill(3)))
  for z in range(6):
   if level==4:spec.append((name+' – '+sk[z],sk[z]+' concentration'))
   pairs.append((len(levels),6*(j-1)+z+1))
vals('industry',industries);vals('skill_category',[(x,x+' competencies') for x,_ in industries])
vals('skill',skills)
als={'Structured Query Language':'SQL','JS':'JavaScript','TS':'TypeScript','Postgres':'PostgreSQL','K8s':'Kubernetes','Amazon Web Services':'AWS','MS Excel':'Excel','Adobe Photoshop':'Photoshop','Google Flutter':'Flutter','Search engine optimisation':'SEO','Continuous integration and delivery':'CI/CD','Microsoft Azure':'Azure','Customer relationship management':'CRM','Geographic information systems':'GIS','Finite element analysis':'FEA','MS Power BI':'Power BI'}
vals('skill_alias',[(next(i for i,x in enumerate(skills,1) if x[1]==v),a) for a,v in als.items()])
vals('job_role',jobs);vals('industry_job_role',maps);vals('job_role_skill',bridges)
vals('qualification',levels);vals('specialisation',spec);vals('qualification_specialisation',pairs)
config("""
create macro draw(n,b,s) as ((hash(n::bigint,s::bigint,20261218::bigint)%b::ubigint)::bigint);
-- Each block of four employers contributes four hires. Keep position 2
-- reserved for the early offer that fell through and its replacement.
create macro hirecount(x) as (if(draw((x-1)//4,10,802)<3,[0,0,1,3],[0,1,1,2])[1+((x-1)%4+draw((x-1)//4,4,803))%4]);
create macro hired(x,y) as (y<=6 and y<>2 and ((if(y=1,0,y-2)+draw(x,5,804))%5)<hirecount(x));
create macro filldays(x) as (40+draw(x,50,510)+draw(x,14,511));
create macro recent(x) as (timestamp '2026-12-18 10:00:00'-draw(x,60,512)*interval 1 day-draw(x,900,513)*interval 1 minute);
create macro cityof(n) as (case when draw(n,10,55)<6 then 1+draw(n,20,8) when draw(n,10,55)<9 then 21+draw(n,700,8) else 721+draw(n,457,8) end);
create macro emp(o) as (1000001+(o-1)%30000);
create macro rec(o) as (1030001+(o-1)%20000);
create macro adm(o) as (1062001+(o-1)%5000);
create macro org(j) as (1+(j-1)%50000);
create macro area(o) as (1+(o-1)%50);
create macro daykey(dt) as (1+date_diff('day',date '2017-01-01',dt::date));
create macro iso(n) as (timestamp '2026-01-01' + n::bigint * interval 1 minute);
create macro bandof(n) as (((n%100)*37+(((n-1)%50000)//100)*13)%100);
create macro roleof(n) as ((area(n)-1)*10+1+draw((n-1)%50000+1,5,46)+if(bandof(n)>=75,5,0));
create macro skillof(r,z) as (((r-1)//10)*8+(r-1+z)%8+1);
create macro pay(r,x) as ((22000+(r*3701)%35000+x*440)*12);
""")
# Candidate profiles and the identity link. Exact experience buckets use the
# identifier modulo 100, with the same latent profile for the last 3%.
namebanks=[
('Anaya Aarav Arjun Dev Mira Kartik Kabir Tara Tanya Vivek Saanvi Aarohi Amit Anil Priya Diya Sanjay Nidhi Preeti Sanya Rahul Asha Sita Anjali Ishan Rohan Sneha Aditya Siddharth Varun Bhavna Aman Nikhil Gauri Karan Aditi Siya Mohit Isha Kiran Kavya Mitali Viraj Akash Ishita Krish Neha Snehal Riya Ankit Saira Rakesh Esha Shiv Ashwin Zoya Alia Salim Yusuf Jaya Naina Anand Yash Vikram Virat Kamal Renu Jai Nisha Ravi Manish Ritesh Vaishnavi Anika Vishal Abhishek Sara Samar Rishi Lakshmi Varsha Vani Deepak Pooja Anurag Avi Kunal Mahesh Satish Arun Anita Hema Nitin Prema Neel Keerthi Parth Kaveri Farhan Devika Nupur Amrita Ananya Shyam Sharad Abhay Parul Ojas Veena','Desai Sharma Bose Iyer Khan Roy Menon Reddy Shetty Joshi Jain Mehta Gupta Nair Singh Patel Kulkarni Deshmukh Sen Ali Shah Patil Kumar Agarwal Kapoor Kumar Rao Gupta Chowdhury Thomas Das Pillai Naidu Rathore Ghosh Mishra Dutta Kaur Choudhary Verma Banerjee Mukherjee Bhat Sinha Dubey Chopra Bhatt Yadav Nanda Malik Pandey Nayak Patnaik Kuldeep Rajan Prasad Rana Thakur Jain Goel Garg Tiwari Shukla Khanna Bedi Sethi Dey Varma Mathew Kapoor Kulkarni Narayan Pillai Bansal Rao Ahluwalia Mathews Hussain Kapoor Kundra Naik Narayanan Arora Nambiar'),
('आशा अमित सुमन नील वाणी अंकिता श्याम राधा आरव प्रिया किरण कविता दीपक तनुज रीमा अरुण आकाश नेहा','जोशी सिंग पाटिल मेहता शर्मा वर्मा यादव नायक साहू गुप्ता कपूर देशमुख शुक्ला'),
('நிலா கவின் அருள் இனியா விஜய் அனிதா திவ்யா விவேக் கார்த்திக் கணேஷ்','ராமன் குமார் கிருஷ்ணன் ராஜன் செல்வம் நாராயணன்'),
('সুমন আরতি দীপা শুভ নির্ঝর ঈশা আশা দীপক রিয়া রূপা','সেন দাস ঘোষ বোস রায় সাহা মিত্র পাল'),
('ಅನಿಲ್ ಆರತಿ ಆಶಾ ವಿಜಯ್ ಕಿರಣ್ ನಂದಿನಿ ಅನಿತಾ ಲಕ್ಷ್ಮಿ','ರಾವ್ ಹೆಗಡೆ ಗೌಡ ಶೆಟ್ಟಿ ಭಟ್ ಕುಮಾರ್'),
('అరుణ్ శ్రావణి మనోజ్ కిరణ్ సుమతి వాణి రమేష్ రవి','రెడ్డి రావు నాయుడు శర్మ కుమార్ రాజు'),
('મીત આશા કિરણ પાયલ મહેશ કૃતિ નીલ આરવ','શાહ પટેલ ભટ્ટ દેસાઈ જોશી મહેતા'),
('നീല അനു ആദി രവി അനിൽ സീത ദീപ','നായർ മേനോൻ ദാസ് കുമാർ പിള്ള'),
('Amelia Oliver Zoe Lucas Jay Maya Hana Emma Lina Aaron Jacob Leo Noah Ava Aisha Elena Sofia Mia Ravi Sara Ethan Hugo Martin James Ella Naomi Zoë Léa','Martin Thomas Shah Patel Wilson Lee Das Rai Khan Miller Dubois Silva Tanaka Kumar Smith Ali Lopez Lewis Walker Kim Shah Clark Scott Jones Roy Chen Brown Anderson')]
def make_names():
 q='case '
 for j,(first,last) in enumerate(namebanks):
  a=list(dict.fromkeys(first.split()));b=list(dict.fromkeys(last.split()))
  u=f'{vec(a)}[1+draw(x,{len(a)},901)]';v=f'{vec(b)}[1+draw(x,{len(b)},902)]'
  mid="case when draw(x,5,91)<3 then chr((65+draw(x,26,23))::int)||'. ' else '' end" if j in (0,8) else "''"
  q+=f"when script={j} then {u} || case when draw(x,70,23)=0 then '' else ' '||{mid}||{v} end "
 return q+'end'
temp('person',f"""with d as (select i,1+(i-1)%970000 x from {rng(1000000)}),
b as (select i,x,cityof(x) city, roleof(x) r,((x%100)*53+((x-1)//100)*31)%100 quality,
case when bandof(x)<30 then 0 when bandof(x)<55 then 1+draw(x,24,29) when bandof(x)<75 then 25+draw(x,36,29)
when bandof(x)<90 then 61+draw(x,60,29) else 121+draw(x,348,29) end xp from d),
e as (select *,case when city>720 then 8 when draw(x,20,6)<3 then 1+draw(x,7,12) else 0 end script,
date '2026-01-01' - ((xp*31+22*365+draw(x,2200,3))::int) dob from b)
select *,{make_names()} nm,case script when 0 then 2+draw(x,11,92) when 8 then 14+draw(x,7,92) else [2,4,5,8,6,7,9][script] end lang,
(xp>0 and x%7<>0) employed from e""")
# The non-routable .invalid namespace is used for every email and URL.
# Telephone samples use the North American fictional 555-01xx block.
temp('accounts',f"""select i,case when i between 960001 and 965000 then @account_status.locked
when i between 965001 and 970000 then @account_status.suspended when i between 970001 and 975000 then @account_status.pending_verification
when i between 975001 and 980000 then @account_status.inactive else @account_status.active end st,
case when i<=100 then '+120255501'||lpad((i-1)::varchar,2,'0') end phone,
case when i>1067100 then timestamp '2021-01-01' else timestamp '2022-01-01'+draw(i,730,10)::int*interval 1 day end reg from {rng(1067105)}""")
put('user_account',"""select i, 'member.'||i||'@talentra.invalid',phone,case when phone is not null then 2 end,st,
st<>@account_status.pending_verification,phone is not null and i%4<>0,reg,case when i<=810000 or i between 1000001 and 1040000 then recent(i) end from _accounts""")
put('user_credential',"""select i,i,'!synthetic-disabled!'||sha256('credential-20261218-'||i),reg,if(st=@account_status.locked,5,0),
if(st=@account_status.locked,'2026-12-21',null) from _accounts""")
put('account_status_history',"select i,i,null,st,1067105,reg,'Initial account state' from _accounts")
put('consent_record',f"select i,(i-1)%1000000+1,1+(i-1)//1000000+@consent_type.terms-1,'2024.1',true,'2024-01-01',null from {rng(2000000)}",actor='user_account_id')
put('identity_verification',f"select i,i,@verification_type.identity,if(i%25=0,@verification_status.pending,@verification_status.verified),'test-v-'||i,if(i%25=0,null,'2025-01-03') from {rng(400000)}",stamp="'2025-01-02'")
put('user_role',"""with roles as (
select i u,case when i<=1000000 then 5 when i<=1030000 then 6 when i<=1050000 then 7 when i<=1060000 then 8 when i<=1062000 then 9 when i<=1067000 then 3 when i<=1067100 then 2 else 1 end r,
case when i>1000000 and i<=1030000 then i-1000000 when i>1030000 and i<=1050000 then i-1030000 when i>1062000 and i<=1067000 then i-1062000 end o from _accounts
union all select emp(i),6,i from range(30001,50001) a(i)
union all select rec(i),7,i from range(20001,50001) a(i)
union all select adm(i),3,i from range(5001,50001) a(i)
union all select rec(i+1),7,i from range(1,50001) a(i))
select row_number() over(order by u,r,o),u,r,o,1067105,'2024-01-02',null from roles""")
perms=[];rp=[]
for j,(m,allowed) in enumerate([('reference',[2]),('profile',[5]),('application',[5,6,7]),('account',[2,3]),('organisation',[3,6]),('gig',[5,6]),('licence',[3]),('sourcing',[6,7,8]),('subscription',[3,6]),('community',[5,6,7,8,9]),('reporting',[2,6,9])]):
 for action in ['view','create','update','archive','export']:
  perms.append((action.title()+' '+m,m+'_'+action,m,action.title()+' within authorised '+m+' scope'))
  for role in [1]+allowed+([4] if m=='reference' and action=='view' else []):rp.append((role,len(perms)))
vals('permission',perms);vals('role_permission',rp)
put('password_reset',f"select i,i,sha256('reset'||i),'2026-04-01 08:00','2026-04-01 08:30',if(i%8=0,null,'2026-04-01 08:05') from {rng(50000)}")
put('user_block',f"select i,980000+i,rec(i),@block_reason.privacy,'2026-12-17',null from {rng(20000)}",actor='blocker_user_account_id')
put('organisation_block',f"select i,980000+i,i,@block_reason.unwanted_contact,'2026-12-17',null from {rng(10000)}",actor='blocker_user_account_id')
put('error_log',f"select i,if(i%2=0,null,i),'SIM-408','Synthetic provider timeout','Notifications',@severity.warning,iso(i),md5('trace'||i)::uuid from {rng(10000)}")
put('candidate_profile',"""select p.i,p.i,nm,dob,@gender.woman+draw(x,4,9),city,if(quality<10,null,role_name),
if(quality<35,null,['Interested in ','Exploring ','Looking for ','Open to '][1+draw(x,4,724)]||lower(role_name)||' opportunities. '||['My focus is ','I enjoy working with ','My background includes '][1+draw(x,3,725)]||s.skill_name||'.'),xp,
case when xp=0 then @employment_status.fresher when employed then @employment_status.employed else @employment_status.seeking end,
if(employed,@notice_period.days_15+draw(x,3,12),@notice_period.immediate) from _person p join job_role j on j.id=p.r join skill s on s.id=skillof(p.r,0)""",actor='user_account_id',stamp="'2024-01-04'")
put('candidate_contact',"select id,id,email,phone_number,country_id,is_email_verified,is_phone_verified from user_account where id<=1000000",actor='candidate_profile_id',stamp="'2024-01-04'")
put('candidate_education',"""select i+k*1000000,i,area(x)*2-1+k,(area(x)-1)*6+1+draw(x,6,10),
['Lotus','Maple','Orchid','Aster','Pine','Cedar','Horizon'][1+draw(i,7,3)]||' Institute '||city,
(dob+(18+3*k)*interval 1 year)::date,case when k=1 and xp=0 and x%3=0 then null else (dob+(21+2*k)*interval 1 year)::date end,
@grading_system.percent,50+draw(i+k,50,9),100,case when k=1 and xp=0 and x%3=0 then @education_status.pursuing when k=1 and x%99=0 then @education_status.incomplete else @education_status.graduated end
from _person cross join range(2)z(k) where k=0 or (i<=600000 and (xp=0 or (dob+interval 23 year < date '2026-01-01'-xp*interval 1 month)))""",actor='candidate_profile_id',stamp="'2024-01-04'")
put('candidate_experience',"""with e as (select *,if(employed,date '2026-12-01',date '2026-08-01') lastday from _person where xp>0)
select row_number() over(order by i,k),i,'Example Works '|| (1+draw(i+k,20000,72)),r,if(k=0,1,2),area(x),city,
case when k=0 then lastday-xp*interval 1 month-if(xp>36,interval 1 month,interval 0 month) else lastday-(xp//2)*interval 1 month end,
case when k=0 and xp>36 then lastday-(xp//2+1)*interval 1 month when employed then null else lastday end,
employed and (xp<=36 or k=1),null from e cross join range(2) z(k) where k=0 or xp>36""",actor='candidate_profile_id',stamp="'2026-12-02'")
put('candidate_skill',"""select row_number() over(order by i,z),i,skillof(r,z),@proficiency_level.beginner+least(3,xp//24+draw(x+z,2,8)),greatest(0,xp-2*z),
date '2026-12-01'-draw(x+z,120,72)::int from _person cross join range(6)k(z) where z<case when quality<10 then 2 when quality<35 then 4 else 5 end""",actor='candidate_profile_id',stamp="'2026-01-02'")
put('candidate_language',"""select row_number() over(order by i,z),i,if(z=0,1,lang),if(z=0,@proficiency_level.advanced,@proficiency_level.expert),true,z=0 or i%7<>0,true from _person cross join range(2)k(z) where z=0 or quality>=30""",actor='candidate_profile_id',stamp="'2024-02-01'")
put('candidate_project',"""select i,i,skill_name||' field study',if(xp=0,'Student contributor','Project associate'),'A small team project involving '||skill_name,'2025-01-01',if(x%8=0,null,'2025-06-30'),if(x%8=0,null,'Delivered a working demonstration'),null from _person join skill s on s.id=skillof(r,0) where quality>=48""",actor='candidate_profile_id',stamp="'2025-03-01'")
put('candidate_certification',"""select i,i,skill_name||' fundamentals','Example Learning Centre','2025-01-15',case x%3 when 1 then '2027-01-15' when 2 then '2026-01-15' end,'SIM-CERT-'||i from _person join skill s on s.id=skillof(r,1) where quality>=60""",actor='candidate_profile_id',stamp="'2025-01-16'")
put('candidate_salary',"""select i,i,if(xp=0,null,pay(r,xp)),if(xp=0,null,'INR'),pay(r,xp)+90000,'INR',@salary_frequency.annual from _person where quality>=30""",actor='candidate_profile_id',stamp="'2026-01-01'")
put('resume_template',f"select i,'Layout '||i,'Candidate resume template','templates/'||i from {rng(12)}")
put('resume_version',"""select i+1000000*k,i,1+draw(x,12,2),k+1,'resume/'||i||'/v'||(k+1),1,(k=1 or quality<85),if(k=0,'2025-08-01','2025-12-21') from _person cross join range(2) z(k) where quality>=15 and (k=0 or quality>=85)""",actor='candidate_profile_id')
put('assessment',"select id,skill_name||' practical test',@assessment_type.technical,'Practical task in '||skill_name,100,45 from skill")
put('candidate_assessment',"""select i+k*300000,i,skillof(r,0),k+1,if(x%8>1,45+draw(i+k,56,5),null),if(x%8=0,null,iso(i+1000*k)),if(x%8>1,iso(i+1000*k+40),null),case x%8 when 0 then @assessment_status.pending when 1 then @assessment_status.incomplete else @assessment_status.completed end from _person cross join range(2)z(k) where i<=300000 and (k=0 or (i<=50000 and x%8>1))""",actor='candidate_profile_id',stamp="'2025-12-01'")
put('course',"select id,'Introduction to '||skill_name,'Example Skills Academy',8+id%15,'Practice in '||skill_name from skill")
put('course_enrolment',"""select i,i,skillof(r,2),'2026-01-01',if(i%3=0,'2026-04-01',null),if(i%3=0,100,draw(i,100,9)),if(i%3=0,@enrolment_status.completed,@enrolment_status.in_progress) from _person where i<=200000""",actor='candidate_profile_id',stamp="'2026-01-01'")
put('profile_completion',"""select i,i,20+10*(quality>=10)::int+15*(quality>=15)::int+8*(quality>=30)::int+8*(quality>=30)::int+7*(quality>=35)::int+7*(quality>=48)::int+15*(quality>=60)::int+10*(quality>=85)::int,1,'2026-12-15' from _person""")
# Organisations, recruitment jobs, and the hiring pipeline.
temp('org',f"""select i,cityof(i) city,area(i) sector,
['Orchid','Cobalt','Juniper','Blue Oak','Nava','Horizon','Beacon','Marigold','Delta','Cedar','नवीन','Aster','Silver','Nimbus','Solstice','Saffron'][1+draw(i,16,51)]||' '||['Bridge','Grove','Hill','Valley','Harbour','Vista','Park','Point','Rock','Bay','Brook','Field','Lake','Wood','Spring','Crest','River','Peak','Stone','Leaf'][1+draw(i,20,713)]||' '||industry_name||' '||['Partners','Group','Works','Associates','Services','India','Network','Collective','Solutions','International','Enterprises','Cooperative'][1+draw(i,12,714)] nm from {rng(50000)} join industry on id=area(i)""")
put('organisation',"select i,if(i%7=0,@organisation_type.client,@organisation_type.employer),nm,nm||' Ltd',sector,'https://org-'||i||'.talentra.invalid',if(draw(i,10,714)=0,null,['Regional','Independent','National','Specialist'][1+draw(i,4,715)]||' team focused on '||lower((select industry_name from industry where id=sector))||'.') from _org",stamp="'2024-01-01'")
put('organisation_location',"""select i+50000*k,i,if(k=0,'Head office','Regional office'),(10+i%970)||' Example Avenue',null,v.city,c.country_id,null,k=0 from
(select i,k,if(k=0,city,1+city%720) city from _org cross join range(2) z(k) where k=0 or i<=25000)v join city c on c.id=v.city""",stamp="'2024-01-01'")
put('organisation_identifier',"""select i+k*50000,i,c.country_id,@identifier_type.registration+k,'TEST-'||c.country_id||'-'||k||'-'||i,k=0 from _org o join city c on c.id=o.city cross join range(2) z(k) where k=0 or i<=15000""",stamp="'2024-01-01'")
put('organisation_verification',"""select id,organisation_id,id,case when id<=50000 or draw(id,10,726)>3 then @verification_status.verified when draw(id,10,726)<2 then @verification_status.pending when draw(id,10,726)=2 then @verification_status.rejected else @verification_status.expired end,'Demo Registry','SIM-REG-'||id,'2024-02-01',if(id>50000 and draw(id,10,726)<3,null,'2024-02-02'),if(id>50000 and draw(id,10,726)=2,'Identifier needs review',null) from organisation_identifier""")
put('organisation_account',"select i,i,@account_status.active,nm,'2024-02-03',null,null from _org")
put('recruiter_mapping',"select i+k*50000,i,rec(i+k),adm(i),'2024-03-01',null from _org cross join range(2) z(k)",actor='assigned_by')
put('organisation_relationship',f"select i,i,40000+i,@relationship_type.subsidiary,'2025-01-01',null from {rng(10000)}",stamp="'2025-01-01'")
temp('job',f"""select i,org(i) o,roleof(i) r,case when i<=55000 then @job_status.published when i<=65000 then @job_status.paused when i<=80000 then @job_status.closed when i<=90000 then @job_status.expired else @job_status.draft end st,
if(i<=50000,6,2+(i-1)%4) n,
if(i<=50000,(i-1)*6,300000+((i-50001)//4)*14+[0,2,5,9][(i-50001)%4+1]) pos,
if(i<=90000,timestamp '2026-01-15'+draw(i,110,11)*interval 1 day,null) pub,
if(i<=90000,if(i<=65000,date '2027-01-15',date '2026-10-31'),null) deadline,
if(i<=90000 and i>55000,timestamp '2026-11-01',null) changed,
1+draw(i,3,84) wt,1+draw(i,if(bandof(i)>=30,3,5),61) et,if(roleof(i)%10 in (6,7,8,9,0),36,0) mn from {rng(100000)}""")
put('job_requirement',"""select i,o,emp(o),role_name,r,area(i),case et when 1 then @job_category.permanent when 2 then @job_category.professional when 3 then @job_category.general_staffing when 4 then @job_category.apprenticeship else @job_category.campus end,et,wt,
['Join our ','We are expanding our ','Work with our ','Help develop our '][1+draw(i,4,722)]||lower(industry_name)||' team as a '||role_name||'. '||j.description||' '||['You will work closely with clients.','The role includes regular mentoring sessions.','You will coordinate with several teams.','The team works in short project cycles.','We welcome examples of recent work.'][1+draw(i,5,723)],1,n,mn,if(mn=0,60,480),st,i<=55000,i<=35000,pub,deadline from _job join job_role j on j.id=r join industry d on d.id=area(i)""",actor='posted_by',stamp="'2026-01-01'",up="coalesce(published_at,'2026-01-01')")
put('job_location',"""select row_number() over(order by i,k),i,if(k=0,cityof(o),1+cityof(o)%720) from _job cross join range(2)z(k) where wt<>3 and (k=0 or i%3<>0)""",stamp="'2026-01-01'")
put('job_skill',"select (i-1)*4+k+1,i,skillof(r,k),@proficiency_level.beginner+if(mn=0,0,2),k<2 from _job cross join range(4) z(k)",stamp="'2026-01-01'")
put('job_qualification',"select row_number() over(order by i,k),i,2*area(i)-1+k,null,if(k=0,50,60) from _job cross join range(2) z(k) where i%5<>0 and (k=0 or i%3=0)",stamp="'2026-01-01'")
put('job_salary',"""select i,i,if(i%5=0,null,pay(r,mn)),if(i%5=0,null,pay(r,if(mn=0,60,480))+120000),if(i%5=0,null,'INR'),@salary_frequency.annual,i%5<>0 from _job""",stamp="'2026-01-01'")
put('job_position',"""select pos+k,i,k,case when hired(i,k) and i<=50000 then @position_status.filled when st in (@job_status.closed,@job_status.expired) then @position_status.closed else @position_status.open end,if(hired(i,k) and i<=50000,pub+filldays(pos+k)*interval 1 day,null)
from _job cross join range(1,7)z(k) where k<=n""",stamp="'2026-01-01'",up="coalesce(filled_at,timestamp '2026-01-01')")
put('job_status_history',"""select row_number() over(order by i,k),i,case k when 1 then @job_status.draft when 2 then @job_status.published end,
case k when 0 then @job_status.draft when 1 then @job_status.published else st end,emp(o),case k when 0 then timestamp '2026-01-01' when 1 then pub else changed end,null from _job cross join range(3) z(k) where k=0 or k=1 and pub is not null or k=2 and changed is not null""",actor='changed_by')
put('job_questionnaire',"select i,i,'Screening questions','Before applying, confirm your availability.',true from _job where i<=20000",stamp="'2026-01-02'")
put('questionnaire_question',"""select (id-1)*3+k,id,['When can you start?','Can you attend a remote interview?','Which project best shows your skills?'][k],
@question_type.single_choice+k-1,k<=2,k from job_questionnaire cross join range(1,4)z(k)""",stamp="'2026-01-02'")
put('question_option',"""select (id-1)*5+k,(id-1)*3+if(k<=3,1,2),['Immediately','Within a month','Later','Yes','No'][k],if(k<=3,k,k-3) from job_questionnaire cross join range(1,6)z(k)""",stamp="'2026-01-02'")
# Keep offer eligibility fixed. Redistribute early-stage demand within industry.
temp('allocation',"""with b as (select i,1+(i-1)%50000 g,1+(i-1)//50000 s,1+(((i-1)//50000)*37)%100 rawslot from range(1,5000001)q(i)),
a as (select *,case rawslot when 38 then 2 when 2 then 38 when 49 then 3 when 3 then 49 when 33 then 4 when 4 then 33 when 75 then 5 when 5 then 75 when 86 then 6 when 6 then 86 else rawslot end slot from b),
p as (select *,case when slot<=70 then g when slot<=90 then 50001+(g-1)%40000 else 1+(g-1)%2000 end j,
case when slot<=90 then 1+(g-1+50000*((slot-1)%19)+950*((slot-1)//19))%950000
else 1+(g-1+50*(slot-90)+2000*((slot-91)%2))%100000 end cp,
case when hired(g,s) then 5 when s<=6 then 4 when s<=16 then 3 when s<=36 then 2 when s<=50 then 6 else 1 end currentstep,
case when hired(g,s) then 5 when s<=6 or s=37 then 4 when s<=16 or s in (38,39) then 3 when s<=36 or s between 40 and 43 then 2 else 1 end laststep
from a)
select *,case when s>50 and j<=55000 and draw(i,100,701)<80 then
area(j)+50*floor(1100*pow(draw(i,1000000,702)/1000000.0,1.8))::bigint else j end target_j from p""")
# Reject collisions against original pairs and between new proposals.
temp('routing',"""select a.* exclude(j,target_j,slot,rawslot),
if(b.i is null and count(*) over(partition by a.cp,a.target_j)=1,a.target_j,a.j) j
from _allocation a left join _allocation b on b.cp=a.cp and b.j=a.target_j""")
sql('drop table _allocation')
# Permute application IDs within each cohort. Stage quotas remain fixed.
temp('app',"""with base as (
select g+50000*((37*(s-1)+draw(g,100,789))%100) i,g,s,j,cp,currentstep,laststep,
if(currentstep=5,pub+filldays(jb.pos+s)*interval 1 day,null) joined,
case when draw(p.i,10000,671)<case when currentstep=5 then 460 when s<=6 then 280 else 90 end then @application_source.referral
when jb.et=5 and draw(p.i,10,672)<6 then @application_source.campus
when draw(p.i,100,673)<32 then @application_source.direct else @application_source.search end src,
(1+draw(p.i,5,541)) d1,(2+draw(p.i,8,542)) d2,(1+draw(p.i,7,543)) d3,
case when currentstep=4 then timestamp '2026-12-17'-(draw(p.i,17,540)+d1+d2+d3)*interval 1 day
when currentstep=5 then pub+(1+draw(p.i,13,544))*interval 1 day
when s=37 then pub+(3+draw(p.i,64,545))*interval 1 day
when j<=55000 and s>50 and draw(p.i,100,546)<52 then timestamp '2026-12-17'-draw(p.i,65,547)*interval 1 day
else pub+(1+draw(p.i,145,548))*interval 1 day end dt,
draw(p.i,100,554)<9 and s=37 withdrew
from _routing p join _job jb on jb.i=p.j),
timed as (select *,dt+if(isodow(dt) in (6,7) and draw(i,10,555)<6 and s not between 1 and 6 and dt<date '2026-12-14',(8-isodow(dt))*interval 1 day,interval 0 day)
+(if(draw(i,10,550)<8,210+draw(i,640,551),draw(i,1440,552)))*interval 1 minute applied from base),
events as (select *,applied+d1*interval 1 day short_at,short_at+d2*interval 1 day meet_at,meet_at+d3*interval 1 day offer_at from timed)
select * exclude(dt,d1,d2,d3),
case laststep when 1 then applied when 2 then short_at when 3 then meet_at else offer_at end+
(if(withdrew,10,1)+draw(i,7,553))*interval 1 day reject_at
from events order by i""")
sql('drop table _routing')
put('job_application',"""select a.i,j,cp,case when quality>=85 then cp+1000000 when quality>=15 then cp end,
src,@application_status.applied+currentstep-1,applied,
if(draw(a.i,100,560)<if(quality>=60,17,5),
['I am interested in the ','I would like to apply for the ','Please consider me for the ','I am writing about the '][1+draw(a.i,4,561)]||role_name||' position. '||
['I can share a sample of my work in ','My recent training covered ','I would welcome a chance to discuss ','I am especially interested in '][1+draw(a.i,4,562)]||skill_name||'.',null)
from _app a join _person p on p.i=a.cp join job_role jr on jr.id=roleof(j) join skill sk on sk.id=skillof(p.r,draw(a.i,4,563))""",actor='candidate_profile_id')
put('application_status_history',"""select (i-1)*5+k,i,if(k=1,null,@application_status.applied+k-2),
if(k>laststep,@application_status.rejected,@application_status.applied+k-1),
if(k=1,cp,rec(org(j))),if(k>laststep,reject_at,[applied,short_at,meet_at,offer_at,joined][k]),null
from _app cross join range(1,6)z(k) where k<=laststep+if(currentstep=6,1,0)""",actor='changed_by')
put('application_answer',"""select (i-1)*3+k,i,(j-1)*3+k,
case when k=1 then (j-1)*5+1+draw(i,3,8) when k=2 then (j-1)*5+4+draw(i,2,11) end,if(k=3,['A client delivery project','A supervised research project','An independent portfolio project','A team assignment'][1+draw(i,4,564)],null)
from _app cross join range(1,4)z(k) where j<=20000 and (k<=2 or i%4=0)""",stamp="(select applied_at from job_application x where x.id=v.job_application_id)")
put('candidate_shortlist',"""select i,j,cp,i,rec(org(j)),short_at,case when currentstep=6 then @shortlist_status.removed when laststep>=3 then @shortlist_status.advanced else @shortlist_status.active end from _app where laststep>=2
union all select 5000000+i,i,950000+(i-1)%10000+1,null,rec(i),pub+interval 5 day,@shortlist_status.active from _job where i<=30000""",actor='shortlisted_by')
put('interview',"""select i+5000000*k,i,rec(org(j)),@interview_type.phone+draw(i,3,3),k+1,
if(k=0,meet_at-interval 1 hour,timestamp '2026-12-20'+draw(i,12,565)*interval 1 day),if(k=0,meet_at,null),
if(k=0,@interview_status.completed,@interview_status.scheduled+i%3) from _app cross join range(2)z(k) where laststep>=3 and (k=0 or s=7)""",actor='interviewer_user_account_id',stamp="if(round_number=1,scheduled_at-interval 12 hour, timestamp '2026-12-16')")
put('interview_feedback',"""select id,id,interviewer_user_account_id,1+draw(id,5,33),
case when exists(select 1 from _app m where m.i=interview.job_application_id and m.laststep>=4) then 'Recommended for the next stage.' else 'Reviewed practical experience and communication.' end,if(exists(select 1 from _app m where m.i=interview.job_application_id and m.laststep>=4),@recommendation_id.advance,@recommendation_id.hold) from interview where completed_at is not null""",stamp="(select completed_at + (5+draw(x.id,320,785))*interval 1 minute from interview x where x.id=v.interview_id)",actor='evaluator_user_account_id')
put('job_offer',"""select a.i,a.i,pos+if(s=37,2,s),pay(r,applicant.xp)+90000,'INR',@salary_frequency.annual,offer_at,
case when s=37 and not withdrew and a.i%2=1 then reject_at else offer_at+case when s=37 then 8 when currentstep=5 then 5+draw(a.i,7,566) else 18+draw(a.i,8,566) end*interval 1 day end,
if(currentstep=5,joined,offer_at+(26+draw(a.i,36,567))*interval 1 day),case when currentstep=5 or withdrew then @offer_status.accepted when s=37 then if(a.i%2=0,@offer_status.declined,@offer_status.expired) else @offer_status.pending end from _app a join _job b on b.i=a.j join (select i person_key,xp from _person) applicant on applicant.person_key=a.cp where laststep>=4""",stamp='offered_at')
put('candidate_joining',"select id,id,job_position_id,expected_joining_date,@joining_status.joined from job_offer where offer_status_id=@offer_status.accepted and id in (select i from _app where joined is not null)",stamp='joining_date')
put('application_rejection',"""select i,i,case when withdrew then @rejection_reason.withdrawn_after_acceptance when s=37 then @rejection_reason.offer_declined+i%2 else @rejection_reason.skills+draw(i,4,9) end,rec(org(j)),reject_at,null from _app where currentstep=6""",actor='rejected_by')
put('job_search_history',"""select i,(i-1)%950000+1,role_name,cityof(i),id,1+draw(i,5,12),1+draw(i,3,6),iso(i%480000),if(i%12=0,0,1+draw(i,210,3)) from range(1,2000001) r(i) join job_role on id=roleof(i)""",actor='candidate_profile_id')
put('saved_job',"select i,cp,j,applied-interval 1 hour from _app where i<=500000",actor='candidate_profile_id')
put('candidate_referral',"select i,cp,rec(org(j)),j,applied-interval 3 hour,@referral_status.accepted from _app where src=@application_source.referral",actor='referrer_user_account_id',stamp='referral_date')
put('profile_view',"""select i,cp,rec(org(j)),org(j),applied+interval 1 hour,null from _app where i<=2000000""",actor='viewer_user_account_id')
put('candidate_bookmark_history',"select id,candidate_profile_id,viewer_user_account_id,organisation_id,@action_type.bookmark,viewed_at+interval 2 minute from profile_view where id<=250000",actor='user_account_id')
# The gig pool reuses identities but owns its own worker profiles and assignments.
put('gig_worker_profile',"""select p.i,p.i,nm,profile_headline,p.city,c.country_id,p.xp,
case when p.i<=92000 then @profile_status.active else @profile_status.inactive+(p.i%3) end from _person p join candidate_profile cp on p.i=cp.id join city c on c.id=p.city where p.i<=100000""",actor='user_account_id',stamp="'2025-12-01'")
put('gig_worker_service',"""select (i-1)*3+k+1,i,s.id,skill_name||' support',xp,true from _person cross join range(3)z(k) join skill s on s.id=skillof(r,k) where i<=100000""",stamp="'2025-12-01'")
put('gig_worker_availability',"""select id+k*100000,id,if(k=0,@availability_type.once,@availability_type.recurring),
if(k=0,'2026-01-01','2027-01-01'),if(k=0,'2026-12-31','2027-02-28'),if(k=0,null,@recurring_day.monday+id%7),'09:00','17:00','Asia/Kolkata' from gig_worker_profile cross join range(2)z(k)""",stamp="'2025-12-01'")
temp('gig',f"""select i,org(i) o,roleof(i) r,case when i<=70000 then date '2026-02-01'+draw(i,260,8)::int when i<=80000 then date '2026-12-20' when i<=95000 then date '2027-01-15' else date '2026-09-01' end dt,1+i%3 days_n,
6000+500*(i%19) price,case when i<=70000 then @request_status.completed when i<=80000 then @request_status.assigned
when i<=90000 then @request_status.open when i<=93000 then @request_status.published when i<=95000 then @request_status.draft when i<=98000 then @request_status.cancelled else @request_status.expired end st from {rng(100000)}""")
put('gig_request',"""select i,o,emp(o),role_name||' project','Short project in '||industry_name||'. Deliver a work summary and handover notes.',cityof(o),1+i%3,dt,dt+(days_n-1)::int,
if(i%2=0,@pricing_type.fixed,@pricing_type.rate),if(i%2=0,price*days_n,null),if(i%2=1,price,null),1,if(i%2=1,@rate_unit.day,null),st,
case when st=@request_status.draft then null when dt>date '2026-12-31' then date '2026-12-10' else dt-20 end from _gig join job_role on job_role.id=r join industry d on d.id=area(i)""",actor='requested_by',stamp="'2026-01-01'")
put('gig_request_skill',"select (i-1)*2+k+1,i,skillof(r,k),@proficiency_level.beginner,k=0 from _gig cross join range(2) z(k)",stamp="'2026-01-01'")
put('gig_application',"""select i+k*90000,i,1+(i-1+50*k)%90000,
case when k=0 and i<=80000 then @gig_application_status.accepted when i>80000 then @gig_application_status.pending when k=2 and i%3=0 then @gig_application_status.withdrawn else @gig_application_status.rejected end,
if(i<=80000,dt-15,date '2026-12-12'),if(i>80000 or k=2 and i%3=0,null,emp(o)),if(i>80000 or k=2 and i%3=0,null,dt-10),
if(i<=80000 and k>0 and not(k=2 and i%3=0),'Another applicant was selected',null)
from _gig cross join range(9)z(k) where i<=90000 and k<=floor(pow(draw(i,100000,805)/100000.0,2)*9)""",actor='gig_worker_profile_id')
put('gig_assignment',"""select i,i,'SIM-FULFIL-'||i%3,'TEST-HANDOFF-'||i,if(i<=70000,@assignment_status.completed,@assignment_status.assigned),dt-9,
if(i<=70000,dt,null),if(i<=70000,dt+(days_n-1)::int+interval 18 hour,null),if(i<=70000,dt+days_n::int,dt-8) from _gig where i<=80000""")
put('gig_earning_reference',"""select i+k*80000,i,'SIM-FULFIL-'||i%3,'TEST-EARN-'||i||'-'||k,
if(k=0,@earning_type.estimated,if(i<=70000,@earning_type.total,@earning_type.projected)),price*days_n,1,
if(k=0,dt-8,if(i<=70000,dt+days_n::int,dt-7)),if(k=0,dt-8,if(i<=70000,dt+days_n::int,dt-7)) from _gig cross join range(2)z(k) where i<=80000""",stamp='reported_at')
put('gig_worker_list',"""select i,o,if(i%3=0,i+40000,i),if(i%3=0,@list_type.blacklist,@list_type.favourite),emp(o),'2026-12-17',null from _gig where i<=50000""",actor='added_by')
put('gig_rating',"""select i,i,i,o,emp(o),1+draw(i,5,429),null,dt+(days_n+1)::int from _gig where i<=70000""",actor='rated_by')
# The same underlying accounts and devices are used by sessions, logins and audits.
put('registered_device',f"""select i,case when i<=850000 then i when i<=950000 then i-850000 else i+50000 end,sha256('test-device-'||i),
['Notebook','Phone','Tablet'][1+i%3],@device_type.laptop+i%3,['Linux','Android','iPadOS'][1+i%3],'2024-03-05',
case when i<=810000 then recent(i)+interval 5 minute when i between 950001 and 990000 then recent(i+50000)+interval 5 minute else timestamp '2026-11-30' end,if(i between 850001 and 900000,@device_status.inactive+i%3,@device_status.active) from {rng(1000000)}""",actor='user_account_id')
put('device_status_history',"""select id-850000,id,@device_status.active,device_status_id,user_account_id,'2026-12-01',if(device_status_id=@device_status.revoked,@revocation_reason.replacement,null) from registered_device where id between 850001 and 900000""",actor='changed_by')
temp('ses',"""select i+k*850000 sid,if(i>810000,i+190000,i) uid,if(i>810000,i+140000,i) dev,k,
case k when 0 then timestamp '2025-04-01'+draw(i,220,88)*interval 1 day when 1 then timestamp '2026-01-06'+draw(i,145,33)*interval 1 day else recent(uid) end login_tm
from range(1,850001)t(i) cross join range(3)z(k)""")
put('identity_session',"""select sid,uid,dev,sha256('test-session-'||sid),login_tm,login_tm+interval 5 minute,login_tm+interval 8 hour,
if(k=2 and login_tm>timestamp '2026-12-18 04:00' and uid%3=0,null,login_tm+if(k=0,interval 8 hour,interval 40 minute)),
case when k=2 and login_tm>timestamp '2026-12-18 04:00' and uid%3=0 then @session_status.active when k=0 then @session_status.expired when k=1 and uid%4=0 then @session_status.revoked else @session_status.ended end from _ses""",actor='user_account_id')
put('login_history',"""select sid,uid,login_tm,'192.0.2.'||(1+uid%250),dev,@login_status.success,null from _ses union all
select 2550000+i,case when i<=240000 then i when i<=330000 then 960001+i%10000 when i<=390000 then 1000001+i%50000 else null end,
timestamp '2026-12-12'+(i%7200)*interval 1 minute,'198.51.100.'||(1+i%250),case when i<=240000 then i end,@login_status.failed,
case when i<=240000 then @failure_reason.invalid_credentials when i<=330000 then @failure_reason.account_restricted when i<=390000 then @failure_reason.device_limit else @failure_reason.other end
from range(1,450001)z(i)""")
put('candidate_activity',"""select sid,uid,@activity_type.login,login_tm,'Successful login' from _ses where uid<=1000000
union all select 2550000+i,i,if(i%2=0 and quality>=15,@activity_type.resume_download,@activity_type.profile_update),iso(i),if(i%2=0 and quality>=15,'Downloaded own resume','Updated profile') from _person where i<=450000""",actor='candidate_profile_id')
put('sourcing_request',"""select i,i,o,emp(o),@sourcing_request_type.targeted+i%2,'Identify suitable candidates for '||role_name,10,@request_status.open,pub+interval 1 day,'2026-12-30',null from _job join job_role on id=r where i<=30000""",actor='requested_by')
put('consultant_request',"""select id+k*30000,id,1050001+(id-1+17*k)%10000,requested_by,case when k=0 then @request_status.accepted when id%3=0 then @request_status.pending else @request_status.declined end,
requested_at+interval 2 hour,if(k=1 and id%3=0,null,requested_at+interval 1 day),if(k=1 and id%3<>0,'Capacity reached',null),if(k=0,requested_at+interval 1 day,null),if(k=1 and id%3<>0,requested_at+interval 1 day,null)
from sourcing_request cross join range(2)z(k)""",actor='requested_by')
put('outreach_batch',"""select id,id,rec(id),'Role outreach '||id,@outreach_channel.in_app,@batch_status.completed,10,requested_at+interval 3 day,requested_at+interval 3 day,requested_at+interval 3 day+interval 1 hour from sourcing_request""",stamp='scheduled_at')
put('outreach_recipient',"""select (id-1)*10+k,id,1+(id-1+50000*k)%950000,
case when k=10 then @recipient_status.failed when k<4 then @recipient_status.responded else @recipient_status.delivered end,
started_at+k*interval 1 minute,if(k<4,started_at+interval 1 day,null),if(k<4,@response_type.interested+k%2,null),null from outreach_batch cross join range(1,11)z(k)""",stamp='contacted_at')
put('sourcing_request_shortlist',"""select row_number() over(order by id),job_requirement_id,id,shortlisted_by,shortlisted_at from candidate_shortlist where job_requirement_id<=30000 and (job_application_id is null or id in (select i from _app where s between 17 and 20))""",actor='added_by')
# Subscription periods and wallet credits. All billing is in INR.
put('subscription_plan',"""select i,'Team '||i,'TEAM-'||i,'Team access plan '||i,@billing_cycle.monthly+if(i<=10,2,i%2),10000+1000*i,1,i<>14 from range(1,15)t(i)""")
put('plan_entitlement',"""select (id-1)*5+k,id,@entitlement_type.seats+k-1,'quota',[5+id,2+(id%2),50*id,100*id,25*id][k] from subscription_plan cross join range(1,6)z(k)""")
temp('sub',"""select i,org(i) o,1+(i-1)%10 plan_id,case when i<=50000 then @subscription_status.active
when i<=51000 then @subscription_status.expired when i<=52000 then @subscription_status.cancelled when i<=53000 then @subscription_status.suspended else @subscription_status.pending end st,
case when i<=50000 then date '2026-01-01' when i<=52000 then date '2025-01-01' else date '2027-01-01' end dt from range(1,54001)z(i)""")
put('organisation_subscription',"""select i,o,plan_id,st,dt,dt+interval 1 year-interval 1 day,i%4<>0,if(i<=52000,dt,null),if(st=@subscription_status.cancelled,date '2025-11-01',null) from _sub""",stamp="least(start_date::date-1,date '2026-12-01')")
put('subscription_history',"""select i+k*54000,i,case when k=1 then @subscription_status.pending when k=2 then @subscription_status.active end,
case when k=0 then @subscription_status.pending when k=1 and i<=52000 then @subscription_status.active else st end,
adm(o),case when k=0 then least(dt-1,date '2026-12-01') when k=1 then least(dt,date '2026-12-02') when st=@subscription_status.cancelled then date '2025-11-01' else date '2025-12-31' end,null from _sub cross join range(3)z(k) where k=0 or k=1 and i<=53000 or k=2 and i between 50001 and 52000""",actor='changed_by')
put('licence',"""select i,o,i,'LIC-'||i,5+plan_id,2+plan_id%2,case when i<=50000 then @licence_status.active when i<=51000 then @licence_status.expired when i<=52000 then @licence_status.revoked when i<=53000 then @licence_status.suspended else @licence_status.inactive end from _sub""",stamp="if(id<=50000,'2026-01-01',if(id<=52000,'2025-01-01','2026-12-02'))")
put('licence_seat',"""select i+50000*k,i,[emp(i),rec(i),rec(i+1),adm(i),rec(i),rec(i+1)][k+1],adm(i),
if(k>=4,date '2026-01-01',if(k in (1,2),date '2026-01-05',date '2026-01-01')),if(k>=4,date '2026-01-04',null),
case when k<4 then @seat_status.active when k=4 then @seat_status.revoked else @seat_status.expired end from _org cross join range(6)z(k) where k not in (2,3) or k=2 and draw(i,10,806)<7 or k=3 and draw(i,10,807)<6""",actor='assigned_by')
temp('payment',"""select i,org(i) o,case when i<=50000 then i when i>250000 and i<=252000 then i-200000 end sub,
case when i<=50000 or i between 250001 and 252000 then 10000+1000*(1+(i-1)%10) else 100+25*draw(i,61,570) end amt,
case when i<=252000 then 0 else 1+(i%4) end status_n,
case when i<=50000 then timestamp '2026-01-01' when i<=250000 then timestamp '2026-01-02'+(65*((i-50001)//50000)+draw(i,10,571))*interval 1 day when i<=252000 then timestamp '2025-01-01' else timestamp '2026-12-16' end dt from range(1,262001)t(i)""")
put('payment_order',"""select i,o,sub,'ORD-'||i,'DEMO-PAY-'||i,amt,1,@payment_status.successful+status_n,dt,if(status_n=0,dt+interval 1 minute,null) from _payment""")
put('payment_transaction',"""select i,i,'TEST-TXN-'||i,if(sub is null,@transaction_type.recharge,@transaction_type.capture),@transaction_status.successful+status_n,amt,1,if(status_n=1,null,dt+interval 1 minute) from _payment""",stamp="coalesce(processed_at,'2026-12-16')")
put('invoice',"""select i,o,sub,i,'INV-'||i,dt,dt+interval 15 day,amt,1,@invoice_status.paid from _payment where sub is not null""",stamp="invoice_date")
put('refund',"""select i,i,'REF-'||i,50*(1+draw(i,100,572)),1,case when i%9=0 then @refund_status.pending when i%11=0 then @refund_status.failed when draw(i,40,811)=0 then @refund_status.cancelled else @refund_status.successful end,
emp(i),dt,if(i%9=0,null,dt+(1+draw(i,8,573))*interval 1 day),'Service adjustment' from (select i, timestamp '2026-01-03'+draw(i,325,574)*interval 1 day dt from _org) adj where i<=5000""",actor='requested_by')
temp('postings',"""select i-50000 entry_id,o w,@transaction_type.recharge kind,'payment_transaction' reference_kind,i rid,amt val,'Credit purchase' note,dt+interval 1 minute ts from _payment where i between 50001 and 250000
union all select 200000+id,id,@transaction_type.debit,'outreach_batch',id,-10,'Batch outreach',started_at from outreach_batch
union all select 230000+i,g,@transaction_type.debit,'profile_download_history',i,-2,'Profile download',applied+interval 90 minute from _app where s<=6""")
put('wallet',"select w,w,null,1,sum(val),@wallet_status.active from _postings group by w order by w",stamp="'2026-01-01'",up="'2026-12-18 12:00'")
put('wallet_ledger',"""select entry_id,w,kind,reference_kind,rid,val,sum(val) over(partition by w order by ts,entry_id),note,ts from _postings order by entry_id""",stamp='transaction_timestamp')
put('credit_consumption',"""select id-200000,wallet_id,if(reference_type='outreach_batch',@service_type.outreach,@service_type.download),reference_type,reference_id,-amount,transaction_timestamp,@consumption_status.successful from wallet_ledger where amount<0""",stamp='consumed_at')
put('profile_download_history',"""select a.i,g,rec(g),cp,l.id,2,l.transaction_timestamp from _app a join wallet_ledger l on l.id=a.i+230000 where s<=6""",actor='downloaded_by')
# Preferences, community and support.
put('notification_preference',"""select i,i,@notification_type.job_alert,@channel.email,i%3<>0 from _person""",actor='user_account_id',stamp="'2025-12-01'")
put('job_alert_preference',"""select i,i,role_name||' opportunities',r,city,1+i%2,1+i%3,pay(r,xp),pay(r,xp)+240000,1,@frequency.daily+i%3,true from _person join job_role on id=r where i<=200000""",actor='user_account_id',stamp="'2025-12-01'")
put('notification',"""with messages as (
select i n,i u,@notification_type.security typ,['New sign-in','Device activity','Account activity summary','Security settings updated','Login confirmation'][1+draw(i,5,575)] title,'event/account/'||i message_ref from _person where i<=950000
union all select 950000+i,i,@notification_type.job_alert,'New openings for '||role_name,'event/alert/'||i from _person join job_role on id=r where i<=50000)
select *,timestamp '2026-11-01'+draw(n,58000,576)*interval 1 minute sent,if(draw(n,100,577)<if(typ=@notification_type.security,62,39),sent+(1+draw(n,3600,578))*interval 1 minute,null) from messages""")
put('notification_delivery',"""select id,id,@channel.in_app,'DEMO-IN-'||id,@delivery_status.delivered,created_at,created_at+(1+draw(id,8,579))*interval 1 second,null from notification
union all select id+1000000,id,@channel.email,'DEMO-EMAIL-'||id,if(draw(id,20,750)=0,@delivery_status.failed,@delivery_status.delivered),created_at,
if(draw(id,20,750)=0,null,created_at+(2+draw(id,50,580))*interval 1 second),if(draw(id,20,750)=0,'Synthetic delivery failure',null) from notification where id<=500000""",stamp='attempted_at')
put('user_language_preference',"select i,i,if(i%3=0,2,1),'2025-12-01' from _person",actor='user_account_id',stamp="'2025-12-01'")
put('user_privacy_setting',"select i,i,@privacy_setting_type.profile_visibility,if(i>950000,'private','registered'),'2025-12-01' from _person",actor='user_account_id',stamp="'2025-12-01'")
put('community_post',"""select i,i,'Preparing for a '||role_name||' interview','Which tools do you use for '||lower(skill_name)||'?',@post_status.published,'2026-03-01','2026-03-02' from _person join job_role j on j.id=r join skill v on v.id=skillof(r,0) where i<=60000""")
put('community_reaction',"""select i,1+(i-1)%60000,60000+i,@reaction_type.like+i%3,iso(100000+i) from range(1,240001)z(i)""",actor='user_account_id')
put('support_ticket',"""select i,i,null,'TKT-'||i,['Resume upload','Profile update','Application tracking','Notification settings'][1+i%4],
'Please help me review the current settings.',@priority.low+i%4,if(i%5=0,@ticket_status.assigned,@ticket_status.resolved),1067001+i%100,iso(i),if(i%5=0,null,iso(i+1440)) from range(1,25001)z(i)""",actor='user_account_id')
put('support_ticket_history',"""select id+25000*k,id,if(k=0,null,@ticket_status.open+k-1),@ticket_status.open+k,if(k=0,user_account_id,assigned_to),created_at+[0,45,1440][k+1]*interval 1 minute,null from support_ticket cross join range(3)z(k) where k<2 or resolved_at is not null""",actor='changed_by')
put('faq',"""select id+1000*k,if(k=0,'What does '||description||' refer to?','Where is '||description||' used?'),description||' is an option in '||replace(split_part(label_key,'.',1),'_',' ')||'.',1,@category.account+id%6,true,1067001,'2026-01-01' from ui_label cross join range(2)t(k)""",stamp="'2025-01-01'")
put('referral_event',"""select i,i,100000+i,'REFERRAL-'||i,@referral_status.completed,'2025-05-01','2025-06-01' from range(1,50001)z(i)""",actor='referrer_user_account_id')
# Audit examples use entity identifiers only. Keep credential material and
# contact data out of event_details.
audit=[
 ('user_role','assigned_by','role_grant','assigned_at'),('consent_record','user_account_id','consent','recorded_at'),
 ('identity_verification','user_account_id','verification','created_at'),('user_block','blocker_user_account_id','block','blocked_at'),
 ('organisation_block','blocker_user_account_id','block','blocked_at'),('profile_view','viewer_user_account_id','access','viewed_at'),
 ('profile_download_history','downloaded_by','download','downloaded_at'),('licence_seat','assigned_by','seat_grant','assigned_at'),
 ('job_requirement','posted_by','posting','created_at'),('gig_assignment','1067105','handoff','handoff_at'),
 ('gig_worker_list','added_by','blacklist','added_at'),('gig_application','requester_decision_by','decision','decision_at'),
 ('application_rejection','rejected_by','decision','rejected_at'),('outreach_batch','created_by','outreach','started_at'),
 ('payment_transaction','1067105','payment','created_at'),('refund','requested_by','refund','requested_at'),
 ('device_status_history','changed_by','session_change','changed_at'),('consultant_request','consultant_user_account_id','decision','responded_at'),
 ('support_ticket_history','changed_by','status_change','changed_at'),('organisation_verification','1067105','verification','submitted_at'),
 ('identity_session','user_account_id','session_change','ended_at'),('wallet_ledger','1067105','payment','transaction_timestamp')]
aq=[f"select {10000000*(n+1)}+id,{actor},@action_type.{act},'{t}',id,{dt},null,@action_status.success,'Synthetic audit event' from {t} where {dt} is not null" for n,(t,actor,act,dt) in enumerate(audit)]
aq.append("select id,coalesce(user_account_id,1067105),@action_type.login_failed,'login_history',id,attempted_at,ip_address,@action_status.denied,'Login denied' from login_history where login_status_id=@login_status.failed")
put('audit_log',' union all '.join(aq),actor='actor_user_account_id')
# Event facts and dated snapshots. The daily job summary is a submission
# cohort, whereas the organisation summary uses actual event days.
put('dim_date',"""select daykey(d),d,day(d),month(d),monthname(d),quarter(d),year(d),week(d),isodow(d)>5 from generate_series(date '2017-01-01',date '2031-12-31',interval 1 day) t(d)""")
put('dim_candidate',"""select p.id,p.id,if(e.id is null,4,5),p.city_id,
case when total_experience_months=0 then 'Fresher' when total_experience_months<=24 then 'Up to 2 years' when total_experience_months<=60 then '2 to 5 years' when total_experience_months<=120 then '5 to 10 years' else 'Over 10 years' end,p.employment_status_id,'2024-01-04',null,true
from candidate_profile p left join candidate_education e on e.id=p.id+1000000 and e.education_status_id=@education_status.graduated""")
put('dim_job',"select id,id,job_role_id,industry_id,employment_type_id,work_type_id,job_status_id,created_at,null,true from job_requirement")
put('dim_organisation',"select o.id,o.id,organisation_type_id,industry_id,l.country_id,l.city_id,o.created_at,null,true from organisation o join organisation_location l on o.id=l.organisation_id and l.is_headquarters")
put('dim_location',"select id,id,state_id,country_id,city_name from city")
put('dim_subscription',"select id,id,plan_name,billing_cycle_id,created_at,null,true from subscription_plan")
put('fact_job_application',"""select id,id,candidate_profile_id,job_requirement_id,org(job_requirement_id),daykey(applied_at),application_status_id,1 from job_application""")
put('fact_hiring',"select i,i,cp,j,org(j),daykey(joined),1 from _app where joined is not null")
put('fact_job_posting',"select i,i,o,i,daykey(pub),if(st in (@job_status.closed,@job_status.expired),daykey(changed),null),n from _job where pub is not null")
put('fact_subscription_revenue',"""select p.i,p.i,p.o,s.plan_id,daykey(p.dt),p.amt-coalesce(r.refund_amount,0),1,1
from _payment p join _sub s on s.i=p.sub left join refund r on r.payment_transaction_id=p.i and r.refund_status_id=@refund_status.successful
where p.status_n=0""")
put('fact_candidate_activity',"select id,candidate_profile_id,candidate_profile_id,daykey(activity_timestamp),activity_type_id,1 from candidate_activity")
put('fact_gig_activity',"""select a.id,a.id,org(a.id),daykey(coalesce(completed_at,handoff_at)),assignment_status_id,e.amount,e.currency_id
from gig_assignment a left join gig_earning_reference e on e.gig_assignment_id=a.id and e.earning_type_id=@earning_type.total""")
put('aggregate_job_performance',"""select j*10000+daykey(applied),j,org(j),daykey(applied),count(*),countif(laststep>=2),countif(laststep>=3),countif(laststep>=4),countif(laststep=5) from _app group by j,daykey(applied)""")
put('aggregate_organisation_performance',"""select o*10000+d,o,d,sum(p),sum(a),sum(h),sum(r) from (
select organisation_key o,date_key d,0 p,application_count a,0 h,0 r from aggregate_job_performance
union all select organisation_key,posted_date_key,1,0,0,0 from fact_job_posting
union all select organisation_key,joining_date_key,0,0,1,0 from fact_hiring
union all select organisation_key,transaction_date_key,0,0,0,amount from fact_subscription_revenue
) q group by o,d""")
put('analytics_refresh_log',"""select i,['applications','hiring','postings','revenue'][1+i%4],iso(i*450),iso(i*450+5),
if(i%100=0,@refresh_status.failed,@refresh_status.completed),if(i%100=0,0,1+draw(i,1000,33)),if(i%100=0,'Simulated interruption before publish',null)
from range(1,1001)z(i)""")
assert set(p.stem for p in out.glob('*.parquet'))==set(model)
print('All tables generated. Run validate.py against this directory before packaging.')
