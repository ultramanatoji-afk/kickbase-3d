"""Generate the RTDB fragment and the isolated emulator fixture. No live deployment."""
import json
from pathlib import Path
def obj(fields,validation='true'):
 return {'.validate':"newData.hasChildren("+str(list(fields))+") && ("+validation+")",
         **{k:({'.validate':v} if isinstance(v,str) else v) for k,v in fields.items()},'$other':{'.validate':False}}
def val(node,k):return f"{node}.child('{k}').val()"
def num(maximum):return f"newData.isNumber() && newData.val()>=0 && newData.val()<={maximum} && newData.val()%1===0"
def owner():return {'.read':'auth!=null && auth.uid===$u'}
def allof(*x):return ' && '.join(x)
def member(game,pid):return f"({val(game,'host/pid')}==={pid} || {val(game,'guest/pid')}==={pid})"
def before(key):return f"root.child('spark1/{key}').child(auth.uid)"
def after(key):return f"newData.parent().parent().child('{key}').child(auth.uid)"
own='auth!=null && auth.uid===$u'
auth='auth!=null'
user=before('users')
pid=val(user,'pid')
nextUser=after('users')
nextPid=val(nextUser,'pid')
nextTotal=after('totals')
afterRoot="newData.parent().parent()"
clean=f"!newData.exists() && !{nextUser}.exists()"
pattern="newData.isString() && newData.val().matches(/^[a-f0-9]{32}$/)"
s={}
home={'.validate':"newData.hasChild('tower') && (newData.child('tower').val()==='none' ? !newData.hasChild('floor') && !newData.hasChild('room') : newData.hasChildren(['floor','room']))",
 'tower':{'.validate':"newData.val()==='none' || newData.val()==='A' || newData.val()==='B'"},
 'floor':{'.validate':num(38)+" && newData.val()>=8 && (newData.parent().child('tower').val()==='A' || newData.val()<=27)"},
 'room':{'.validate':"newData.isString() && newData.val().matches(/^[AB][123]$/) && newData.val().beginsWith(newData.parent().child('tower').val())"},
 '$other':{'.validate':False}}
board=f"{afterRoot}.child('board').child(newData.child('pid').val())"
deleted=allof("newData.parent().parent().child('owners').child(data.child('pid').val()).val()===false",*[f"!{afterRoot}.child('{k}').child($u).exists()" for k in ['totals','rivals','modes','used','pending']],*[f"!{afterRoot}.child('{k}').child(data.child('pid').val()).exists()" for k in ['names','board']])
profile=obj({'pid':pattern+" && (!data.exists() || newData.val()===data.val())",
 'name':"newData.isString() && newData.val().length<=32 && newData.val().matches(/^[^ 　](.*[^ 　])?$/) && !newData.val().matches(/.*["+chr(1)+"-"+chr(31)+chr(127)+"].*/)",
 'listed':"newData.isBoolean()",'home':home},allof(
 f"{afterRoot}.child('owners').child(newData.child('pid').val()).val()===$u",
 f"{afterRoot}.child('names').child(newData.child('pid').val()).val()===newData.child('name').val()",
 f"(newData.child('listed').val()===true && {nextTotal}.exists() ? {board}.child('name').val()===newData.child('name').val() : !{board}.exists())"))
s['users']={'$u':{**owner(),'.write':f"{own} && (newData.exists() || (data.exists() && {deleted}))",**profile}}
s['owners']={'$p':{'.write':f"{auth} && ((!data.exists() && newData.val()===auth.uid && {nextPid}===$p) || (data.val()===auth.uid && newData.val()===false && !{nextUser}.exists()))"}}
publicWrite=f"{auth} && (({nextPid}===$p && {afterRoot}.child('owners').child($p).val()===auth.uid) || ({pid}===$p && {clean}))"
s['names']={'$p':{'.read':f"{auth} && ({pid}===$p || {before('rivals')}.child($p).exists())",
 '.write':publicWrite+f" && newData.val()==={val(nextUser,'name')}"}}
