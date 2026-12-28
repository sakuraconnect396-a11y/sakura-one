"""Presentation-only update from exact beta148; existing health RPC scope unchanged."""
from pathlib import Path
import sys,hashlib
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='d1441987132125539dee59da170d273d272ea50263dd3100d09af762f2ec686e'
s=p.read_text()
a=s.index('  const injuryList=document.createElement(\'div\');injuryBox.append(injuryEnd,injuryList);')
b=s.index('  injuryDate.onchange=loadInjury;loadInjury();',a)
s=s[:a]+'''  const injuryList=document.createElement('div'),injuryStatus=scheduleSelect037('記録された回復状況',[['all','すべて'],...Object.entries(recovery)]);
  injuryStatus.select.disabled=true;
  const injuryCount=scheduleElement037('p');injuryCount.setAttribute('role','status');
  injuryBox.append(injuryEnd,scheduleElement037('p','基準日までの過去1年の記録です。回復状況は記録当時のものです。'),injuryStatus.wrap,injuryCount,injuryList);
  let injuryGeneration=0,injuries=[];
  const injuryCurrent=()=>current()&&injuryBox.isConnected&&healthView.contains(injuryBox);
  function renderInjuries149(){
   if(!injuryCurrent()||injuryStatus.select.disabled)return;
   injuryList.replaceChildren();
   const filtered=injuries.filter(entry=>injuryStatus.select.value==='all'||entry.status===injuryStatus.select.value);
   injuryCount.textContent=filtered.length+'件 / 全'+injuries.length+'件';
   if(!filtered.length)injuryList.append(scheduleElement037('p','条件に合う記録はありません。'));
   for(const entry of filtered){
    const row=scheduleElement037('article'),head=scheduleElement037('div');row.className='injury-card149';
    row.dataset.injuryStatus=recovery[entry.status]?entry.status:'unknown';head.className='injury-head149';
    const badge=scheduleElement037('span',recovery[entry.status]||'状態未指定');badge.className='injury-badge149';
    head.append(scheduleElement037('strong',entry.area||'部位未指定'),badge);
    row.append(head,scheduleElement037('p','発生日：'+entry.occurred_on+' ／ '+(entry.kind==='coach'?'コーチの注意事項':'選手の経過')));
    for(const [label,value] of [['痛み',entry.pain==null?'':entry.pain+'/10'],['復帰予定日',entry.return_date],['関連する練習日誌',diaries.get(entry.diary_id)],['症状・経過',entry.progress],['練習制限',entry.restriction]]){
     if(value==null||value==='')continue;
     const line=scheduleElement037('div');line.className='injury-field149';line.append(scheduleElement037('strong',label),scheduleElement037('p',String(value)));row.append(line);
    }
    injuryList.append(row);
   }
  }
  injuryStatus.select.onchange=renderInjuries149;
  async function loadInjury(){
   const g=++injuryGeneration;injuries=[];injuryStatus.select.disabled=true;injuryStatus.select.value='all';injuryCount.textContent='';injuryList.replaceChildren();
   const through=injuryDate.value;
   if(!through){injuryList.textContent='基準日を選択してください。';return;}
   injuryList.textContent='取得中…';
   const alive=()=>injuryCurrent()&&g===injuryGeneration&&injuryDate.value===through;
   try{
    const from=shiftDay039(through,-365);
    const values=await readHealth040(team,athlete.id,from,through,['injury']);
    if(!alive())return;
    if(!Array.isArray(values)||values.some(v=>v?.field!=='injury'||!v.entry||v.entry.occurred_on!==v.day||v.day<from||v.day>through))throw Error('記録形式');
    injuries=values.map(v=>v.entry).reverse();
    if(!injuries.length){injuryList.textContent='未共有・未入力です。';return;}
    injuryStatus.select.disabled=false;renderInjuries149();
   }catch(e){if(alive()){injuryList.textContent='怪我の記録を取得できませんでした。';injuryList.append(scheduleButton037('怪我の記録を読み直す',loadInjury));}}
  }
'''+s[b:]
assert s.count('更新148）')==1;s=s.replace('更新148）','更新149）')
css='''#cloud20 .injury-card149{border:1px solid #e1c9d5;border-left:4px solid #a63064;border-radius:12px;background:white;padding:10px;margin:8px 0;overflow-wrap:anywhere}
#cloud20 .injury-head149{display:flex;flex-wrap:wrap;gap:6px;align-items:center;justify-content:space-between}
#cloud20 .injury-badge149{font-size:.85em;font-weight:700;border-radius:8px;padding:4px 8px;background:#f8e7ee;color:#84214d}
#cloud20 .injury-card149[data-injury-status="recovered"]{border-left-color:#32745e}
#cloud20 .injury-card149[data-injury-status="recovered"] .injury-badge149{background:#e2f3ec;color:#225741}
#cloud20 .injury-card149 p{margin:6px 0;white-space:pre-wrap}
#cloud20 .injury-field149{padding:6px 0;border-top:1px solid #eedfe7}
#cloud20 .injury-field149 p{margin:2px 0}
'''
s=s.replace('</style>',css+'</style>',1);p.write_text(s)
print('index',hashlib.sha256(p.read_bytes()).hexdigest())
