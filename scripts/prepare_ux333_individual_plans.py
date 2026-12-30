"""Coach individual published plans: complete scoped load and nearest-first compact display."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='680166b6b83f003a43bba2af8948ae7ed5682cb42d615e2ea6c46ad85717b027':
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
old=" const plans=recordMode?Promise.resolve():request('/rest/v1/training_targets?'+new URLSearchParams({team_id:'eq.'+team,athlete_id:'eq.'+athlete.id,select:'training_menus!inner(id,training_date,detail,notes,draft)', 'training_menus.draft':'eq.false','training_menus.training_date':'gte.'+today,limit:'100'})).then(rows=>{if(!readCurrent())return;const menus=rows.map(x=>x.training_menus).filter(Boolean).sort((a,b)=>a.training_date.localeCompare(b.training_date));if(!menus.length)planned.append('公開済みの個別予定はありません。');for(const m of menus){const d=document.createElement('details'),s=document.createElement('summary'),p=document.createElement('p');s.textContent=m.training_date+' '+m.detail.split('\\n')[0];p.textContent=m.detail+(m.notes?'\\n'+m.notes:'');p.style.whiteSpace='pre-wrap';d.append(s,p);planned.append(d);}if(rows.length===100)planned.append('最大100件を表示しています。');}).catch(()=>{if(readCurrent())planned.append('予定を取得できませんでした。');});"
new=r''' const plans=recordMode?Promise.resolve():loadIndividualPlansUx333();
 async function loadIndividualPlansUx333(){
  if(!current())return;
  const revision=view.revision;
  title(planned,'個別練習予定');
  const status=scheduleElement037('p','予定を取得中…');status.setAttribute('role','status');planned.append(status);
  const valid=()=>current()&&view.revision===revision&&status.isConnected;
  const refresh=scheduleButton037('個別予定を再取得',()=>{if(current()&&status.isConnected&&!refresh.disabled)void loadIndividualPlansUx333();});
  refresh.style.minHeight='44px';refresh.disabled=true;planned.append(refresh);
  view.pausePlansUx333=()=>{
   if(!status.isConnected)return;
   // Preserve any diary edit while dropping stale plan rows and enabling a fresh read on return.
   planned.querySelectorAll('[data-individual-plans-ux333], [data-individual-plans-more-ux333]').forEach(el=>el.remove());
   status.textContent='個別予定を再取得してください。';refresh.disabled=false;
  };
  try{
   const menus=[],seen=new Set();
   for(let offset=0;valid();offset+=200){
    const rows=await request('/rest/v1/training_targets?'+new URLSearchParams({
     team_id:'eq.'+team,athlete_id:'eq.'+athlete.id,order:'menu_id',
     select:'team_id,athlete_id,training_menus!inner(id,team_id,training_date,detail,notes,draft)',
     'training_menus.draft':'eq.false','training_menus.training_date':'gte.'+today,limit:'200',offset:String(offset)
    }));
    if(!valid())return;
    if(!Array.isArray(rows)||rows.length>200)throw Error('予定の取得結果が不整合です。');
    for(const row of rows){
     const m=row?.training_menus;
     if(row?.team_id!==team||row?.athlete_id!==athlete.id||!m||m.team_id!==team||m.draft!==false||
        typeof m.id!=='string'||!m.id||seen.has(m.id)||typeof m.detail!=='string'||
        typeof m.training_date!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(m.training_date)||m.training_date<today)
       throw Error('予定の取得結果が不整合です。');
     seen.add(m.id);menus.push(m);
    }
    if(rows.length<200)break;
   }
   if(!valid())return;
   menus.sort((a,b)=>a.training_date.localeCompare(b.training_date)||a.id.localeCompare(b.id));
   if(!menus.length){status.textContent='公開済みの個別予定はありません。';return;}
   const list=scheduleElement037('div');list.dataset.individualPlansUx333='true';
   const more=scheduleButton037('さらに30件の個別予定を表示',()=>{if(valid()&&more.isConnected)draw(30,true);});more.style.minHeight='44px';more.dataset.individualPlansMoreUx333='true';planned.append(list,more);
   let shown=0;
   function draw(count,focus){
    if(!valid())return;
    const first=shown;
    for(const m of menus.slice(shown,shown+count)){
     const d=document.createElement('details'),s=document.createElement('summary'),p=document.createElement('p');
     s.textContent=m.training_date+' '+m.detail.split('\n')[0];p.textContent=m.detail+(m.notes?'\n'+m.notes:'');p.style.whiteSpace='pre-wrap';
     d.dataset.individualPlanIdUx333=m.id;d.append(s,p);list.append(d);shown++;
    }
    status.textContent='公開済みの個別予定 '+shown+' / '+menus.length+'件';
    more.hidden=shown>=menus.length;
    if(focus)list.children[first]?.querySelector('summary')?.focus();
   }
   draw(10,false);
  }catch(e){if(valid())status.textContent='個別予定を取得できませんでした。再取得してください。';}
  finally{if(valid())refresh.disabled=false;}
 }'''
if x.count(old)!=1:raise ValueError('Unexpected individual plan anchor')
x=x.replace(old,new)
pause="  view.trend?.pause();view.revision++;seq++;busy=false;list.inert=false;"
if x.count(pause)!=1:raise ValueError('Unexpected individual view pause anchor')
x=x.replace(pause,pause+"view.pausePlansUx333?.();")
# The plan request owns its read revision; other diary reads are unchanged.
revision=" const today=trainingToday039();const readRevision=view.revision,readCurrent=()=>current()&&view.revision===readRevision;"
if x.count(revision)!=1:raise ValueError('Unexpected individual read revision anchor')
x=x.replace(revision," const today=trainingToday039();")
p.write_text(x)
print(hashlib.sha256(p.read_bytes()).hexdigest())