g="root.child('spark1/games').child($id)"
inGame=allof(auth,user+'.exists()',member(g,pid))
room="root.child('kickbaseRooms268').child($id)"
create="!data.exists() && newData.exists()"
game={'.read':inGame,
 '.validate':"(!newData.hasChildren(['host','guest']) || (newData.child('host/pid').val()!==newData.child('guest/pid').val() && newData.child('host/side').val()!==newData.child('guest/side').val())) && newData.hasChild('agree')===newData.hasChild('confirmed')"}
for role in ['host','guest']:
 game[role]={'.write':allof(auth,create,user+'.exists()',"$id.matches(/^4a42[a-f0-9]{28}$/)",val(room,role)+'===auth.uid',val(room,'host')+'!=='+val(room,'guest'),room+".hasChildren(['host','guest','createdAt'])",val(room,'createdAt')+'>now-3600000',val(room,'createdAt')+'<=now'),
 **obj({'pid':'newData.val()==='+pid,'side':num(1),'at':'newData.val()===now'})}
lineKeys='innings runs pa hits doubles hr bb k rbi ab'.split()
c=lambda k:val('newData',k)
team=obj({k:num(10000) for k in lineKeys},allof(c('innings')+'>=2',c('pa')+'<=150*'+c('innings'),c('ab')+'==='+c('pa')+'-'+c('bb'),c('hits')+'+'+c('k')+'<='+c('ab'),c('doubles')+'+'+c('hr')+'<='+c('hits'),c('hr')+'<='+c('rbi'),c('rbi')+'<='+c('runs'),c('runs')+'+'+c('k')+'<='+c('pa'),c('pa')+'-'+c('runs')+'<=6*'+c('innings'),c('pa')+'-'+c('runs')+'>=3*('+c('innings')+'-1)',c('k')+'<=3*'+c('innings')))
game['result']={'.write':allof(inGame,create,g+".hasChildren(['host','guest'])",val(g,'host/at')+'>now-86400000',val(g,'guest/at')+'>now-86400000'),
 **obj({'author':'newData.val()==='+pid,'hash':"newData.isString() && newData.val().matches(/^[a-f0-9]{64}$/)",'mode':"newData.val()==='3'||newData.val()==='5'||newData.val()==='7'",'a':team,'b':team},
 allof(c('a/runs')+'!=='+c('b/runs'),c('a/innings')+">=("+c('mode')+"==='3'?3:("+c('mode')+"==='5'?5:7))",
 "("+c('a/innings')+'==='+c('b/innings')+' || ('+c('a/innings')+'==='+c('b/innings')+'+1 && '+c('b/runs')+'>'+c('a/runs')+'))'))}
for k,v in [('agree',val(g,'result/hash')),('confirmed','now')]:
 game[k]={'.write':allof(inGame,create,g+".hasChild('result')",val(g,'result/author')+'!=='+pid,'newData.val()==='+v,val(g,'host/at')+'>now-86400000')}
