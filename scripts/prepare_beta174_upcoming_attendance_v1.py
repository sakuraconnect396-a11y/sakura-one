"""Beta173 -> improve the existing member calendar's upcoming attendance list."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'dist/index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='5552640b63896fd1f64fa93eab108339208883c8cf050a282000be8e4dec00c1'
s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:120],s.count(a));s=s.replace(a,b)
replace("const state97=row=>row?.status==='absent'?'欠席':row?.status==='undecided'?'未定':'参加予定';","const state97=row=>!row||row.status==='attending'?'参加予定':row.status==='absent'?'欠席':row.status==='undecided'?'未定':'確認が必要';")
start=s.index(' function upcoming(root,first,locations,selectDay){')
end=s.index(' function participating(date,eventId,excludeMeet=false){',start)
old=s[start:end]
replace(old,''' function upcoming(root,first,locations,selectDay){
  if(!ready||!family())return;
  const start=trainingToday039(),end=familyShiftMonthV1(first,1);
  if(end<=start)return;
  const list=scheduleElement037('details');list.className='upcoming97';
  const title=scheduleElement037('summary'),headline=scheduleElement037('strong'),brief=scheduleElement037('small');headline.className='upcomingHeading174';brief.className='upcomingBrief174';title.append(headline,brief);list.append(title);
  const rowsBox=scheduleElement037('div'),filterLabel=scheduleElement037('label','出欠の表示'),filter=document.createElement('select'),empty=scheduleElement037('p');
  filter.setAttribute('aria-label','出欠の表示');filterLabel.append(filter);filterLabel.className='upcomingFilter174';empty.setAttribute('role','status');empty.hidden=true;
  const entries=[],counts=new Map([['参加予定',0],['欠席',0],['未定',0],['確認が必要',0]]);
  const add=(date,row,absent)=>{
   const e=row?.team_events,day=e?.event_date||date;
   const label=absent?'欠席':state97(row);
   const button=scheduleButton037('',()=>selectDay(date,row?.event_id||''));
   button.dataset.state=label;
   const ongoing=day<date&&e?.end_date>=date;
   const name=[date.slice(5).replace('-','/')+'（'+'日月火水木金土'[new Date(date+'T12:00:00').getDay()]+'）',ongoing?'期間中':e?.start_time?.slice(0,5),e?.title||'通う日',locations.get(e?.calendar_location_id)||e?.location].filter(Boolean).join(' ');
   const labelBox=scheduleElement037('span',name);if(ongoing)labelBox.append(scheduleElement037('small',day+'〜'+e.end_date));
   button.append(labelBox,scheduleElement037('strong',label+' ›'));
   entries.push({button,label,name});rowsBox.append(button);counts.set(label,counts.get(label)+1);
  };
  function time(row){return /^\\d{2}:\\d{2}/.test(row.team_events.start_time||'')?row.team_events.start_time.slice(0,5):'99:99';}
  for(let d=first<start?start:first;d<end;d=shiftDay039(d,1)){
   const rows=assigned(d).slice().sort((a,b)=>time(a).localeCompare(time(b))||String(a.event_id).localeCompare(String(b.event_id)));
   for(const r of rows)if(r.team_events.event_date===d||d===(first<start?start:first))add(d,r,r.status==='absent');
   const existing=notice(d,person.value);
   if(existing||matches(d)&&!rows.some(r=>r.team_events.event_type==='practice'))add(d,null,!!existing);
  }
  headline.textContent='出欠の確認・変更・振替（'+entries.length+'件）';
  if(entries.length){
   brief.textContent=[...counts.entries()].filter(([k,n])=>n||k!=='確認が必要').map(([k,n])=>k+' '+n+'件').join(' ／ ');
   const preview=scheduleElement037('small','直近：'+entries[0].name+' ／ '+entries[0].label);preview.className='upcomingPreview174';title.append(preview);
   for(const [value,label,count] of [['all','すべて',entries.length],...Array.from(counts,([key,n])=>[key,key,n])]){
    if(value==='確認が必要'&&!count)continue;filter.add(new Option(label+'（'+count+'件）',value));
   }
   filter.onchange=()=>{
    let shown=0;for(const {button,label} of entries){button.hidden=filter.value!=='all'&&filter.value!==label;if(!button.hidden)shown++;}
    empty.hidden=shown>0;empty.textContent=shown?'':'該当する予定はありません。';
   };
   list.append(filterLabel,rowsBox,empty);
  }else list.append(scheduleElement037('p','この月にこれから回答できる予定はありません。'));
  root.append(list);
 }
''')
replace("if(absent)box.append(scheduleElement037('p','欠席連絡済み：'+old.reason));\n   const reason=document.createElement('textarea');","""if(absent)box.append(scheduleElement037('p','欠席連絡済み：'+old.reason));
   if(row&&state97(row)==='確認が必要'){box.append(scheduleElement037('p','出欠の状態を確認できません。最新の回答を読み直してください。'),scheduleButton037('最新の回答を確認',load));root.append(box);return;}
   const reason=document.createElement('textarea');""")
replace("button.dataset.visit=absent?(new Set(labels).size>1?'mixed':'absent'):'planned';","button.dataset.visit=new Set(labels).size>1?'mixed':absent?'absent':labels.length&&labels[0]!=='参加'?'neutral':'planned';")
replace('</head>','''<style id="upcomingAttendance174">
#seasonSchedule037 .upcoming97 summary{display:block;padding:9px 2px;overflow-wrap:anywhere;white-space:normal}
#seasonSchedule037 .upcoming97 summary::before{content:'▸ ';color:#84244b}#seasonSchedule037 .upcoming97[open] summary::before{content:'▾ '}
#seasonSchedule037 .upcomingHeading174{display:inline;color:#8f1949!important;white-space:normal!important;line-height:1.45}
#seasonSchedule037 .upcomingBrief174,#seasonSchedule037 .upcomingPreview174{display:block;color:#714256;font-size:.78rem;font-weight:500;line-height:1.5;margin-top:4px;white-space:normal}
#seasonSchedule037 .upcomingPreview174{border-top:1px solid #e9c7d7;padding-top:6px}
#seasonSchedule037 .upcomingFilter174{display:grid;gap:4px;margin:8px 0;min-width:0;font-size:.88rem;font-weight:700}
#seasonSchedule037 .upcomingFilter174 select{box-sizing:border-box;width:100%;min-width:0;min-height:44px;margin:0}
#seasonSchedule037 .upcoming97 button[hidden]{display:none!important}
#seasonSchedule037 .upcoming97 button span{min-width:0;overflow-wrap:anywhere}
#seasonSchedule037 .upcoming97 button span small{display:block;font-size:.78rem;color:#714256}
#seasonSchedule037 .upcoming97 button[data-state="欠席"] strong{color:#98244e}
#seasonSchedule037 .upcoming97 button[data-state="未定"] strong,#seasonSchedule037 .upcoming97 button[data-state="確認が必要"] strong{color:#865408}
#seasonSchedule037 .upcoming97 button strong{white-space:normal;flex:0 0 auto;max-width:45%}
#seasonSchedule037 .state97[data-state="確認が必要"]{color:#865408}
#seasonSchedule037 button[data-visit=neutral]{box-shadow:inset 0 -4px #b38a58}
</style></head>''')
replace('更新173','更新174');p.write_text(s)
print(hashlib.sha256(p.read_bytes()).hexdigest())
