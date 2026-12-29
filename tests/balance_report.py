import json,sys,statistics,collections,math
def report(filename):
 groups=collections.defaultdict(list)
 for line in open(filename):
  r=json.loads(line);groups[r['case']].append(r)
 for name,rows in groups.items():
  c=collections.Counter(r['pa'] for r in rows)
  ab=len(rows)-c['BB'];h=c['H']+c['HR']+c['2BH']
  def avg(key,start=None):
   a=[r[key]-(r[start] if start else 0) for r in rows if key in r and (not start or start in r)]
   return round(statistics.mean(a),3) if a else None
  def pct(k):return round(100*k/ab,2) if ab else None
  speeds=sorted(r['v'] for r in rows if 'v'in r)
  diff=[(r['base']-r['kick'])/1000-r['eta'] for r in rows if 'base'in r]
  yield dict(type=name,PA=len(rows),AB=ab,**{k:c[k] for k in ['H','2BH','HR','ground','fly','K','BB','E']},
   **{k+'%':pct(c[k]) for k in ['H','2BH','HR','ground','fly','K']},BBpct=round(c['BB']*100/len(rows),2),
   AVG=pct(h),OBP=round((h+c['BB'])*100/len(rows),2),speed=avg('v'),v10_50_90=[round(speeds[int(len(speeds)*p)],2) for p in [.1,.5,.9]] if speeds else [],
   eta_s=avg('eta'),arrive_ms=avg('arrive','kick'),chase_ms=avg('chase','kick'),catch_ms=avg('caught','kick'),release_ms=avg('release','caught'),cover_ms=avg('cover','kick'),flight_ms=avg('base','release'),base_ms=avg('base','kick'),margin_s=round(statistics.mean(diff),3) if diff else None,races=len(diff))
if __name__=='__main__':
 for filename in sys.argv[1:]:
  print(filename)
  for r in report(filename):print(*list(r.values())[:12],r['speed'],r['v10_50_90'],r['catch_ms'],r['margin_s'])
