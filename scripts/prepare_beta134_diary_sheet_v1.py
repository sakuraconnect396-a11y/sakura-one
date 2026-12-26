"""Beta133 -> beta134: compact diary/plan spreadsheet-like rows, tap details."""
import sys,hashlib
from pathlib import Path
d=Path(sys.argv[1])/'dist';i=d/'index.html';w=d/'sw.js'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(i)=='0c4e907fe9ecf1c597b0d16b4b108dc71b9b19be9cf1e6ae4f97639bc10f3e3e'
assert sha(w)=='b9673ecda7645d15f8f6be79128cae1edd426ab110aa3cd01fdd2cd7b9290143'
s=i.read_text()
def r(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
r('#cloud20 .athlete-daily-row-v1 .diary-calendar-entry-v1>summary{min-height:44px}', '''#cloud20 .athlete-daily-row-v1 .diary-calendar-entry-v1>summary{min-height:44px}
#cloud20 .diary-sheet-head134,#cloud20 .diary-sheet-with-date134{display:grid;grid-template-columns:3.1rem minmax(0,1fr) 4.7rem;gap:0;min-width:0}
#cloud20 .diary-sheet-head134{border:1px solid #d9c5d0;border-radius:6px 6px 0 0;background:#f7e7ef;color:#762347;font-size:.76rem;font-weight:750;text-align:center}
#cloud20 .diary-sheet-head134>span{padding:7px 3px;border-inline-end:1px solid #e2ced8;min-width:0;overflow-wrap:anywhere}
#cloud20 .diary-sheet-head134>span:last-child{border-inline-end:0}
#cloud20 .diary-sheet-row134{margin:0!important;border:0;border-bottom:1px solid #e4d6de;border-radius:0;background:#fff;min-width:0;padding:0;overflow-wrap:anywhere}
#cloud20 .diary-sheet-row134>summary,#cloud20 .diary-sheet-member134>button.diary-sheet-toggle134{width:100%;display:block;min-height:44px;cursor:pointer;padding:0;margin:0;border:0;border-radius:0;color:#2c1825;background:#fff;text-align:start;box-shadow:none}
#cloud20 .diary-sheet-row134>summary::-webkit-details-marker{display:none}
#cloud20 .diary-sheet-row134[open]>summary,#cloud20 .diary-sheet-member134[data-expanded=true]>button{background:#fdf0f6}
#cloud20 .diary-sheet-columns134{display:grid;grid-template-columns:minmax(0,1fr) 4.7rem;min-width:0;align-items:stretch}
#cloud20 .diary-sheet-with-date134{align-items:stretch}
#cloud20 .diary-sheet-cell134{padding:6px 5px;min-width:0;border-inline-end:1px solid #e4d6de;font-size:.82rem;line-height:1.35;overflow-wrap:anywhere;white-space:normal}
#cloud20 .diary-sheet-cell134:last-child{border-inline-end:0}
#cloud20 .diary-sheet-date134{background:#f9f0f5;color:#78254a;font-weight:750;font-variant-numeric:tabular-nums;text-align:center}
#cloud20 .diary-sheet-date134[data-daytype=sat]{background:#e9f2fb;color:#245e94}
#cloud20 .diary-sheet-date134[data-daytype=sun]{background:#fce9ed;color:#a2283d}
#cloud20 .diary-sheet-date134[data-today=true]{background:#f9d5e6;color:#841344}
#cloud20 .diary-sheet-menu134{border-inline-start:4px solid var(--sheet-color,#b3aab0)}
#cloud20 .diary-sheet-menu134 .sheet-label134{display:block;font-weight:750;font-size:.82rem;color:#694052}
#cloud20 .diary-sheet-menu134 .sheet-text134{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;font-weight:650;white-space:pre-wrap}
#cloud20 .diary-sheet-metric134{color:#51454d;display:flex;flex-direction:column;justify-content:center}
#cloud20 .diary-sheet-metric134 .sheet-text134{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden}
#cloud20 .diary-sheet-row134[open]>:not(summary){margin-inline:8px}
#cloud20 .diary-sheet-list134{border:1px solid #d9c5d0;border-top:0;min-width:0;max-width:100%}
#cloud20 .diary-sheet-member134{border:0;border-radius:0;border-bottom:1px solid #e4d6de;margin:0;padding:0;min-width:0}
#cloud20 .diary-sheet-member134:not([data-expanded=true])>:not(button.diary-sheet-toggle134){display:none}
#cloud20 .diary-sheet-member134[data-expanded=true]>:not(button.diary-sheet-toggle134){margin-inline:8px}
#cloud20 .diary-calendar-month-v1 .athlete-daily-row-v1{grid-template-columns:3.1rem minmax(0,1fr);gap:0;min-height:44px;padding:0;border-bottom:1px solid #e4d6de}
#cloud20 .diary-calendar-month-v1 .athlete-daily-row-v1>time{padding:5px 3px;font-size:.88rem;text-align:center;align-self:stretch;border-inline-end:1px solid #e4d6de}
#cloud20 .diary-calendar-month-v1 .athlete-daily-row-v1>time small{font-size:.7rem}
#cloud20 .diary-calendar-month-v1 .athlete-daily-row-v1>div>p{margin:4px 5px;font-size:.82rem}
#cloud20 .diary-calendar-month-v1 .athlete-daily-row-v1 .diary-sheet-row134{margin:0;padding:0;border-radius:0}
#cloud20 .diary-sheet-date134 small{display:block;font-size:.68rem;font-weight:600}
#cloud20 #diaryHistory132 .diary-sheet-date134{margin:0}
#cloud20 .diary-calendar-month-v1 .athlete-daily-row-v1[data-today=true]{border-inline-start:0}
#cloud20 .diary-calendar-month-v1 .athlete-daily-list-v1{border-radius:0 0 8px 8px}
''')
r('function calendarDiaryEntryV1(row,index,total,name){','''function diarySheetDate134(date,short=false){
 const t=scheduleElement037('time',short?date.slice(-2):date.slice(5).replace('-','/'));t.dateTime=date;
 t.className='diary-sheet-cell134 diary-sheet-date134';
 const day=new Date(date+'T12:00:00Z').getUTCDay();t.dataset.daytype=day===0?'sun':day===6?'sat':'weekday';
 if(date===trainingToday039())t.dataset.today='true';
 t.append(scheduleElement037('small',(short?'':date.slice(0,4)+' ')+('日月火水木金土'[day]||'')+(date===trainingToday039()?' 今日':'')));return t;
}
function diarySheetHeader134(plans=false){
 const h=scheduleElement037('div');h.className='diary-sheet-head134';
 for(const label of ['日付','練習メニュー',plans?'区分':'タイム・距離'])h.append(scheduleElement037('span',label));return h;
}
function diarySheetColumns134({row,menu,kind,session='',withDate=false,planned=false}){
 const grid=scheduleElement037('span');grid.className=withDate?'diary-sheet-with-date134':'diary-sheet-columns134';
 if(withDate)grid.append(diarySheetDate134(row.log_date));
 const m=scheduleElement037('span');m.className='diary-sheet-cell134 diary-sheet-menu134';m.style.setProperty('--sheet-color',diaryColors98.get(kind)||'#9d9098');
 const label=[session,kind].filter(Boolean).join(' ／ ');if(label){const tag=scheduleElement037('span',label);tag.className='sheet-label134';m.append(tag);}
 const text=scheduleElement037('span',menu||'練習内容を確認');text.className='sheet-text134';m.append(text);grid.append(m);
 const metrics=scheduleElement037('span');metrics.className='diary-sheet-cell134 diary-sheet-metric134';
 if(planned)metrics.append(scheduleElement037('span','予定'));
 else{
  const time=scheduleElement037('span',row.times!=null&&row.times!==''?String(row.times):'—');time.className='sheet-text134';metrics.append(time);
  if(row.distance_km!=null&&row.distance_km!=='')metrics.append(scheduleElement037('span',row.distance_km+' km'));
 }
 grid.append(metrics);return grid;
}
function compactDiaryEntry134(item,row,index,total,withDate=false){
 const parsed=calendarDiaryContentV1(row.detail??''),summary=item.querySelector(':scope > summary');
 item.classList.add('diary-sheet-row134');
 const full=[row.log_date,sessionTitle93(row,index,total),parsed.kind,parsed.menu,row.times,row.distance_km!=null?row.distance_km+' km':''].filter(Boolean).join(' ／ ');
 summary.setAttribute('aria-label',full+' 詳細を開く');
 summary.replaceChildren(diarySheetColumns134({row,menu:parsed.menu,kind:parsed.kind,session:sessionTitle93(row,index,total),withDate}));
}
function calendarDiaryEntryV1(row,index,total,name){''')
# monthly data source times, detailed only; keep existing fallback
r("select:fields+',distance_km,duration_minutes,intensity,location_id,weather,environment,team_locations(name),training_metric_values(metric_id,value,training_metric_definitions(label,unit))'","select:fields+',times,distance_km,duration_minutes,intensity,location_id,weather,environment,team_locations(name),training_metric_values(metric_id,value,training_metric_definitions(label,unit))'")
r("    const time=scheduleElement037('time',date.slice(-2));time.dateTime=date;\n    time.append(scheduleElement037('small','日月火水木金土'[new Date(date+'T12:00:00Z').getUTCDay()]+'曜'+(date===today?'・今日':'')));","    const time=diarySheetDate134(date,true);")
r("      const summary=scheduleElement037('summary');if(kind)summary.append(diaryTag98(kind));\n      summary.append(scheduleElement037('span',title));entry.append(summary);","""      const summary=scheduleElement037('summary');entry.classList.add('diary-sheet-row134');
      const menu=typeof body==='string'&&body.trim()?body.trim().split('\\n').filter(Boolean).slice(0,2).join('\\n'):title;
      summary.setAttribute('aria-label',title+' ／ '+menu+' 詳細を開く');
      summary.append(diarySheetColumns134({row:{},menu,kind,planned:true}));entry.append(summary,scheduleElement037('p',title));""")
r("      const entry=calendarDiaryEntryV1(item,index,daily.length,people.get(id));","      const entry=calendarDiaryEntryV1(item,index,daily.length,people.get(id));\n      compactDiaryEntry134(entry,item,index,daily.length);")
r("   logMonthPanel.append(heading,jump,hint,status,list);","   logMonthPanel.append(heading,jump,hint,status,diarySheetHeader134(teamWide),list);")
r(" history.append(guide,status,refresh,list,more);"," list.classList.add('diary-sheet-list134');history.append(guide,status,refresh,diarySheetHeader134(),list,more);")
r("    const date=scheduleElement037('time',familyDateLabelV1(row.log_date));date.dateTime=row.log_date;item.querySelector('summary').prepend(date);","    compactDiaryEntry134(item,row,0,1,true);")
# family history always compact, click reveals same real card/edit controls
r("select:'id,team_id,athlete_id,log_date,detail,intensity,distance_km,location_id,weather,environment,session_kind,duration_minutes,team_locations(name),training_metric_values(metric_id,value,training_metric_definitions(label,unit))'","select:'id,team_id,athlete_id,log_date,detail,times,intensity,distance_km,location_id,weather,environment,session_kind,duration_minutes,team_locations(name),training_metric_values(metric_id,value,training_metric_definitions(label,unit))'")
r("        history.append(item);seen.add(row.id);","""        item.classList.add('diary-sheet-member134');
        const compact=scheduleElement037('button');compact.type='button';compact.className='diary-sheet-toggle134';compact.setAttribute('aria-expanded','false');
        const parsed=calendarDiaryContentV1(row.detail);
        compact.setAttribute('aria-label',row.log_date+' '+parsed.menu+' 詳細');
        compact.append(diarySheetColumns134({row,menu:parsed.menu,kind:parsed.kind,session:sessionTitle93(row,0,1),withDate:true}));
        compact.onclick=()=>{
         if(item.dataset.expanded==='true'&&(item.querySelector('form.diary-history-edit-v1')||[...item.querySelectorAll('form textarea')].some(x=>x.value.trim())||deleting))return;
         const expanded=item.dataset.expanded!=='true';item.dataset.expanded=String(expanded);compact.setAttribute('aria-expanded',String(expanded));
        };
        if(row.times!=null&&row.times!=='')item.append(scheduleElement037('p','タイム：'+row.times));
        item.prepend(compact);history.append(item);seen.add(row.id);""")
r("  section.append(summary,past,historyGuide,status,retry,history,more,statsPanel);panel.append(section);","  history.classList.add('diary-sheet-list134');section.append(summary,past,historyGuide,status,retry,diarySheetHeader134(),history,more,statsPanel);panel.append(section);")
r("新しい日誌から30件ずつ表示します。編集を保存または取消してから、一覧を更新できます。","新しい日誌から30件ずつ一覧表示します。行をタップして詳細・編集を開きます。")
# only one generic parent guide
r("':'新しい日誌から30件ずつ表示します。');","':'新しい日誌から30件ずつ一覧表示します。行をタップすると詳細を開きます。');")
r("  add('実走距離',row.distance_km,' km');","  add('タイム',row.times);add('実走距離',row.distance_km,' km');")
r("    if(row.times!=null&&row.times!=='')item.append(scheduleElement037('p','タイム：'+row.times));\n    appendCorrection55","    appendCorrection55")
r('β版 0.52（更新133）','β版 0.52（更新134）')
i.write_text(s);sw=w.read_text();assert sw.count('ui133')==1;w.write_text(sw.replace('ui133','ui134'));print(sha(i),sha(w))
