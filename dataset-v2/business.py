from engine import *
def metrics(folder,out):
 db=connect()
 for t in model:register(db,folder,t)
 result=[]
 for header,q in re.findall(r'^-- (M\d\d\|[^\n]+)\n([^;]+);',(BASE/'business.sql').read_text(),re.M):
  mod,owner,metric,unit,definition=header.split('|')
  n,d=db.execute(q).fetchone()
  if n is None or d is None or d==0:raise ValueError('Not measurable '+metric)
  result.append(dict(module=mod,owner=owner,metric=metric,unit=unit,definition=definition,numerator=str(n),denominator=str(d),value=float(n)/float(d)*(100 if unit=='%' else 1),sql=q))
 assert len(result)==25
 funnel=db.execute("""select l.code,count(*) from job_application a join lookup_value l on l.id=a.application_status_id group by l.code""").fetchall()
 reached=db.execute("""select l.code,count(distinct job_application_id) from application_status_history h join lookup_value l on l.id=h.new_status_id group by l.code""").fetchall()
 channels=db.execute("""select v.code,count(*),countif(w.code='joined') from job_application a join lookup_value v on v.id=a.application_source_id join lookup_value w on w.id=a.application_status_id group by 1 order by 1""").fetchall()
 out.write_text(json.dumps(dict(metrics=result,snapshot=dict(funnel),ever=dict(reached),sources=channels),indent=2))
 db.close()
if __name__=='__main__':metrics(*map(Path,sys.argv[1:]))
