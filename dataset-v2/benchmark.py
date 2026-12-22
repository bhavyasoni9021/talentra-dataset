"""Local read-only benchmark. Latency includes execute and fetching the full result."""
from engine import *
import resource,platform,subprocess,math,os
from concurrent.futures import ThreadPoolExecutor
def hardware():
 info={'platform':platform.system()+' '+platform.release()+' '+platform.machine(),'logical_cpus':os.cpu_count(),'engine':'DuckDB '+duckdb.__version__,'threads':4,'memory_limit':'2600 MB','date_utc':time.strftime('%Y-%m-%d',time.gmtime())}
 if platform.system()=='Darwin':
  for f in ['machdep.cpu.brand_string','hw.memsize']:
   info[f]=subprocess.run(['sysctl','-n',f],text=True,capture_output=True).stdout.strip() or 'unavailable'
 return info
def bench(folder,destination):
 db=connect()
 for t in model:register(db,folder,t)
 queries=re.findall(r'^-- (Q\d+) ([^\n]+)\n([^;]+);',(BASE/'benchmark.sql').read_text(),re.M)
 assert len(queries)==11
 summary=[];log=[]
 def session(job):
  case,name,sql,readers,n,worker=job
  c=db.cursor()
  for _ in range(2):
   result=c.execute(sql).fetchall()
   if not result:raise ValueError(case+' empty')
  times=[]
  for i in range(n):
   t=time.perf_counter();rows=c.execute(sql).fetchall();ms=(time.perf_counter()-t)*1000
   assert rows==result
   times.append(ms);log.append([case,readers,worker,i+1,ms,len(rows)])
  c.close();return times
 for case,name,sql in queries:
  for readers in ([1,4] if case=='Q03' else [1]):
   jobs=[(case,name,sql,readers,100//readers,i) for i in range(readers)]
   cpu=time.process_time();t=time.perf_counter()
   with ThreadPoolExecutor(max_workers=readers) as pool:
    samples=sorted(x for batch in pool.map(session,jobs) for x in batch)
   wall=time.perf_counter()-t;used=time.process_time()-cpu
   p=lambda pct:round(samples[math.ceil(len(samples)*pct/100)-1],3)
   summary.append(dict(case=case,task=name,readers=readers,runs=len(samples),p50_ms=p(50),p95_ms=p(95),p99_ms=p(99),completed_per_second=round(len(samples)/wall,2),cpu_seconds=round(used,3),wall_seconds=round(wall,3),errors=0))
   print(case,readers,p(95),flush=True)
 info=hardware()
 info.update(peak_process_RSS_MiB=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1048576 if platform.system()=='Darwin' else 1024),1),measurements=summary)
 destination.with_suffix('.json').write_text(json.dumps(info,indent=2))
 with destination.with_suffix('.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['case','readers','worker','run','ms','rows']);w.writerows(sorted(log))
 db.close()
if __name__=='__main__':bench(*map(Path,sys.argv[1:]))
