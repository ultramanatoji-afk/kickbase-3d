"""Scripted inputs to actual game functions. No Firebase or live rooms."""
from harness import page,browser,pw,run,root
import subprocess,json,sys,time
ref,amount,out=sys.argv[1:4]
source=(root/'index.html').read_text() if ref=='current' else subprocess.check_output(['git','show',ref+':index.html']).decode()
cases={'AS':(91,98,74),'ES':(57,98,74),'GS':(42,98,74),'FA':(49,91,74),'GG':(42,42,74),'SS':(98,98,74),'SG':(98,42,74),'FC':(49,74,74),'FCfast':(49,74,98),'GSfast':(42,98,98)}
if 'grid' in sys.argv:
 import itertools
 ratings=dict(zip('SABCDEFG',[98,91,83,74,66,57,49,42]))
 cases={''.join(t):tuple(ratings[c] for c in t) for t in itertools.product(ratings,repeat=3)}
 cases={k:v for k,v in cases.items() if k.startswith(sys.argv[5])}
p=page(source=source)
js=(root/'tests/balance.js').read_text()
start=time.monotonic()
with open(out,'w') as f:
 for label,vals in cases.items():
  if len(sys.argv)>4 and 'grid' not in sys.argv and label not in sys.argv[4:]:continue
  for i in range(0,int(amount),40):
   v=run(p,js.replace('CONFIG',json.dumps([*vals,i,min(int(amount)-i,40)])))
   for r in v:f.write(json.dumps(dict(case=label,**r))+'\n')
   f.flush()
  print(label,round(time.monotonic()-start,1),flush=True)
browser.close();pw.stop()
