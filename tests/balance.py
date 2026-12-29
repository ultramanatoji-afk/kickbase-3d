"""Scripted inputs to actual game functions. No Firebase or live rooms."""
from harness import page,browser,pw,run,root
import subprocess,json,sys,time
ref,amount,out=sys.argv[1:4]
source=(root/'index.html').read_text() if ref=='current' else subprocess.check_output(['git','show',ref+':index.html']).decode()
cases={'GS':(42,98,74),'FA':(49,91,74),'GG':(42,42,74),'SS':(98,98,74),'SG':(98,42,74),'FC':(49,74,74),'FCfast':(49,74,98),'GSfast':(42,98,98)}
p=page(source=source)
js=(root/'tests/balance.js').read_text()
start=time.monotonic()
with open(out,'w') as f:
 for label,vals in cases.items():
  if len(sys.argv)>4 and label not in sys.argv[4:]:continue
  for i in range(0,int(amount),40):
   v=run(p,js.replace('CONFIG',json.dumps([*vals,i,min(int(amount)-i,40)])))
   for r in v:f.write(json.dumps(dict(case=label,**r))+'\n')
   f.flush()
  print(label,round(time.monotonic()-start,1),flush=True)
browser.close();pw.stop()
