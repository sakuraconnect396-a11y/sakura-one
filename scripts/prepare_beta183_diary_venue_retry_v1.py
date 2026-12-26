"""Beta182 -> 183, diary location list retry and stale-lookup guard."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1]);s=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='68b79bc85c952fd002b82c9e86f2d36b3ed326b3e7d1b2ec5379fcf64c25c072'
assert s.count('（更新182）')==1
s=s.replace('（更新182）','（更新183）')
a=s.index('function diaryVenue035(team,initial=null,name=\'\',place=\'\'){')
b=s.index('const diaryWeather036=',a)
s=s[:a]+"""function diaryVenue035(team,initial=null,name='',place=''){
 const root=document.createElement('div'),label=document.createElement('label'),select=document.createElement('select');
 label.textContent='実際の練習拠点（任意）';select.setAttribute('aria-label','実際の練習拠点');
 const special=diaryPlaces88.map(name=>({id:'place:'+name,name}));
 select.add(new Option('指定なし',''));if(initial)select.add(new Option(name||'登録済み拠点',initial));
 for(const row of special)select.add(new Option(row.name,row.id));
 select.value=initial||(place?'place:'+place:'');label.append(select);
 const hint=document.createElement('small'),retry=document.createElement('button');
 hint.setAttribute('aria-live','polite');hint.hidden=true;hint.className='diary-venue-status183';
 retry.type='button';retry.className='soft';retry.textContent='拠点一覧を再取得';retry.hidden=true;retry.style.minHeight='44px';root.append(label,hint,retry);
 const session=token,revision=authRevision;let generation=0,busy=false;
 const current=()=>session===token&&revision===authRevision&&select.isConnected;
 function apply(rows){
  if(!Array.isArray(rows))throw Error('拠点一覧を確認できません。');
  const ids=new Set();
  for(const row of rows){
   if(!row||typeof row.id!=='string'||!row.id||row.id.startsWith('place:')||ids.has(row.id)||typeof row.name!=='string'||!row.name.trim())throw Error('拠点一覧を確認できません。');
   ids.add(row.id);
  }
  const selected=select.value;
  const activeRows=rows.filter(row=>row.is_active!==false);
  syncOptions58(select,[...activeRows,...special]);
  if(selected&&!selected.startsWith('place:')&&!activeRows.some(row=>row.id===selected)){
   const opt=[...select.options].find(o=>o.value===selected);
   if(opt&&!opt.textContent.endsWith('（現在の一覧外）'))opt.textContent+='（現在の一覧外）';
  }
 }
 function showFailure(e){
  hint.hidden=false;retry.hidden=false;hint.textContent=e?.isAccessError?'拠点の閲覧権限を確認できません。所属を確認して再取得してください。':'拠点一覧を取得できませんでした。入力した日誌はそのままです。';
 }
 async function load(){
  if(busy||session!==token||revision!==authRevision)return;
  const turn=++generation;busy=true;retry.disabled=true;hint.hidden=false;hint.textContent='拠点一覧を取得中…';
  try{
   const rows=await request('/rest/v1/team_locations?'+new URLSearchParams({team_id:'eq.'+team,is_active:'eq.true',select:'id,name',order:'name.asc'}));
   if(!current()||turn!==generation)return;
   apply(rows);hint.hidden=retry.hidden=true;
  }catch(e){if(current()&&turn===generation)showFailure(e);}
  finally{if(turn===generation){busy=false;retry.disabled=false;}}
 }
 watchLocations58(select,team,rows=>{
  if(!current())return;
  ++generation;busy=false;retry.disabled=false;
  try{apply(rows);hint.hidden=retry.hidden=true;}catch(e){showFailure(e);}
 });
 retry.onclick=()=>void load();void load();
 return {root,value:()=>select.value.startsWith('place:')?null:select.value||null,
 detail:text=>select.value.startsWith('place:')?'【練習場所：'+select.value.slice(6)+'】'+String.fromCharCode(10)+text:text,
 clear:()=>{select.value='';}};
}
"""+s[b:]
p.write_text(s)
