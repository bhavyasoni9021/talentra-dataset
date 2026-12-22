"""Compare two logical builds using counts and two order-independent 64-bit row hash aggregates."""
from engine import *
a,b,dest=map(Path,sys.argv[1:])
db=connect()
def fingerprint(t,folder):
 cols=','.join('"'+f+'"' for f in columns(t))
 return db.execute(f"select count(*),bit_xor(h),sum(h::hugeint) from (select hash({cols}) h from read_parquet({lit(folder/(t+'.parquet'))}))").fetchone()
with dest.open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['table_name','original_rows','original_xor','original_sum','rebuilt_rows','rebuilt_xor','rebuilt_sum','match'])
 for t in model:
  aa=fingerprint(t,a); bb=fingerprint(t,b)
  w.writerow([t,*aa,*bb,int(aa==bb)])
  if aa!=bb:print('Different contents',t)
