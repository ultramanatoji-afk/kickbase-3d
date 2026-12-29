"""Exercise CPU and two independent game instances with actual field events."""
from harness import page,run,browser,pw,root,json
host,guest=page(),page()
fn=(root/'tests/defense.js').read_text()
for name in ['ground','fly','weak','short','carry','wall','tag','lead','nearCover','closeDirect','double','loaded','miss','direct','late','pitcherCover','offAxis','gap','rebound','roof','drop']:
 def play(p,mode,events=(),delay=0):
  return run(p,'('+fn+')('+json.dumps(mode)+','+json.dumps(name)+','+json.dumps(events)+','+str(delay)+')')
 cpu=play(host,'cpu')
 h=play(host,'host')
 for delay in (0,6):
  g=play(guest,'guest',h['events'],delay)
  assert len(h['trace'])==len(g['trace']),name
  for i,(a,b) in enumerate(zip(h['trace'],g['trace'])):
   assert len(a)==len(b) and a[0]==b[0] and max(abs(u-v) for u,v in zip(a[1:],b[1:]))<1e-6,(name,delay,i,a,b)
  print(name,delay,len(h['trace']),h['roles'],h['steps'],len(h['events']),g['corrections'])
browser.close()
pw.stop()
