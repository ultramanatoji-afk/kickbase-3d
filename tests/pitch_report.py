"""Summarize local, seeded pitch runs. See docs/pitch/README.md to reproduce."""
import csv
import json
import sys
from collections import Counter
from pathlib import Path
from statistics import mean

logs = Path(sys.argv[1])
out = Path(__file__).resolve().parents[1] / 'docs' / 'pitch'
refs = ['3bfa58c', 'current']


def write(name, rows):
    with (out / (name + '.csv')).open('w', newline='') as f:
        save = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        save.writeheader()
        for row in rows:
            save.writerow({k: round(v, 6) if isinstance(v, float) else v for k, v in row.items()})


def flight():
    rows = []
    for ref in refs:
        data = json.loads(Path('/tmp/pitch-' + ref + '.json').read_text())
        assert len(data) == 3150
        for pct in sorted({x['percent'] for x in data}):
            for spin in ['all', -1, 0, 1]:
                g = [x for x in data if x['percent'] == pct and spin in ('all', x['spin'])]
                n = [x['n'] for x in g]
                coverage = sum(x['predicted']['min'] <= x['n'] <= x['predicted']['max']
                               for x in g) if ref == 'current' else ''
                rows.append(dict(ref=ref, pct=pct, spin=spin, samples=len(g),
                                 forward=mean(x['speed'] for x in g), seconds=mean(x['t'] for x in g),
                                 minimum=min(n), maximum=max(n), bounces=mean(n),
                                 short_rate=mean(x['short'] for x in g),
                                 strike_rate=mean(x['strike'] for x in g),
                                 break_tiles=mean(x['curve'] for x in g if x['spin']) if spin else 0,
                                 within_preview=coverage))
    write('flight', rows)


def batting():
    rows = []
    data = [json.loads(line.removeprefix('PITCH_PA ')) for plan in ['70', '90', '120', '150', '180', 'mix']
            for line in (logs / ('pa' + plan)).read_text().splitlines()]
    assert len(data) == 60
    for ref in refs:
        for speed in ['70', '90', '120', '150', '180', 'mix', 'all']:
            for skill in ['ES', 'FA', 'GS', 'CS', 'SS', 'all']:
                g = [x for x in data if x[0] == ref and speed in ('all', x[1]) and skill in ('all', x[2])]
                c = sum((Counter(r[4]) for r in g), Counter())
                n = sum(r[3] for r in g)
                assert n == sum(c.values()) and n > 0
                hits = c['H'] + c['2BH'] + c['HR']
                swings = sum(r[5] for r in g)
                misses = sum(r[6] for r in g)
                solid = sum(r[8] for r in g)
                rows.append(dict(ref=ref, speed=speed, skill=skill, pa=n, swings=swings, miss=misses,
                                 whiff=misses / swings, strikeouts=c['K'], walks=c['BB'], errors=c['E'],
                                 singles=c['H'], doubles=c['2BH'], hr=c['HR'],
                                 avg=hits / (n - c['BB']), obp=(hits + c['BB']) / n,
                                 solid=solid, exit_speed=sum(r[7] for r in g) / solid))
    write('batting', rows)


def games():
    rows = []
    for prefix, plans in [('g', ['70', '120', '180', 'mix', 'cpu']), ('vs', ['70', '120', '180', 'mix'])]:
        for plan in plans:
            matches = [json.loads(line) for line in (logs / (prefix + plan)).read_text().splitlines()]
            for ref in (refs if prefix == 'g' else ['current']):
                for length in ([3, 5, 7] if plan == 'cpu' else [7]):
                    g = [x for x in matches if x['ref'] == ref and x['n'] == length]
                    assert sorted(x['seed0'] for x in g) == list(range(10 if length == 7 else 1))
                    for team in [0, 1]:
                        c = Counter(ev[2] for x in g for ev in x['events'] if ev[0] == team)
                        rows.append(dict(ref=ref, mode=g[0]['mode'], plan=plan, innings=length,
                                         games=len(g), team=team, runs=mean(x['score'][team] for x in g),
                                         hits=mean(x['hits'][team] for x in g), strikeouts=c['K'], walks=c['BB'],
                                         hr=c['HR'], doubles=c['2BH']))
    write('games', rows)


if __name__ == '__main__':
    flight()
    batting()
    games()
