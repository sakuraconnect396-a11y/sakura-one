// Read-only UI candidate. Call dispose() before changing the authenticated user or exiting.
const uuid=/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;
const day=/^\d{4}-\d\d-\d\d$/;
const statuses={graduated:'卒業',withdrawn:'退会'};
const kinds={diary:'練習日誌',competition:'競技記録',pb:'自己ベスト候補'};
const units={seconds:'秒',meters:'m',points:'点'};
const isId=x=>typeof x==='string'&&uuid.test(x);
const isDay=x=>typeof x==='string'&&day.test(x);
const numeric=x=>typeof x==='number'&&Number.isFinite(x);
const invalid=()=>new Error('Invalid archive page');
function node(tag,text){const el=document.createElement(tag);if(text!==undefined)el.textContent=text;return el;}
function button(text,action){const el=node('button',text);el.type='button';el.onclick=action;return el;}

const csvHeaders={
 diary:['日付','練習内容','距離（km）','時間（分）'],
 competition:['日付','種目','大会・記録会','記録値','単位','公式・参考','風（m/s）'],
};
const maxExportRows=500,maxExportBytes=2*1024*1024;
function csvLine(fields){
 return fields.map(value=>{
  if(numeric(value))return String(value);
  const raw=typeof value==='string'?value:'';
  // Quoting alone does not stop a spreadsheet from interpreting text as a formula.
  const check=raw.normalize('NFKC').replace(/^[\s\p{Cc}\p{Cf}]+/u,'');
  const text=/^[=+@-]/.test(check)||/^[\t\r\n]/.test(raw)?"'"+raw:raw;
  return '"'+text.replace(/"/g,'""')+'"';
 }).join(',')+'\r\n';
}
const finiteOrBlank=value=>numeric(value)?value:'';

function formatMark(value,unit){
 if(unit!=='seconds'||value<60||value>1000000)return value+' '+units[unit];
 const total=Math.round(value*1000),minutes=Math.floor(total/60000);
 const seconds=String(Math.floor(total/1000)%60).padStart(2,'0');
 const fraction=String(total%1000).padStart(3,'0').replace(/0+$/,'').padEnd(2,'0');
 const hours=Math.floor(minutes/60);
 return (hours?hours+':'+String(minutes%60).padStart(2,'0'):minutes)+':'+seconds+'.'+fraction;
}

export function archivePage(data,kind,before){
 const profiles=kind==='profiles';
 if(!profiles&&!Object.hasOwn(kinds,kind))throw invalid();
 if(!Array.isArray(data)||data.length>51)throw invalid();
 let last=before;
 const rows=data.map(row=>{
  if(!row||typeof row!=='object')throw invalid();
  const key=profiles?row.athlete_id:row.id,date=profiles?null:row.record_date;
  if(!isId(key)||!profiles&&!isDay(date))throw invalid();
  if(last&&(date>last.date||date===last.date&&key>=last.id))throw invalid();
  last={id:key,date};
  if(profiles){
   if(!isId(row.team_id)||typeof row.team_name!=='string'||!Object.hasOwn(statuses,row.status))throw invalid();
   return {key,team:row.team_id,name:row.team_name,status:row.status};
  }
  if(kind==='diary'){
   return {key,date,csv:[date,typeof row.detail==='string'?row.detail:'',finiteOrBlank(row.distance_km),finiteOrBlank(row.duration_minutes)],
    title:typeof row.detail==='string'&&row.detail.trim()?row.detail:'内容の記載なし',
    detail:[numeric(row.distance_km)?row.distance_km+' km':'',
     numeric(row.duration_minutes)?row.duration_minutes+'分':''].filter(Boolean).join(' ／ ')};
  }
  if(typeof row.event!=='string'||typeof row.competition_name!=='string'||!numeric(row.result_value)||
   !Object.hasOwn(units,row.result_unit))throw invalid();
  return {key,date,csv:[date,row.event,row.competition_name,row.result_value,units[row.result_unit],row.official===true?'公式':'参考',finiteOrBlank(row.wind)],
   title:[row.event,row.competition_name].filter(Boolean).join(' ／ '),
   detail:[formatMark(row.result_value,row.result_unit),row.official===true?'公式':'参考',
    numeric(row.wind)?'風 '+row.wind+' m/s':''].filter(Boolean).join(' ／ ')};
 });
 const end=rows[49];
 return {rows:rows.slice(0,50),next:rows.length===51?{id:end.key,date:profiles?null:end.date}:null};
}

export function mountFormerAthleteArchive(panel,{request,getSession}){
 const session=getSession();
 let closed=false,serial=0,active,preparing,archiveURL,view={kind:'profiles',profile:null},pointers=[null],number=0;
 function cancelExport(){
  preparing?.abort();preparing=undefined;
  if(archiveURL){URL.revokeObjectURL(archiveURL);archiveURL=undefined;}
 }
 function clear(){active?.abort();cancelExport();panel.replaceChildren();}
 function dispose(){if(closed)return;closed=true;serial++;clear();window.removeEventListener('pagehide',dispose);}
 window.addEventListener('pagehide',dispose);
 const scope=()=>session&&getSession()===session;
 function navigate(kind,profile=null){view={kind,profile};pointers=[null];number=0;return load();}
 function base(){
  const heading=node('h3','自分の過去の記録');
  panel.replaceChildren(heading,node('p','卒業・退会したチームごとに、本人だけが読める記録です。'));
  if(view.profile){
   panel.append(button('チーム一覧へ戻る',()=>navigate('profiles')),
    node('p',view.profile.name+' ／ '+statuses[view.profile.status]));
   const row=node('div');row.className='row';
   for(const kind of Object.keys(kinds)){
    const tab=button(kinds[kind],()=>navigate(kind,view.profile));
    tab.setAttribute('aria-pressed',String(view.kind===kind));row.append(tab);
   }
   panel.append(row);
   if(view.kind==='pb')panel.append(node('p','承認済みの公式記録から、種目ごとの候補を表示します。参考記録と追い風2.0 m/s超は対象外です。'));
  }
 }
 function fetchPage(kind,profile,before,signal){
  return request('/rest/v1/rpc/former_athlete_archive_v1',{method:'POST',signal,
   body:JSON.stringify({p_kind:kind,p_team:profile?.team??null,p_athlete:profile?.key??null,
    p_before_date:before?.date??null,p_before_id:before?.id??null})});
 }
 function showDenied(){
  cancelExport();view={kind:'profiles',profile:null};pointers=[null];number=0;
  base();
  const denied=node('p','この記録は現在表示できません。');denied.setAttribute('role','status');
  panel.append(denied,button('チーム一覧を読み込む',load));
 }
 function attachExport(kind,profile,generation){
  const area=node('div'),status=node('p');
  status.setAttribute('role','status');
  const prepare=button(kinds[kind]+'のCSVを準備',async()=>{
   if(closed||generation!==serial)return;
   if(!scope()){dispose();return;}
   cancelExport();const controller=new AbortController();preparing=controller;
   const current=()=>!controller.signal.aborted&&!closed&&generation===serial&&preparing===controller;
   prepare.disabled=true;result.replaceChildren();status.textContent='CSVを準備中…';
   try{
    const encoder=new TextEncoder(),parts=['\uFEFF',csvLine(csvHeaders[kind])];
    let size=3+encoder.encode(parts[1]).length,total=0,before=null;
    do{
     const data=await fetchPage(kind,profile,before,controller.signal);
     if(!current())return;
     if(!scope()){dispose();return;}
     const {rows,next}=archivePage(data,kind,before);
     if(!rows.length)throw invalid();
     total+=rows.length;
     if(total>maxExportRows||total===maxExportRows&&next)throw new RangeError();
     for(const row of rows){
      const line=csvLine(row.csv);size+=encoder.encode(line).length;
      if(size>maxExportBytes)throw new RangeError();
      parts.push(line);
     }
     before=next;
    }while(before);
    archiveURL=URL.createObjectURL(new Blob(parts,{type:'text/csv;charset=utf-8'}));
    const link=node('a','CSVを端末に保存');
    link.href=archiveURL;link.download=kind==='diary'?'sakura-one-diary.csv':'sakura-one-competition.csv';
    link.onclick=event=>{
     if(closed||generation!==serial||!scope()||!archiveURL||link.href!==archiveURL)event.preventDefault();
    };
    result.append(link);status.textContent=total+'件のCSVを準備しました。';
   }catch(error){
    if(!current())return;
    if(!scope()){dispose();return;}
    if(error?.code==='42501'||error?.isAccessError){showDenied();return;}
    status.textContent=error instanceof RangeError
     ?'500件または2 MBの上限を超えたため、CSVを作成できません。'
     :'CSVを作成できませんでした。記録を開き直してお試しください。';
   }finally{
    if(current()){preparing=undefined;prepare.disabled=false;}
   }
  });
  const result=node('p');
  area.append(prepare,status,result,node('p','このチームで表示できる'+kinds[kind]+'の全ページが対象です（最大500件、2 MB）。保存したファイルは端末に残ります。共有端末ではご注意ください。'));
  panel.append(area);
 }
 async function load(){
  if(closed)return;
  if(!scope()){dispose();return;}
  active?.abort();cancelExport();const controller=new AbortController();active=controller;
  const generation=++serial,{kind,profile}=view,before=pointers[number];
  base();const message=node('p','読み込み中…');message.setAttribute('role','status');panel.append(message);
  try{
   const data=await fetchPage(kind,profile,before,controller.signal);
   if(closed||generation!==serial)return;
   if(!scope()){dispose();return;}
   const {rows,next}=archivePage(data,kind,before);
   message.textContent=rows.length?(number+1)+'ページ目':profile?'表示できる記録はありません。':'表示できる過去の所属はありません。';
   if(kind==='profiles'){
    for(const row of rows)panel.append(button(row.name+'（'+statuses[row.status]+'）',()=>navigate('diary',row)));
   }else for(const row of rows){
    const item=node('article');item.append(node('h4',row.title),node('p',row.date));
    if(row.detail)item.append(node('p',row.detail));
    panel.append(item);
   }
   const pager=node('div');pager.className='row';
   if(number>0)pager.append(button('前のページ',()=>{number--;load();}));
   if(next)pager.append(button('次のページ',()=>{pointers[number+1]=next;number++;load();}));
   if(pager.childElementCount)panel.append(pager);
   if(profile&&rows.length&&Object.hasOwn(csvHeaders,kind))attachExport(kind,profile,generation);
  }catch(error){
   if(closed||generation!==serial)return;
   if(!scope()){dispose();return;}
   if(error?.code==='42501'||error?.isAccessError){
    showDenied();
   }else{
    message.textContent='記録を読み込めませんでした。';
    panel.append(button('もう一度読み込む',load));
   }
  }
 }
 load();
 return dispose;
}
