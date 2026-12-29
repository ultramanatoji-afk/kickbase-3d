"""Read sample_summary lines from 'gh run view RUN --log'."""
import collections,csv,json,re,sys
from pathlib import Path
out=Path('docs/balance/45')
out.mkdir(exist_ok=True)
data=collections.defaultdict(dict)
games=collections.defaultdict(dict)
for line in open(sys.argv[1]):
 m=re.search(r'\b(PLAYS|BEFORE|MATCH|ORIGINAL) (.*)',line)
 if not m or not re.match(r'^(?:[A-Za-z]+ \{"|\[\d)',m.group(2)):continue
 build,text=m.groups()
 if build in ('PLAYS','BEFORE'):
  k,j=text.split(' ',1)
  data[build][k]=collections.Counter(json.loads(j))
 else:
  j=json.loads(text)
  games[build][j[0]]=j
def ratio(x,n):return round(x/n,5) if n else ''
assert len(data['BEFORE'])==len(data['PLAYS'])==520
with open(out/'players.csv','w') as f:
 w=csv.writer(f,lineterminator='\n')
 w.writerow('build case PA AB singles shallowSingles doubles HR ground fly K BB errors singleRate shallowRate doubleRate HRRate groundRate flyRate KRate BBRate AVG OBP SLG speed range motion start caught release flight arrival theoretical margin'.split())
 for build in ['BEFORE','PLAYS']:
  for k,a in sorted(data[build].items()):
   pa=a['N'];ab=pa-a['BB'];h=a['H']+a['2BH']+a['HR']
   counts=[a[x] for x in 'H shallow 2BH HR ground fly K BB E'.split()]
   w.writerow([build,k,pa,ab,*counts,*[ratio(x,ab) for x in counts[:6]],ratio(a['K'],pa),ratio(a['BB'],pa),ratio(h,ab),ratio(h+a['BB'],pa),ratio(h+a['2BH']+3*a['HR'],ab),*[a[x] for x in 'v range motion start caught release base arrive eta margin'.split()]])
assert set(games['ORIGINAL'])==set(games['MATCH'])==set(range(100))
with open(out/'games.csv','w') as f:
 w=csv.writer(f,lineterminator='\n')
 w.writerow('build group teams runs hits AVG OBP XBH scorelessPct runs10Pct closePct doublePlaysPerGame K BB PA'.split())
 for build in ['ORIGINAL','MATCH']:
  g=list(games[build].values())
  for group,sides in [('human',[0]),('cpu',[1]),('overall',[0,1])]:
   a=sum((collections.Counter(x[s+3]) for x in g for s in sides),collections.Counter())
   scores=[x[1][s] for x in g for s in sides]
   hits=sum(x[2][s] for x in g for s in sides)
   n=len(scores);pa=sum(a.values())
   w.writerow([build,group,n,sum(scores)/n,hits/n,ratio(hits,pa-a['BB']),ratio(hits+a['BB'],pa),(a['2BH']+a['HR'])/n,scores.count(0)/n,sum(x>=10 for x in scores)/n,sum(abs(x[1][0]-x[1][1])<=1 for x in g)/len(g),sum(x[5] for x in g)/len(g),a['K'],a['BB'],pa])
