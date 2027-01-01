"""Compare seeded v4.7.1 and worktree logs, including replays of changed calls."""
import ast, csv, json, re, statistics, subprocess, sys
from collections import Counter
from pathlib import Path
from harness import browser, pw, root, page, run

src=Path(sys.argv[1])
out=root/'docs/quality'
def read(name):
    return [json.loads(line) for line in (src/name).read_text().splitlines()]

def save(name,rows):
    with (out/(name+'.csv')).open('w',newline='') as f:
        table=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        table.writeheader()
        table.writerows(rows)

def same_games(old,new):
    assert len(old)==len(new) and len(old)>0
    types=Counter()
    for a,b in zip(old,new):
        assert a['ref']=='v4.7.1' and b['ref']=='current'
        for k in a.keys()-{'ref','events','hits'}:
            assert a[k]==b[k],(k,a[k],b[k])
        assert len(a['events'])==len(b['events'])
        delta=[0,0]
        for x,y in zip(a['events'],b['events']):
            if x==y:continue
            assert x[:2]+x[3:]==y[:2]+y[3:] and x[2]=='SINGLE' and y[2] in ('H','ERROR'),(x,y)
            types[y[2]]+=1
            delta[y[0]]+=int(y[2]=='H')
        assert [u+v for u,v in zip(a['hits'],delta)]==b['hits']
    print(len(old),'matched games, identical inning scores, singles recoded',dict(types))
    return [old,new]

