"""Compare identical seeded at-bats, with timing error in seconds."""
from harness import page,run,browser,pw,root
import collections,statistics,sys,json,subprocess
js=(root/'tests/balance.js').read_text()
plan,n=sys.argv[1],int(sys.argv[2])
for ref in sys.argv[3:]:
 p=page(source=None if ref=='current' else subprocess.check_output(['git','show',ref+':index.html']).decode())
 for label,a in dict(ES=[57,98],FA=[49,91],GS=[42,98],CS=[74,98],SS=[98,98]).items():
  g=[]
  for i in range(0,n,30):
   g+=run(p,js.replace('CONFIG',json.dumps([*a,74,i,min(n-i,30),plan])))
  counts=collections.Counter(x['pa'] for x in g)
  centered=[x['v'] for x in g if x.get('q',0)>=.62]
  print('PITCH_PA',json.dumps([ref,plan,label,n,counts,sum(x['swings'] for x in g),sum(x['misses'] for x in g),round(sum(centered),3),len(centered)]),flush=True)
 p.close()
browser.close();pw.stop()