s['games']={'$id':game}
s['pending']={'$u':{**owner(),'.write':own,'.validate':"newData.isString() && newData.val().matches(/^4a42[a-f0-9]{28}$/) && "+member("root.child('spark1/games').child(newData.val())",pid)}}
# The same atomic patch must advance totals, the selected format, rival, board and use marker.
def aggregate(kind):
 key=c('last')
 match="root.child('spark1/games').child("+key+")"
 mine=val(match,'host/pid')+'==='+pid
 first=f"(({mine}?{val(match,'host/side')}:{val(match,'guest/side')})===0)"
 other=f"({mine}?{val(match,'guest/pid')}:{val(match,'host/pid')})"
 def event(k,reverse=False):
  a,b=[val(match,'result/'+i+'/'+k) for i in ('ab' if not reverse else 'ba')]
  return f"({first}?{a}:{b})"
 def prev(k):return f"(data.hasChild('{k}')?{val('data',k)}:0)"
 win=event('runs')+'>'+event('runs',True)
 fields={'games':'1','wins':'('+win+'?1:0)'}
 conditions=[key+".matches(/^4a42[a-f0-9]{28}$/)",user+'.exists()',member(match,pid),match+".hasChild('agree')",f"!{before('used')}.child({key}).exists()"]
 if kind=='totals':
  for sub,index in [('modes',val(match,'result/mode')),('rivals',other)]:
   conditions.append(f"{after(sub)}.child({index}).child('last').val()==={key}")
  conditions.extend([f"{after('used')}.child({key}).val()===true",c('at')+'==='+val(match,'confirmed'),f"({val(nextUser,'listed')}!==true || {afterRoot}.child('board').child({pid}).child('games').val()==={c('games')})"])
 else:
  conditions.extend(["newData.parent().parent().parent().child('totals').child($u).child('last').val()==="+key,"$key==="+(other if kind=='rivals' else val(match,'result/mode'))])
 result={'last':'newData.isString()'}
 for k,delta in fields.items():
  check=f"{c(k)}==={prev(k)}+{delta}"
  conditions.append(check)
  result[k]="newData.isNumber()"
 if kind!='rivals':
  conditions.extend([c('streak')+'===('+win+'?'+prev('streak')+'+1:0)',c('best')+'===('+prev('best')+'>'+c('streak')+'?'+prev('best')+':'+c('streak')+')'])
  result.update(streak='newData.isNumber()',best='newData.isNumber()')
 if kind=='totals':result['at']='newData.isNumber()'
 return obj(result,allof(*conditions))
s['totals']={'$u':{**owner(),'.write':own+f" && (newData.exists() || {clean})",**aggregate('totals')}}
for kind in ['used','modes','rivals']:
 node={**owner(),'.write':own+' && '+clean}
 if kind=='used':
  node['$id']={'.write':allof(own,create,'newData.val()===true',"newData.parent().parent().parent().child('totals').child($u).child('last').val()===$id")}
 else:node['$key']={'.write':own+' && newData.exists()',**aggregate(kind)}
 s[kind]={'$u':node}
# Publish only opted-in players, and only the seven sortable fields.
t="newData.parent().parent().child('totals').child(auth.uid)"
fields={'games':'newData.isNumber()','name':'newData.isString()'}
conditions=[val(nextUser,'listed')+'===true',c('name')+'==='+val(nextUser,'name'),c('games')+'==='+val(t,'games')]
for k in ['wins','best']:
 fields[k]='newData.isNumber()'
 conditions.append(c(k)+'===0-'+val(t,k))
limits=json.loads(Path('tools/eligibility.json').read_text())
for k,field,num,minimum in [('rate','games','wins',limits['rate'])]:
 conditions.append(f"({val(t,field)}>={minimum}?{c(k)}===(0-{val(t,num)})/{val(t,field)}:!newData.hasChild('{k}'))")
src=Path('spark.mjs')
import re
src.write_text(re.sub(r'export const limits=.*?;', 'export const limits='+json.dumps(limits,separators=(',',':'))+';',src.read_text()))
card=obj(fields,allof(*conditions))
for k in ['rate']:card[k]={'.validate':'newData.isNumber()'}
s['board']={'.read':"auth!=null && query.limitToFirst!=null && query.limitToFirst<=20 && (query.orderByChild!=null || query.orderByKey)",
 '.indexOn':['wins','rate','hits','hr','avg','so','best'],'$p':{'.read':auth,'.write':publicWrite+f" && (newData.exists() || {val(nextUser,'listed')}!==true || !{nextTotal}.exists())",**card}}