def split(name):
    rows=read(name+'.games')
    return same_games(rows[:len(rows)//2],rows[len(rows)//2:])

pa=[read(v+'.pa') for v in ['before','after']]
assert len(pa[0])==len(pa[1])==4000
cases={'AS':(91,98,74),'ES':(57,98,74),'GS':(42,98,74),'FA':(49,91,74),'GG':(42,42,74),'SS':(98,98,74),'SG':(98,42,74),'FC':(49,74,74),'FCfast':(49,74,98),'GSfast':(42,98,98)}
# In the old recorder a non-hit SINGLE fell into the residual ground bucket.
# Recheck the actual reason and outs, so reaching safely cannot count as an out.
changed=[]
for a,b in zip(*pa):
    if a==b:continue
    assert a['pa']=='ground' and b['pa'] in ('H','E')
    assert {**a,'pa':b['pa']}==b
    changed.append((a,b))
js=(root/'tests/balance.js').read_text().replace('...rec});','...rec,outs:count.outs,reason:ballState.reason});')
audit=[]
for j,ref in enumerate(['v4.7.1','current']):
    p=page(source=None if j else subprocess.check_output(['git','show',ref+':index.html']).decode())
    for c in changed:
        x=c[j]
        row,=run(p,js.replace('CONFIG',json.dumps([*cases[x['case']],x['i'],1])))
        assert row['pa']==x['pa'] and row['outs']==0 and 'arrive' in row and row['origin']==x['origin']
        if c[1]['pa']=='H':
            assert '空洞' in row['reason']
        else:assert '空洞' not in row['reason']
        audit.append(dict(version=ref,group=x['case'],index=x['i'],classification=x['pa'],outs=row['outs'],reason=row['reason']))
    p.close()
browser.close()
pw.stop()
print('replayed',len(changed),Counter((r['version'],r['reason']) for r in audit))
save('calls',audit)
standard=same_games(read('before.games'),read('after.games'))
teams=split('teams')
plans={k:split(k) for k in ['70','120','180','mix']}
rates=[]
games=[]
def report(group,rows,side):
    n=len(rows)
    counts=Counter(x[2] for g in rows for x in g['events'] if x[0]==side)
    hits=sum(g['hits'][side] for g in rows)
    runs=sum(g['score'][side] for g in rows)
    ab=sum(counts.values())-counts['BB']
    return dict(version=rows[0]['ref'],group=group,side=side,games=n,PA=sum(counts.values()),hits=hits,runs=runs,
                runs_per_game=round(runs/n,3),shutout_pct=round(100*sum(not g['score'][side] for g in rows)/n,2),
                avg=round(hits/ab,4),obp=round((hits+counts['BB'])/sum(counts.values()),4),
                doubles=counts['2BH'],hr=counts['HR'],walks=counts['BB'],strikeouts=counts['K'])
for i,ref in enumerate(['v4.7.1','current']):
    for group,ratings in cases.items():
        samples=[x for x in pa[i] if x['case']==group]
        n=len(samples)
        assert n==400
        box=Counter(x['pa'] for x in samples)
        ab=n-box['BB']
        hits=box['H']+box['2BH']+box['HR']
        ground=box['ground']-(0 if i else sum(x['case']==group for x,y in changed))
        g=report(group,[x for x in teams[i] if x['group']==group],0)
        games.append(g)
        rates.append(dict(version=ref,group=group,power=ratings[0],contact=ratings[1],speed=ratings[2],PA=n,AB=ab,
            singles=box['H'],doubles=box['2BH'],hr=box['HR'],walks=box['BB'],ground_outs=ground,
            single_pct=round(100*box['H']/ab,2),double_pct=round(100*box['2BH']/ab,2),
            hr_pct=round(100*box['HR']/ab,2),walk_pct=round(100*box['BB']/n,2),avg=round(hits/ab,4),
            obp=round((hits+box['BB'])/n,4),ground_pct=round(100*ground/ab,2),
            team_games=g['games'],team_runs_per_game=g['runs_per_game'],team_shutout_pct=g['shutout_pct']))
    for n in [3,5,7]:
        for side in [0,1]:
            games.append(report('standard'+str(n),[x for x in standard[i] if x['n']==n],side))
    for k,v in plans.items():games.append(report('pitch'+k,v[i],1))
save('batting',rates)
save('games',games)
render=[]
for series,role in [('render','guest'),('host','host'),('guest','guest'),('isolated','guest')]:
    for row in (src/(series+'.log')).read_text().splitlines():
        ref,data=row.split(' ',1)
        render.append(dict(series=series,role=role,version=ref,ticks=None)|ast.literal_eval(data))
save('render',render)
network=[]
for ref,name in [('v4.7.1','before'),('current','after')]:
    lines=(src/(name+'.net')).read_text().splitlines()
    assert lines[-1].startswith('verified checkpoints')
    for i,line in enumerate(lines):
        if not line.startswith('network '):continue
        f=line.split()
        people=lines[i-1].split()
        hit=lines[i+1].split(' hit ')[1].split()
        network.append(dict(version=ref,RTT=f[1],side=f[2],jitter=f[3],loss=f[4],outage=f[5],stall=f[6],
            duration_ms=f[8],bytes=sum(map(int,re.search(r'bytes \[(\d+), (\d+)\]',line).groups())),
            pitch_ticks=int(f[13]),pitch_max=float(f[16]),hit_ticks=int(hit[0]),hit_max=float(hit[1] or 0) if hit[0]!='0' else 0,
            player_samples=int(people[1]),player_mean=float(people[3]),player_max=float(people[4]),result=' '.join(f[18:])))
    items=[x for x in network if x['version']==ref]
    frames=[x for x in render if x['version']==ref and x['series'] in ('render','isolated')]
    print(ref,len(items),'wire bytes',sum(x['bytes'] for x in items),'same-tick maxima',
          [max(x[k] for x in items) for k in ('pitch_max','hit_max','player_max')])
    print(len(frames),'mean fps / median p95 / mean live bytes',statistics.mean(x['fps'] for x in frames),
          statistics.median(x['p95'] for x in frames),statistics.mean(x['live'] for x in frames))
assert len(network)==134
for x,y in zip(network[:67],network[67:]):
    for key in x.keys()-{'version','bytes'}:assert x[key]==y[key],(key,x[key],y[key])
save('network',network)
