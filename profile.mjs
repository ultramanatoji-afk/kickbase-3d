const metrics={wins:'勝利数',rate:'勝率',hits:'安打数',hr:'本塁打数',avg:'打率',rbi:'打点',so:'奪三振数',best:'最大連勝数'};
const sections=[
 ['対戦',{games:'試合',wins:'勝利',losses:'敗戦',rate:'勝率',streak:'連勝中',best:'最大連勝'}],
 ['攻撃',{innings:'攻撃回',runs:'得点',pa:'打席',ab:'打数',hits:'安打',doubles:'二塁打',hr:'本塁打',rbi:'打点',bb:'四球',k:'三振',avg:'打率',per:'得点 / 回'}],
 ['投球',{defense:'守備回',so:'奪三振',walks:'与四球',allowed:'失点',against:'被安打',homers:'被本塁打'}]
];
const format=(key,n=0)=>['rate','avg'].includes(key)?n.toFixed(3):key==='per'?n.toFixed(2):String(n);
const homeText=h=>h.tower==='none'?'居住歴なし':h.tower+'棟 '+h.floor+'階 '+h.room;
const marker='kb.registered.v1';
function remember(value){
 try{if(value)localStorage.setItem(marker,'1');else localStorage.removeItem(marker)}catch{}
}
function remembered(){try{return !!localStorage.getItem(marker)}catch{return false}}
const el=(tag,text)=>{const n=document.createElement(tag);n.textContent=text;return n};
export function mountProfile(auth){
 const dialog=document.createElement('dialog');
 dialog.id='records';
 dialog.innerHTML=`<header><strong>プレイヤー</strong><button type="button">閉じる</button></header>
 <section></section><p role="status"></p>`;
 document.body.append(dialog);
 const trigger=document.createElement('button');
 trigger.id='playerProfile';trigger.type='button';
 trigger.innerHTML='<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="7" r="4"/><path d="M3 22a9 9 0 0 1 18 0"/></svg><span>ゲスト</span>';
 document.querySelector('#titleScreen').append(trigger);
 const content=dialog.querySelector('section'),status=dialog.querySelector('p');
 let me,busy=false;
 async function api(q,fb,expected){
  fb??=await auth();
  const user=fb.auth.currentUser;
  if(!user||user.uid!==fb.uid||(expected&&expected!==user.uid))throw Error();
  const token=await user.getIdToken();
  const res=await fetch('https://asia-southeast1-kickbase-ds-tower.cloudfunctions.net/playerRecords',{
   method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+token},
   body:JSON.stringify(q),signal:AbortSignal.timeout(15000),cache:'no-store',redirect:'error',referrerPolicy:'no-referrer'
  });
  if(!res.ok)throw Error();
  return res.json();
 }
 async function refresh(){
  const fb=await auth();
  const data=await api({op:'me'},fb);
  me={...data,uid:fb.uid};
  trigger.lastChild.textContent=me.registered?me.name:'ゲスト';
  remember(me.registered);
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
   button('プレイヤー名の変更',()=>edit(true));
   button('通算成績',stats);
  }else button('プレイヤー登録',()=>edit(false));
  button('ランキング',()=>rank());
  button('アカウント引き継ぎ',transfer);
  if(me.registered)button('アカウント削除',async()=>{
   if(!confirm('登録情報・通算成績を削除します。元に戻せません。'))return;
   const fb=await auth();
   await api({op:'delete'},fb,me.uid);
   remember(false);trigger.lastChild.textContent='ゲスト';me=null;
   await fb.authSdk.signOut(fb.auth);dialog.close();
  });
  content.append(el('p','ブラウザデータを消すと匿名認証が失われます。機種変更や削除の前に引き継ぎコードを発行してください。'));
 }
 function edit(rename,readOnly=false){
  clear(rename?'名前の変更':'プレイヤー登録');
  const input=el('input','');input.placeholder='プレイヤー名（1〜16文字）';input.value=rename?me.name:'';
  input.setAttribute('aria-label','プレイヤー名');input.maxLength=32;
  content.append(input);
  const tower=el('select',''),floor=el('select',''),room=el('select',''),preview=el('p','');
  const address=()=>tower.value==='none'?{tower:'none'}:{tower:tower.value,floor:+floor.value,room:room.value};
  function update(){preview.textContent=homeText(address())}
  if(!rename){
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
   };tower.onchange();
   content.append(preview,el('p','名前と対戦成績はランキング・対戦履歴に表示します。居住情報は将来のイベント区分用に非公開で保存し、本人確認には使いません。'));
  }
  if(readOnly){
   content.append(el('p','サーバー未接続のため見本のみです。登録情報は送信・保存できません。'));
   input.disabled=true;
   button('戻る',unavailable);return;
  }
  button('保存',()=>{
   const name=input.value.trim().normalize('NFC');
   if(!name||[...name].length>16){status.textContent='名前は1〜16文字で入力してください。';return}
   return save(rename?{op:'rename',name}:{op:'register',name,home:address()});
  });back();
 }
 function stats(){
  clear('通算成績');
  for(const [heading,fields] of sections){
   const grid=el('div','');grid.className='recordsGrid';
   for(const [key,label] of Object.entries(fields)){
    const cell=el('span',label);cell.append(el('b',format(key,me.stats[key])));grid.append(cell);
   }
   content.append(el('h3',heading),grid);
  }
  content.append(el('h3','対戦相手別'));
  for(const s of me.rivals)content.append(el('p',s.name+'　'+s.games+'試合 '+s.wins+'勝 '+s.losses+'敗　勝率 '+format('rate',s.wins/s.games)));
  back();
 }
 async function rank(metric='wins',page=0){
  const result=await api({op:'ranking',metric,page});
  clear('ランキング');
  const select=el('select','');select.setAttribute('aria-label','ランキング項目');
  for(const [key,label] of Object.entries(metrics))select.add(new Option(label,key));
  select.value=metric;select.onchange=()=>action(()=>rank(select.value));
  content.append(select,el('p','勝率は5試合以上、打率は20打数以上。同率は同順位。'),el('strong','自分の順位　'+(result.mine?result.mine+'位':'対象外')));
  const table=el('table','');
  for(const cells of [['順位','名前','試合',metrics[metric]],...result.rows.map(r=>[r.rank,r.name+(r.self?'（自分）':''),r.games,format(metric,r.value)])]){
   const tr=table.insertRow();for(const value of cells)tr.insertCell().textContent=value;
  }
  content.append(table);
  if(page)button('前の20件',()=>rank(metric,page-1));
  if(result.more)button('次の20件',()=>rank(metric,page+1));
  back();
 }
 function transfer(){
  clear('アカウント引き継ぎ');
  if(me.registered){
   content.append(el('p','新端末のゲスト画面で入力してください。15分間、1回限り有効です。再発行すると前のコードは使えません。第三者には見せないでください。'));
   const output=el('code','');content.append(output);
   button('コードを発行',async()=>{
    output.textContent=(await api({op:'issue'},null,me.uid)).code;
   });
  }else{
   const input=el('input','');input.placeholder='引き継ぎコード';input.autocomplete='off';input.spellcheck=false;
   content.append(input);
   button('引き継ぐ',()=>save({op:'redeem',code:input.value.trim()}));
  }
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
 trigger.onclick=()=>{
  if(busy)return;
  dialog.showModal();clear('プロフィール');
  action(openProfile);
 };
 if(remembered())refresh().catch(()=>{});
 return {
  join(s,side){
   if(!s?.fb||!remembered())return;
   s.entry=api({op:'join',room:s.room,side},s.fb).then(r=>r.eligible).catch(()=>{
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
     if(note.isConnected)note.textContent=({saved:'通算成績に反映しました',waiting:'相手の結果待ち',conflict:'結果不一致のため集計対象外'})[status];
     if(status!=='waiting')return;
    }catch{if(i===2&&note.isConnected)note.textContent='成績の保存を確認できませんでした'}
    await new Promise(resolve=>setTimeout(resolve,1500*(i+1)));
   }
  }
 };
}
