import sys,json,collections,statistics
def avg(a):return round(statistics.mean(a),5) if a else None
for file in sys.argv[1:]:
 groups=collections.defaultdict(list)
 for x in map(json.loads,open(file)):
  if 'score' in x:
   if x['n']==7 and x['seed0']<100:
    print('MATCH',json.dumps([x['seed0'],x['score'],x['hits'],*[dict(collections.Counter(e[2] for e in x['events'] if e[0]==s)) for s in [0,1]],sum(e[4]>=2 for e in x['events'])],separators=(',',':')))
   continue
  groups[x['case']].append(x)
 for key,g in groups.items():
  a=collections.Counter(x['pa'] for x in g)
  d=dict(a,N=len(g),shallow=sum(x['pa']=='H' and x.get('z',99)<=31.85 for x in g))
  for k in ['v','range','eta']:d[k]=avg([x[k] for x in g if k in x])
  for k,b in [('motion','kick'),('start','kick'),('caught','kick'),('release','caught'),('base','release'),('arrive','kick')]:
   d[k]=avg([(x[k]-x[b])/1000 for x in g if k in x and b in x])
  d['margin']=avg([(x['base']-x['kick'])/1000-x['eta'] for x in g if 'base' in x])
  print('PLAYS',key,json.dumps(d,separators=(',',':')))
