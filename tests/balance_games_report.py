"""One row per build, mode and scheduled length. Runs and hits count both teams."""
import sys,json,collections,csv
rows=list(map(json.loads,open(sys.argv[1])))
out=csv.writer(sys.stdout)
out.writerow('ref mode length games runs hits singles doubles HR scorelessTeams scoringHalvesWithSingleNoXBH'.split())
for ref in dict.fromkeys(x['ref'] for x in rows):
 for mode in ['cpu','host','all']:
  for n in ([3,5,7] if mode!='all' else [0]):
   group=[x for x in rows if x['ref']==ref and (mode=='all' or x['mode']==mode) and (not n or x['n']==n)]
   if not group:continue
   assert all(x['score'][0]!=x['score'][1] for x in group)
   events=collections.Counter(k for x in group for _,_,k,*_ in x['events'])
   halves=0
   for x in group:
    for side,lines in enumerate(x['lines']):
     for i,r in enumerate(lines,1):
      if r in (0,'X',None):continue
      h={k for s,j,k,*_ in x['events'] if s==side and i==j}
      if 'H' in h and not h.intersection({'HR','2BH'}):halves+=1
   out.writerow([ref,mode,n,len(group),*[round(sum(sum(x[f]) for x in group)/len(group),3) for f in ['score','hits']],*[round(events[k]/len(group),3) for k in ('H','2BH','HR')],sum(x['score'].count(0) for x in group),halves])
