"""Printable review pack. Regenerate after build.py with ReportLab."""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.utils import simpleSplit
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth
from collections import Counter
import json
root=Path(__file__).parent
data=json.loads((root/'metrics.json').read_text())
pages=[data[i:i+3] for i in range(0,len(data),3)]
W,H=960,676
pdf=canvas.Canvas(str(root/'Stakeholder-Scorecards.pdf'),pagesize=(W,H))
pdf.setTitle('Talentra | Stakeholder KPI scorecards | Release v2.0.0')
pdf.setAuthor('Talentra')
ink='#172039';sub='#53617B';violet='#5944BE';pale='#F1EFFF';teal='#077565';gold='#964409';white='#FFFFFF'
state={'Met':teal,'Review':gold,'Monitor':violet,'No data':sub}
def rect(x,y,w,h,c):
 pdf.setFillColor(HexColor(c));pdf.rect(x,H-y-h,w,h,fill=1,stroke=0)
def t(x,y,text,size=14,col=ink,b=False,width=875,lines=1):
 font='Helvetica-Bold' if b else 'Helvetica'
 while True:
  chunks=simpleSplit(str(text),font,size,width)
  if len(chunks)<=lines:break
  size-=.25
  assert size>=9.25,text
 pdf.setFillColor(HexColor(col));pdf.setFont(font,size)
 for i,line in enumerate(chunks):pdf.drawString(x,H-y-i*(size+3),line)
def start(n,title,desc):
 rect(0,0,W,6,violet);t(36,33,'TALENTRA    /    STAKEHOLDER KPIs',11,violet,True)
 t(623,33,'SYNTHETIC   /   18 DEC 2026 UTC   /   V2.0.0',11,sub,True)
 t(36,78,title,32,ink,True);t(36,106,desc,15,sub)
 rect(36,632,888,1,'#D9DFEC')
 t(36,654,'Proposed operational targets    /    All available history unless a window is stated    /    SQL in metrics.json',11,sub)
 t(866,654,f'{n:02}  /  25',12,violet,True)
def fmt(v):
 return f'{v:,.2f}'.rstrip('0').rstrip('.') if v is not None else 'N/A'
def value(m,v):
 n=m[v]['value'];u=m['unit']
 if n is None:return 'N/A'
 return ('INR ' if u=='INR' else '')+fmt(n)+('%' if u=='%' else '' if u in ['ratio','INR'] else ' '+u)
def goal(m):
 return (m['target']+('%' if m['unit']=='%' else ' '+m['unit'])) if m['target'] else 'Monitor only'
start(1,'Which decisions need attention?','72 KPIs across 24 stakeholder groups. Each page identifies an owner, a decision and the evidence behind it.')
counts=Counter(m['v2']['state'] for m in data)
rect(36,132,888,95,ink)
for i,(s,desc) in enumerate([('Met','targets met'),('Review','need review'),('Monitor','monitor only'),('No data','no eligible records')]):
 x=57+217*i;t(x,182,counts[s],32,white,True);t(x,207,desc,14,'#D9DAFA')
t(36,256,'Open a stakeholder page',18,ink,True)
for i,group in enumerate(pages):
 x=36+299*(i//8);y=287+31*(i%8)
 t(x,y,'%02d'%(i+2),11,violet,True);t(x+27,y,group[0]['role'],14,ink,True,253)
 pdf.linkRect('',str(i+2),(x,H-y-4,x+275,H-y+14),relative=0,thickness=0)
rect(36,532,888,83,pale)
t(51,555,'How to interpret these results',14,violet,True)
t(51,575,'The 9.51/10 quality score evaluates the dataset itself. The operational targets here are working assumptions for a demo. Each eligible KPI counts once. We exclude measures without a target or an eligible population. Review the targets with each owner before use.',13,ink,False,849,3)
pdf.showPage()
for i,group in enumerate(pages):
 n=i+2; a=group[0];pdf.bookmarkPage(str(n));pdf.addOutlineEntry(a['role'],str(n))
 start(n,a['role'],a['decision'])
 rect(36,128,888,43,ink)
 scored=[m for m in group if m['v2']['state'] in ['Met','Review']]
 t(50,155,a['owner']+'    /    '+a['cadence'],14,white,True)
 t(676,155,f"{sum(m['v2']['state']=='Met' for m in scored)} of {len(scored)} eligible targets met" if scored else 'No eligible targets',14,'#BAF0E6',True)
 for x,title in [(36,'KPI'),(390,'V1 BASELINE'),(555,'V2 ACTUAL'),(720,'TARGET'),(845,'STATUS')]:t(x,197,title,10,sub,True)
 for j,m in enumerate(group):
  y=212+121*j
  rect(36,y,888,1,'#DCE1EC')
  t(36,y+22,m['id'],11,violet,True);t(76,y+22,m['title'],15,ink,True,305)
  t(390,y+22,value(m,'v1'),14,sub,False,155);t(555,y+22,value(m,'v2'),15,ink,True,154)
  t(720,y+22,goal(m),13,ink,False,118)
  s=m['v2']['state'];t(845,y+22,s,13,state[s],True)
  t(36,y+48,m['definition'],13,sub,False,882,2)
  if m['unit'] in ['%','ratio']:t(36,y+85,'V2 inputs    '+fmt(m['v2']['n'])+' / '+fmt(m['v2']['d']),12,violet,True)
  t(36,y+106,'Action    '+m['action'],13,ink,True,885)
 rect(36,579,888,38,pale);t(49,603,'Evidence gap    '+a['missing'],13,violet,True,858)
 pdf.showPage()
pdf.save()
