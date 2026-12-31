"""Sample actual lineup screens with a repeatable RNG. No simulated players."""
from harness import browser, page, run, pw
from collections import Counter
import json, statistics, subprocess, sys
from pathlib import Path

def describe(rows):
 n=len(rows)
 columns=list(zip(*rows))
 profiles=Counter(rows)
 return dict(n=n,percent=[{x:round(100*t.count(x)/n,3) for x in 'SABCDEFG'} for t in columns],
     mean_G0_S7=round(statistics.mean('GFEDCBAS'.index(x) for r in rows for x in r),4),
     multiple_A_plus=round(100*sum(sum(x in 'AS' for x in r)>=2 for r in rows)/n,3),
     distinct=len(profiles),common=profiles.most_common(5),
     correlations=[round(statistics.correlation(['GFEDCBAS'.index(c) for c in col],['GFEDCBAS'.index(c) for c in other]),4)
                   for i,col in enumerate(columns) for other in columns[i+1:]])

for ref in sys.argv[1:] or ['current']:
 p=page(source=None if ref=='current' else subprocess.check_output(['git','show',ref+':index.html']).decode())
 run(p,'window.seed=771122')
 games=[]
 for j in range(50):
  games+=run(p,"""(()=>{
   const trials=[],keys=['pitch','control','slider','shoot'],code=p=>keys.map(k=>rank(p[k])).join('');
   for(let i=0;i<100;i++){
    const prior=teams;
    openLineup();
    if(teams===prior||teams[0][0]===prior[0][0])throw Error('reused players');
    const all=teams.map(t=>t.map(code));
    const pool=teams.map(t=>t.filter(p=>p.positions.includes(0)).map(code));
    const visible=Array.from(document.querySelectorAll('#pitchTable tr')).slice(1)
      .map(row=>Array.from(row.querySelectorAll('.rank'),el=>el.textContent).join(''));
    if(visible.length!==2||visible.join()!=pool[0].join())throw Error('lineup');
    for(const k of abilityKeys){
      if(teams[0].map(p=>p[k]).sort().join()!=teams[1].map(p=>p[k]).sort().join())throw Error('unequal teams');
    }
    const starters=teams.map((t,side)=>code(t[fieldOrders[side][0]]));
    trials.push({all,pool:[visible,pool[1]],starters});
   }
   return trials;
  })()""")
 data={}
 for i,label in enumerate(['player','cpu']):
  data[label]=dict(generated=describe([s for g in games for s in g['all'][i]]),
    offered=describe([s for g in games for s in g['pool'][i]]),
    starter=describe([g['starters'][i] for g in games]),
    consecutive_duplicates=sum(a['pool'][i]==b['pool'][i] for a,b in zip(games,games[1:])))
  m=data[label]['offered']
  print(ref,label,m['percent'],m['multiple_A_plus'],m['distinct'],data[label]['starter']['multiple_A_plus'])
  if ref=='current':
   assert 2<m['multiple_A_plus']<9 and m['distinct']>1900
   assert max(map(abs,m['correlations']))<.05
   for col in m['percent']:
    assert all(abs(col[k]-v)<2 for k,v in zip('SABCDEFG',[3,7,15,25,25,15,7,3]))
 if ref=='current':
  for g in games:
   assert all(sorted(a)==sorted(b) for a,b in zip(zip(*g['pool'][0]),zip(*g['pool'][1])))
 Path('/tmp/pool-'+ref+'.json').write_text(json.dumps(data,indent=2)+'\n')
 p.close()
browser.close()
pw.stop()