# v2. Never erase old batting fields or increment them in a new aggregate.
for node in [s['totals']['$u'],s['modes']['$u']['$key']]:
 for k in lineKeys+['so','walks','allowed','defense','against','homers']:
  node[k]={'.validate':'newData.val()===data.val()'}
  node['.validate']+=f" && newData.child('{k}').val()===data.child('{k}').val()"
directory=afterRoot+".child('directory')"
s['users']['$u']['.validate']+=f" && (!{directory}.child({nextPid}).exists() || ({c('listed')}===true && {directory}.child({nextPid}).val()==={c('name')}))"
s['users']['$u']['.write']+=" && (newData.exists() || (!newData.parent().parent().child('directory').child(data.child('pid').val()).exists() && !newData.parent().parent().child('cards').child(data.child('pid').val()).exists()))"
s['directory']={'.read':auth+' && query.limitToFirst!=null && query.limitToFirst<=20 && query.orderByKey', '$p':{'.write':publicWrite,'.validate':allof(val(nextUser,'listed')+'===true','newData.val()==='+val(nextUser,'name'))}}
s['cpuUsed']={'$u':{**owner(),'.write':own+' && '+clean,'$id':{'.write':allof(own,create,'newData.val()===true',"newData.parent().parent().parent().child('current').child($u).child('id').val()===$id")}}}
cid=c('id')
oldGame="root.child('spark1/games').child("+cid+")"
isHost=val(oldGame,'host/pid')+'==='+pid
isA=f"(({isHost}?{val(oldGame,'host/side')}:{val(oldGame,'guest/side')})===0)"
proof=[member(oldGame,pid),oldGame+".hasChild('agree')",c('at')+'==='+val(oldGame,'confirmed'),c('mode')+'==='+val(oldGame,'result/mode'),val(nextTotal,'last')+'==='+cid,f"!{before('used')}.child({cid}).exists()"]
for k,key in dict(runs='runs',against='runs',hits='hits',hr='hr',ab='ab',so='k').items():
 a,b=('ba' if k in ('against','so') else 'ab')
 proof.append(c(k)+f"===({isA}?{val(oldGame,'result/'+a+'/'+key)}:{val(oldGame,'result/'+b+'/'+key)})")
cpuProof=allof(cid+".matches(/^cpu[a-f0-9]{32}$/)",f"!{before('cpuUsed')}.child({cid}).exists()",f"{after('cpuUsed')}.child({cid}).val()===true")
cards=afterRoot+".child('cards').child("+pid+")"
checks=[c('ab')+'<='+c('runs')+'+6*'+c('rounds'),c('hits')+'<='+c('runs')+'+6*'+c('rounds'),c('so')+'<=3*'+c('rounds'),c('rounds')+">=("+c('mode')+"==='3'?3:("+c('mode')+"==='5'?5:7))",c('runs')+'!=='+c('against'),c('hits')+'<='+c('ab'),c('hr')+'<='+c('runs'),c('hr')+'<='+c('hits'),f"({c('type')}==='cpu'?({cpuProof}):({allof(*proof)}))"]
for suffix,source in [("'all'",nextTotal),(c('mode'),after('modes')+'.child('+c('mode')+')')]:
 path=f".child('cards').child({pid}).child({c('type')}+{suffix}).child('games')"
 old="root.child('spark1')"+path
 checks.append(f"{afterRoot}{path}.val()===({old}.exists()?{old}.val()+1:({c('type')}==='cpu'?1:{source}.child('games').val()))")
