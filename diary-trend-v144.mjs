// Coach or self-only athlete read-only presentation. Existing RLS and health sharing RPC
// are authoritative; no direct health columns, localStorage, or other athlete rows.
const DAY=86400000, ID=/^[a-zA-Z0-9-]{1,80}$/;
const iso=d=>d.toISOString().slice(0,10);
const date=d=>new Date(d+'T00:00:00Z');
const validDay=d=>typeof d==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(d)&&Number.isFinite(date(d).getTime())&&iso(date(d))===d;
const shift=(d,n)=>iso(new Date(date(d).getTime()+n*DAY));
const num=(v,max=Infinity)=>((typeof v==='number'||typeof v==='string'&&v.trim())&&Number.isFinite(Number(v))&&Number(v)>=0&&Number(v)<=max)?Number(v):null;
const avg=xs=>xs.length?xs.reduce((a,b)=>a+b,0)/xs.length:null;
const fmt=(v,dp=3)=>new Intl.NumberFormat('ja-JP',{maximumFractionDigits:dp}).format(v);
export function trendPeriod143(today,kind='week',offset=0){
 if(!validDay(today)||!['week','month'].includes(kind)||!Number.isInteger(offset)||offset>0||offset<-(kind==='week'?104:24))throw Error('Invalid period');
 let start,last;
 if(kind==='week'){const d=date(today),monday=shift(today,-((d.getUTCDay()+6)%7));start=shift(monday,offset*7);last=shift(start,6);}
 else{const d=date(today);start=iso(new Date(Date.UTC(d.getUTCFullYear(),d.getUTCMonth()+offset,1)));last=iso(new Date(Date.UTC(d.getUTCFullYear(),d.getUTCMonth()+offset+1,0)));}
 const end=last<today?last:today;
 return {start,end,days:Array.from({length:Math.round((date(end)-date(start))/DAY)+1},(_,i)=>shift(start,i))};
}
export function aggregateTrend143(period,logs,health){
 if(!Array.isArray(logs)||health!==null&&!Array.isArray(health))throw Error('Invalid trend data');
 const map=new Map(period.days.map(d=>[d,{date:d,count:0,distance:null,distanceCount:0,fatigue:null,fatigueCount:0}]));
 const ids=new Map(),fatigueById=new Map();
 for(const row of logs){
  if(!row||typeof row.id!=='string'||!ID.test(row.id)||ids.has(row.id)||!map.has(row.log_date))throw Error('Invalid log scope');
  ids.set(row.id,row.log_date);const d=map.get(row.log_date);d.count++;
  const n=num(row.distance_km,1000000);if(n!==null){d.distance=(d.distance??0)+n;d.distanceCount++;}
 }
 for(const h of health??[]){
  if(!h||h.field!=='diary_fatigue'||!ids.has(h.id)||h.day!==ids.get(h.id))continue;
  if(fatigueById.has(h.id))throw Error('Ambiguous shared fatigue');
  const n=num(h.numeric_value,10);if(n!==null)fatigueById.set(h.id,n);
 }
 const fatigueDays=new Map();
 for(const [id,n] of fatigueById){const d=ids.get(id);if(!fatigueDays.has(d))fatigueDays.set(d,[]);fatigueDays.get(d).push(n);}
 const days=[...map.values()];for(const d of days){const values=fatigueDays.get(d.date)??[];d.fatigue=avg(values);d.fatigueCount=values.length;}
 const distanceDays=days.filter(x=>x.distance!==null),fatigueValues=days.flatMap(x=>x.fatigue===null?[]:[x.fatigue]);
 return {days,distance:distanceDays.length?distanceDays.reduce((v,x)=>v+x.distance,0):null,loggedDays:days.filter(x=>x.count>0).length,count:logs.length,distanceCount:days.reduce((v,x)=>v+x.distanceCount,0),fatigue:avg(fatigueValues),fatigueDays:fatigueValues.length,fatigueUnavailable:health===null};
}
export function mountDiaryTrend144(root,{request,team,athlete,user,today,current,role}){
 if(!['coach','athlete'].includes(role))throw Error('Unsupported role');
 const own=role==='athlete';
 const doc=root.ownerDocument,el=(tag,text)=>{const n=doc.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
 const b=(text,on)=>{const n=el('button',text);n.type='button';n.onclick=on;return n;};
 let kind='week',offset=0,seq=0,controller=null,disposed=false;
 const h=el('h4',own?'走行距離・疲労度':'練習の振り返り'),guide=el('p',own?'自分の保存済み日誌を集計します。疲労度は1日内の平均、未記入は0に含めません。':'保存済みの日誌から集計します。疲労度は共有された記録のみ（1日内は平均）。未記入は0に含めません。');
 const kindRow=el('div'),periodRow=el('div'),content=el('div'),periodLabel=el('p'),status=el('p');
 kindRow.className='trend143-kind';periodRow.className='trend143-period';periodLabel.className='trend143-date';status.setAttribute('role','status');
 const week=b('週間',()=>switchKind('week')),month=b('月間',()=>switchKind('month'));
 const prev=b('‹',()=>{if(offset>-(kind==='week'?104:24)){offset--;void load();}}),next=b('›',()=>{if(offset<0){offset++;void load();}});
 prev.setAttribute('aria-label','前の期間');next.setAttribute('aria-label','次の期間');
 const now=b('今週へ',()=>{offset=0;void load();}),reload=b('集計を更新',()=>void load());
 kindRow.append(week,month);periodRow.append(prev,periodLabel,next);const actions=el('div');actions.className='trend143-actions';actions.append(now,reload);
 root.classList.add('trend143');root.replaceChildren(h,guide,kindRow,periodRow,actions,status,content);
 const active=()=>!disposed&&root.isConnected&&current();
 const sync=()=>{week.setAttribute('aria-pressed',String(kind==='week'));month.setAttribute('aria-pressed',String(kind==='month'));prev.disabled=offset<=-(kind==='week'?104:24);next.disabled=offset>=0;now.textContent=kind==='week'?'今週へ':'今月へ';now.disabled=offset===0;};
 const report=(text)=>{content.replaceChildren();status.textContent=text;};
 function stop(){++seq;controller?.abort();controller=null;report('集計を再取得してください。');}
 function switchKind(k){if(kind===k)return;kind=k;offset=0;void load();}
 const scopeParams={team_id:'eq.'+team,athlete_id:'eq.'+athlete};
 const call=(path,q,signal)=>request('/rest/v1/'+path+'?'+new URLSearchParams(q),{signal});
 async function verify(signal,alive){
  const [roles,athletes]=await Promise.all([call('team_members',{team_id:'eq.'+team,user_id:'eq.'+user,role:'eq.'+role,select:'team_id,role',limit:'2'},signal),call('athletes',{team_id:'eq.'+team,id:'eq.'+athlete,status:'eq.active',select:own?'id,status,user_id':'id,status',...(own?{user_id:'eq.'+user}:{}),limit:'2'},signal)]);
  if(!alive())throw Error('Inactive');
  if(!Array.isArray(roles)||roles.length!==1||roles[0].team_id!==team||roles[0].role!==role||!Array.isArray(athletes)||athletes.length!==1||athletes[0].id!==athlete||athletes[0].status!=='active'||own&&athletes[0].user_id!==user)throw Error('Scope no longer available');
 }
 async function readLogs(p,signal,alive){
  const result=[],ids=new Set();let previous=null;
  for(let offset=0;offset<1000;offset+=200){
   const page=await call('training_logs',{...scopeParams,select:'id,team_id,athlete_id,log_date,distance_km',and:'(log_date.gte.'+p.start+',log_date.lte.'+p.end+')',order:'log_date.asc,id.asc',limit:'200',offset:String(offset)},signal);
   if(!alive())throw Error('Inactive');
   if(!Array.isArray(page)||page.length>200)throw Error('Invalid response');
   for(const row of page){
    const key=row?.log_date+'|'+row?.id;
    if(!row||row.team_id!==team||row.athlete_id!==athlete||!validDay(row.log_date)||row.log_date<p.start||row.log_date>p.end||typeof row.id!=='string'||!ID.test(row.id)||ids.has(row.id)||previous!==null&&key<=previous)throw Error('Log scope mismatch');
    ids.add(row.id);previous=key;result.push(row);
   }
   if(page.length<200)return result;
  }
  // Do not present incomplete sums; cap bounded request size.
  throw Error('Too many records');
 }
 function render(a,p){
  const cards=el('div');cards.className='trend143-cards';
  for(const [name,value,sub] of [
   ['走行距離',a.distance===null?'未記入':fmt(a.distance)+' km','距離入力 '+a.distanceCount+'／'+a.count+'件'],
   ['記録日数',a.loggedDays+'日','期間 '+p.days.length+'日'],
   ['練習前疲労度',a.fatigue===null?'—':fmt(a.fatigue,1)+' /10',a.fatigueUnavailable?'取得できません':a.fatigueDays?(own?'平均・入力済み ':'平均・共有された ')+a.fatigueDays+'日':own?'入力された記録なし':'共有された記録なし']
  ]){const card=el('div');card.append(el('small',name),el('strong',value),el('small',sub));cards.append(card);}
  content.append(cards);
  if(!a.count){content.append(el('p','この期間の日誌はありません。'));return;}
  if(a.fatigueUnavailable)content.append(el('p','疲労度は取得できませんでした。集計を更新してください。'));
  const grid=el('div');grid.className='trend143-grid';grid.setAttribute('role','table');grid.setAttribute('aria-label','日別の走行距離と練習前疲労度');
  const header=el('div');header.className='trend143-row trend143-head';header.setAttribute('role','row');
  for(const v of ['日付','走行距離','練習前疲労度']){const cell=el('span',v);cell.setAttribute('role','columnheader');header.append(cell);}grid.append(header);
  const scroll=el('div');scroll.className='trend143-scroll';scroll.setAttribute('role','rowgroup');grid.append(scroll);
  const max=Math.max(1,...a.days.map(x=>x.distance??0)),wd=['日','月','火','水','木','金','土'];
  function cell(v,max,unit,dp,known){
   const wrap=el('div');wrap.setAttribute('role','cell');wrap.className='trend143-cell';
   wrap.append(el('span',known?fmt(v,dp)+unit:'—'));
   if(known){const track=el('div'),bar=el('i');track.className='trend143-track';bar.style.width=Math.min(100,v/max*100)+'%';track.setAttribute('aria-hidden','true');track.append(bar);wrap.append(track);}
   return wrap;
  }
  for(const d of a.days){const row=el('div');row.className='trend143-row';row.setAttribute('role','row');row.dataset.trendDay=d.date;if(d.date===today)row.classList.add('trend143-today');const when=el('span',d.date.slice(5).replace('-','/')+' '+wd[date(d.date).getUTCDay()]);when.setAttribute('role','cell');const dist=cell(d.distance,max,' km',3,d.distance!==null),fat=cell(d.fatigue,10,'/10',1,d.fatigue!==null);fat.classList.add('trend143-fatigue');
   if(d.distanceCount>0&&d.distanceCount<d.count)dist.append(el('small','一部記入'));
   row.append(when,dist,fat);scroll.append(row);
  }
  content.append(grid);
 }
 async function load(){
  if(!active())return;
  ++seq;controller?.abort();const turn=seq,fetcher=new AbortController();controller=fetcher;
  const alive=()=>active()&&turn===seq&&!fetcher.signal.aborted;
  const p=trendPeriod143(today,kind,offset);periodLabel.textContent=p.start.slice(5).replace('-','/')+'〜'+p.end.slice(5).replace('-','/');sync();report('集計中…');
  try{
   await verify(fetcher.signal,alive);
   const logs=await readLogs(p,fetcher.signal,alive);
   let health=[];
   if(logs.length){
    try{health=await request('/rest/v1/rpc/read_health_040',{method:'POST',body:JSON.stringify({t:team,a:athlete,from_date:p.start,through_date:p.end,requested:['diary_fatigue']}),signal:fetcher.signal});if(!Array.isArray(health)||health.length>2000)health=null;}
    catch{health=null;}
   }
   if(!alive())return;
   await verify(fetcher.signal,alive);if(!alive())return;
   let result;try{result=aggregateTrend143(p,logs,health);}catch{result=aggregateTrend143(p,logs,null);}
   if(alive()){status.textContent='記録済みの内容';content.replaceChildren();render(result,p);}
  }catch{if(alive())report(own?'集計を取得できませんでした。所属・通信を確認し、更新してください。':'集計を取得できませんでした。選手の所属・通信を確認し、更新してください。');}
  finally{if(turn===seq)controller=null;}
 }
 sync();void load();
 return {reload:load,pause:stop,dispose(){disposed=true;stop();root.replaceChildren();}};
}
