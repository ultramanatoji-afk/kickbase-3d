import {metrics,limits,storeFor,displayStats} from './spark.mjs';
const sections=[
 ['対戦',{games:'試合',wins:'勝利',losses:'敗戦',rate:'勝率',streak:'連勝中',best:'最大連勝'}],
 ['攻撃',{innings:'攻撃回',runs:'得点',pa:'打席',ab:'打数',hits:'安打',doubles:'二塁打',hr:'本塁打',rbi:'打点',bb:'四球',k:'三振',avg:'打率',per:'得点 / 回'}],
 ['投球',{defense:'守備回',so:'奪三振',walks:'与四球',allowed:'失点',against:'被安打',homers:'被本塁打'}]
];
const format=(key,n=0)=>['rate','avg'].includes(key)?n.toFixed(3):key==='per'?n.toFixed(2):String(n);
const homeText=h=>h.tower==='none'?'居住歴なし':h.tower+'棟 '+h.floor+'階 '+h.room;

function remember(marker,value){
 try{if(value)localStorage.setItem(marker,'1');else localStorage.removeItem(marker)}catch{}
}
function remembered(marker){try{return !!localStorage.getItem(marker)}catch{return false}}
const el=(tag,text)=>{const n=document.createElement(tag);n.textContent=text;return n};
export function mountProfile(auth,trigger,marker){
 const dialog=document.createElement('dialog');
 dialog.id='records';
 dialog.innerHTML=`<header><strong>プレイヤー</strong><button type="button">閉じる</button></header>
 <section></section><p role="status"></p>`;
 document.body.append(dialog);
 const styles=document.createElement('style');
 styles.textContent=`#records{box-sizing:border-box;position:fixed;width:min(460px,94vw);max-height:92dvh;margin:auto;padding:0 18px 14px;color:#f4f5f7;background:#15191e;border:1px solid #495462;border-radius:18px;overflow:auto;overscroll-behavior:contain;touch-action:pan-y;text-align:left;font:15px/1.5 sans-serif;color-scheme:dark}
#records::backdrop{background:#000b}
#records header{position:sticky;top:0;display:flex;justify-content:space-between;align-items:center;height:auto;background:#15191e;padding:12px 0;z-index:1}
#records strong,#records h3{color:#f5c662;overflow-wrap:anywhere;margin:8px 0}
#records button,#records input,#records select{display:block;box-sizing:border-box;width:100%;height:40px;padding:6px 10px;margin:6px 0;border-radius:9px;background:#273443;color:white;border:1px solid #475c74;font:16px sans-serif;touch-action:manipulation}
#records header button{width:auto;height:34px;margin:0;font-size:14px}
#records [hidden]{display:none!important}
#records p{font-size:13px;line-height:1.6;color:#cbd5df;overflow-wrap:anywhere}
#records .editActions{display:flex;gap:10px}#records .editActions button:last-child{background:#efbf58;color:#121619;font-weight:700}
#records table{width:100%;font-size:14px;table-layout:auto}
#records td{padding:6px 3px;overflow-wrap:anywhere;white-space:normal}
#records label{display:flex;align-items:center;gap:8px;font-size:14px}
#records input[type=checkbox]{width:20px;height:20px;flex:none;accent-color:#efbf58}
#records .housing{display:flex;gap:6px}
#records .housing select{flex:1;min-width:0}
@media(max-height:450px){#records p{margin:4px 0}#records header{padding:4px 0}#records input,#records select,#records button{margin:3px 0;height:36px}}
#records .recordsGrid{display:grid;grid-template-columns:repeat(3,1fr);gap:5px}
#records .recordsGrid span{background:#202831;border-radius:8px;padding:7px;color:#bccbd9;font-size:13px}
#records b{display:block;color:white;font-size:17px}
`;
 document.head.append(styles);
 const content=dialog.querySelector('section'),status=dialog.querySelector('p');
 let me,busy=false;
 async function api(q,fb,expected){
  fb??=await auth();
  const user=fb.auth.currentUser;
  if(!user||user.uid!==fb.uid||(expected&&expected!==user.uid))throw Error();
  let timeout;
  try{
   return await Promise.race([storeFor(fb)(q),new Promise((_,reject)=>{
    timeout=setTimeout(()=>reject(Error('timeout')),q.op==='finish'?30000:15000);
   })]);
  }finally{clearTimeout(timeout)}
 }
 async function refresh(){
  const fb=await auth();
  const data=await api({op:'me'},fb);
  me={...data,uid:fb.uid};
  trigger.lastChild.textContent=me.registered?me.name:'ゲスト';
  remember(marker,me.registered);
 }
 async function action(fn){
  if(busy)return;
  busy=true;content.inert=true;status.textContent='接続中…';
  try{await fn();if(status.textContent==='接続中…')status.textContent=''}
  catch{status.textContent='処理できません。接続・入力内容・有効期限を確認し、時間をおいて再試行してください。'}
  finally{busy=false;content.inert=false}
 }
 const button=(text,fn,parent=content)=>{
  const b=el('button',text);b.type='button';b.onclick=()=>action(fn);parent.append(b);return b;
 };
 function clear(title){
  dialog.querySelector('strong').textContent=title;
  content.replaceChildren();status.textContent='';dialog.scrollTop=0;
 }
 const back=()=>button('戻る',home);
 async function save(q){
  await api(q,null,me.uid);
  await refresh();home();
 }
 function home(){
  clear('プロフィール');
  if(me.registered){
   content.append(el('h3',me.name),el('p',homeText(me.home)+' ・ 非公開'));
   button('登録情報の変更',()=>edit(true));
   button('通算成績',stats);
  }else button('プレイヤー登録',()=>edit(false));
  button('ランキング',()=>rank());

  if(me.registered)button('アカウント削除',async()=>{
   if(!confirm('登録情報・通算成績を削除します。元に戻せません。'))return;
   const fb=await auth();
   await api({op:'delete'},fb,me.uid);
   remember(marker,false);trigger.lastChild.textContent='ゲスト';me=null;
   dialog.close();
  });
  content.append(el('p','ブラウザデータを消すと匿名認証が失われます。機種変更後やデータ削除後は復旧できません。'));
 }
 function edit(rename,readOnly=false){
  clear(rename?'登録情報の変更':'プレイヤー登録');
  const input=el('input','');input.placeholder='プレイヤー名（1〜16文字）';input.value=rename?me.name:'';
  input.setAttribute('aria-label','プレイヤー名');input.maxLength=32;
  content.append(input);
  const tower=el('select',''),floor=el('select',''),room=el('select',''),preview=el('p','');
  const address=()=>tower.value==='none'?{tower:'none'}:{tower:tower.value,floor:+floor.value,room:room.value};
  function update(){preview.textContent=homeText(address())}
  const listed=el('input','');listed.type='checkbox';listed.checked=rename?me.listed:true;
  {
   content.append(el('p','当時の居住情報（自己申告）'));
   const fields=el('div','');fields.className='housing';content.append(fields);
   tower.add(new Option('居住歴なし','none'));for(const t of ['A','B'])tower.add(new Option(t+'棟',t));
   for(const [s,label] of [[tower,'棟'],[floor,'階数'],[room,'部屋タイプ']]){
    s.setAttribute('aria-label',label);fields.append(s);s.onchange=update;
   }
   tower.onchange=()=>{
    const t=tower.value;
    floor.hidden=room.hidden=t==='none';floor.replaceChildren();room.replaceChildren();
    if(t!=='none'){
     for(let n=8;n<=(t==='A'?38:27);n++)floor.add(new Option(n+'階',n));
     for(let n=1;n<=3;n++)room.add(new Option(t+n,t+n));
    }
    update();
   };
   if(rename)tower.value=me.home.tower;
   tower.onchange();
   if(rename&&tower.value!=='none'){floor.value=me.home.floor;room.value=me.home.room;update()}
   const label=el('label','非公式ランキングに名前と成績を掲載する');
   label.prepend(listed);
   content.append(preview,label,el('p','名前は相手にも表示。居住情報はイベント用に非公開で保存します。'),el('p','匿名認証のため、機種変更やブラウザデータ削除後は復旧できません。'));
  }
  if(readOnly){
   content.append(el('p','サーバー未接続のため見本のみです。登録情報は送信・保存できません。'));
   input.disabled=listed.disabled=true;
   button('戻る',unavailable);return;
  }
  const actions=el('div','');actions.className='editActions';content.append(actions);
  button('戻る',home,actions);
  button('保存',()=>{
   const name=input.value.trim().normalize('NFC');
   if(!name||[...name].length>16){status.textContent='名前は1〜16文字で入力してください。';return}
   return save({op:rename?'edit':'register',name,home:address(),listed:listed.checked});
  },actions);
 }
 async function stats(){
  const data=await api({op:'details'},null,me.uid);
  renderStats(data,'all');
 }
 function renderStats(data,mode){
  clear('通算成績');
  const select=el('select','');select.setAttribute('aria-label','規定回数');
  for(const k of ['all','3','5','7'])select.add(new Option(k==='all'?'全試合':k+'回制',k));
  select.value=mode;select.onchange=()=>renderStats(data,select.value);content.append(select);
  const values=mode==='all'?data.stats:displayStats(data.modes[mode]||{});
  if(data.stats.at)content.append(el('p','最終対戦　'+new Date(data.stats.at).toLocaleString('ja-JP')));
  for(const [heading,fields] of sections){
   const grid=el('div','');grid.className='recordsGrid';
   for(const [key,label] of Object.entries(fields)){
    const cell=el('span',label);cell.append(el('b',format(key,values[key])));grid.append(cell);
   }
   content.append(el('h3',heading),grid);
  }
  if(mode!=='all'){back();return}
  content.append(el('h3','対戦相手別'));
  function appendRivals(page){
   for(const s of page.rivals)content.append(el('p',s.name+'　'+s.games+'試合 '+s.wins+'勝 '+s.losses+'敗　勝率 '+format('rate',s.wins/s.games)));
   if(page.next){
    const next=button('さらに表示',async()=>{
     const batch=await api({op:'opponents',cursor:page.next},null,me.uid);
     next.remove();appendRivals(batch);
    });
   }
  }
  back();appendRivals(data);
 }
 async function rank(metric='wins',page=0){
  const result=await api({op:'ranking',metric,page});
  clear('非公式ランキング');
  const select=el('select','');select.setAttribute('aria-label','ランキング項目');
  for(const [key,label] of Object.entries(metrics))select.add(new Option(label,key));
  select.value=metric;select.onchange=()=>action(()=>rank(select.value));
  content.append(select,el('p','勝率は'+limits.rate+'試合以上、打率は'+limits.avg+'打数以上。同率は同順位。'),el('strong','自分の順位　'+(result.mine?result.mine+'位':'対象外')));
  const table=el('table','');
  for(const cells of [['順位','名前','試合',metrics[metric]],...result.rows.map(r=>[r.rank,r.name+(r.self?'（自分）':''),r.games,format(metric,r.value)])]){
   const tr=table.insertRow();for(const value of cells)tr.insertCell().textContent=value;
  }
  content.append(table);
  if(page)button('前の20件',()=>rank(metric,page-1));
  if(result.more)button('次の20件',()=>rank(metric,page+1));
  back();
 }
 dialog.querySelector('button').onclick=()=>dialog.close();
 dialog.onclose=()=>content.replaceChildren();
 function unavailable(){
  clear('プロフィール');
  content.append(el('p','登録サービスに接続できません。ゲストでもすべての対戦を利用できます。'));
  button('再試行',openProfile);
  button('登録画面の見本',()=>edit(false,true));
 }
 async function openProfile(){
  try{await refresh();home()}catch{unavailable()}
 }
 function open(){
  if(busy)return;
  dialog.showModal();clear('プロフィール');
  action(openProfile);
 };
 if(remembered(marker))refresh().catch(()=>{});
 return {
  open,registered:()=>remembered(marker),
  join(s,side){
   if(!s?.fb||!remembered(marker))return;
   s.entry=api({op:'join',room:s.room,role:s.role,side},s.fb).then(r=>r.eligible).catch(()=>{
    s.entryFailed=true;return false;
   });
  },
  async finish(s,result){
   const note=document.querySelector('#recordNote');
   if(!s?.entry||!await s.entry){
    if(s?.entryFailed&&note?.isConnected)note.textContent='登録を確認できず、通算成績に反映されませんでした';
    return;
   }
   if(!note)return;
   for(let i=0;i<3;i++){
    try{
     const {status}=await api({op:'finish',room:s.room,result},s.fb);
     if(note.isConnected)note.textContent=({saved:'通算成績に反映しました',excluded:'集計対象外',waiting:'相手の結果待ち',conflict:'結果不一致のため集計対象外'})[status];
     return;
    }catch{if(i===2&&note.isConnected)note.textContent='成績の保存を確認できませんでした'}
    await new Promise(resolve=>setTimeout(resolve,1500*(i+1)));
   }
  }
 };
}