s['current']={'$u':{**owner(),'.write':own+' && (('+user+'.exists() && newData.exists()) || ('+clean+'))',**obj({'id':'newData.isString()','type':"newData.val()==='cpu'||newData.val()==='net'",'mode':"newData.isString() && newData.val().matches(/^[357]$/)",'at':"newData.isNumber() && newData.val()>0 && newData.val()<=now+300000",**{k:f"newData.isNumber() && newData.val()>=0 && newData.val()<=10000 && newData.val()%1===0" for k in ['runs','against','hits','hr','ab','so','rounds']}},allof(*checks))}}
parent="newData.parent().parent().parent()"
e=parent+".child('current').child(auth.uid)"
ev=lambda k:val(e,k)
win=ev('runs')+'>'+ev('against')
isAll="$key==="+ev('type')+"+'all'"
def legacy(k):
 t=parent+".child('totals').child(auth.uid)"
 m=parent+".child('modes').child(auth.uid).child("+ev('mode')+")"
 return f"({isAll}?{val(t,k)}:{val(m,k)})"
def prev(k):return f"(data.exists()?{val('data',k)}:0)"
fields={k:'newData.isNumber()' for k in ['games','wins','best','streak']}
card=obj(fields)
card['.write']=allof(auth,pid+'===$p','newData.exists()',f"({isAll} || $key==={ev('type')}+{ev('mode')})",ev('id')+'!=='+val(before('current'),'id'))
for k,op in dict(games=prev('games')+'+1',wins=prev('wins')+f"+({win}?1:0)",streak=f"({win}?{prev('streak')}+1:0)",best=f"({prev('best')}>{c('streak')}?{prev('best')}:{c('streak')})").items():
 card['.validate']+=f" && {c(k)}===({ev('type')}==='net'?{legacy(k)}:{op})"
# An initial legacy copy can only come from the authenticated owner's old
# aggregate, with no high scores, and never replaces a populated card.
normalWrite=card['.write']
for key,v in dict(runs=ev('runs'),hits=ev('hits'),hr=ev('hr'),so=ev('so'),margin=ev('runs')+'-'+ev('against'),avg=ev('hits')+'/'+ev('ab')).items():
 valid={'margin':win,'avg':ev('ab')+'>0'}.get(key,'true')
 old=val('data',key+'/v')
 update=f"({valid} && (!data.hasChild('{key}') || {v}>{old}))"
 card[key]=obj({'at':'newData.isNumber()','v':'newData.isNumber()'})
 for sub,expr in [('v',v),('at',ev('at'))]:
  path=key+'/'+sub
  card['.validate']+=f" && ({isAll}?!newData.hasChild('{key}'):{c(path)}===({update}?{expr}:{val('data',path)}))"
def old_count(k):
 n=before('modes')
 return '('+' : '.join([f"$key==='net{m}'?{val(n,str(m)+'/'+k)}" for m in [3,5,7]]+[val(before('totals'),k)])+')'
migration=allof(auth,pid+'===$p',create,"$key.matches(/^net(all|3|5|7)$/)",*[c(k)+'==='+old_count(k) for k in ['wins','games','streak','best']],*[f"!newData.hasChild('{k}')" for k in ['runs','hits','hr','avg','margin','so']])
card['.write']=f"({normalWrite}) || ({migration})"
card['.validate']=f"({card['.validate']}) || ({migration})"
s['totals']['$u']['.validate']+=f" && {val(after('current'),'id')}==={c('last')} && {val(after('current'),'type')}==='net'"
s['cards']={'$p':{'.read':auth+" && ("+pid+"===$p || root.child('spark1/directory').child($p).exists() || root.child('spark1/board').child($p).exists())",'.write':allof(auth,pid+'===$p',clean),'$key':card}}

fragment={'rules':{'spark1':s}}
Path('database.records.fragment.json').write_text(json.dumps(fragment,indent=2)+'\n')
local=Path('tests/database.local.json')
fixture=json.loads(local.read_text())
local.write_text(json.dumps({'rules':{'.read':False,'.write':False,'kickbaseRooms268':fixture['rules']['kickbaseRooms268'],**fragment['rules']}},indent=2)+'\n')

prod=Path('database.rules.json')
existing=json.loads(prod.read_text())
existing['rules']['spark1']=s
prod.write_text(json.dumps(existing,indent=2)+'\n')
