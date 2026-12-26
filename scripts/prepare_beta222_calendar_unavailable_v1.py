"""Patch beta221 calendar status without changing APIs or data."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='4418b58f8ab6ceade99f93e1f80a46e45c52f728c5e71d2b0c83574e9607ab30'
s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
# Explicit independently fetched calendar status, separate from the weekly attendance profile.
rep("let month=new Date(now.getFullYear(),now.getMonth(),1),day=plannerIso26(now),annual=false,loadedYear,rows=[],generation=0;",
    """let month=new Date(now.getFullYear(),now.getMonth(),1),day=plannerIso26(now),annual=false,loadedYear,rows=[],generation=0;
 let calendarState222='loading';
 const calendarRowsReady222=()=>loadedYear===fiscal();
 const calendarVerified222=()=>calendarRowsReady222()&&(!parentView||weekly.state222()==='ready');
 const calendarUnknown222=()=>!calendarRowsReady222()?(calendarState222==='error'?'予定未取得':'予定確認中'):
  parentView&&weekly.state222()!=='ready'?(weekly.state222()==='loading'?'出欠確認中':'出欠未確認'):'';
 const calendarUnknownMessage222=()=>!calendarRowsReady222()?(calendarState222==='error'?'予定を取得できませんでした。再読み込みしてください。':'予定を読み込み中です。'):
  weekly.state222()==='loading'?'表示する選手の出欠情報を確認中です。':'表示する選手の出欠情報を確認できません。出欠設定をご確認ください。';""")
rep("loadedYear=null;rows=[];draw();display.inert=true;message.textContent='予定を取得中…';",
    "loadedYear=null;rows=[];calendarState222='loading';draw();display.inert=true;message.textContent='予定を取得中…';")
rep("loadedYear=year;display.inert=false;message.textContent='';draw();",
    "loadedYear=year;calendarState222='ready';display.inert=false;message.textContent='';draw();")
rep("}catch(e){if(current()&&g===generation){display.inert=false;message.textContent='予定を取得できませんでした。';message.append(scheduleButton037('再読み込み',refresh));}}",
    "}catch(e){if(current()&&g===generation){calendarState222='error';display.inert=false;message.textContent='予定を取得できませんでした。';message.append(scheduleButton037('再読み込み',refresh));draw();}}")
rep("let version=0,week=null,answers=[],notices=[],ready=false,profile=null,ageSupported=false;",
    "let version=0,week=null,answers=[],notices=[],ready=false,profile=null,ageSupported=false,readState222='loading';")
rep("panel.hidden=true;profile=null;week=null;answers=[];notices=[];ready=false;ageSupported=false;status.replaceChildren();",
    "panel.hidden=true;profile=null;week=null;answers=[];notices=[];ready=false;ageSupported=false;readState222='loading';status.replaceChildren();")
rep("if(!coach&&!family()){status.textContent='選手を選択すると、通う曜日と欠席を確認できます。';return;}",
    "if(!coach&&!family()){readState222='unlinked';status.textContent='選手を選択すると、通う曜日と欠席を確認できます。';return;}")
rep("uncertain184.clear();ready=true;settings(restore185);",
    "uncertain184.clear();ready=true;readState222='ready';settings(restore185);")
rep("}catch{if(valid())status.replaceChildren('出欠設定を取得できませんでした。',scheduleButton037('出欠設定を再取得',load));}",
    "}catch{if(valid()){readState222='error';status.replaceChildren('出欠設定を取得できませんでした。',scheduleButton037('出欠設定を再取得',load));if(!view.querySelector('[data-entry]'))draw();}}")
rep("profile:()=>profile,selected:date=>ready", "profile:()=>profile,state222:()=>readState222,selected:date=>ready")
rep("if(!monthRows.length)box.append(scheduleElement037('p','予定なし'));",
    "if(!monthRows.length)box.append(scheduleElement037('p',calendarVerified222()?'予定なし':calendarUnknown222()));")
rep("weekly.upcoming(display,plannerIso26(month),locationNames,(date,id)=>{",
    "if(calendarRowsReady222())weekly.upcoming(display,plannerIso26(month),locationNames,(date,id)=>{")
rep("const onDate105=date=>parentView||!coach&&!weekly.selected(date)?[]:regularSitesOnDayV1(date);",
    "const onDate105=date=>!calendarRowsReady222()||parentView||!coach&&!weekly.selected(date)?[]:regularSitesOnDayV1(date);")
rep("button.setAttribute('aria-label',date+' '+events.length+'件');",
    "button.setAttribute('aria-label',date+' '+(calendarVerified222()?events.length+'件':calendarUnknown222()));")
rep("if(!coach)weekly.mark(button,date,parentView,false);","if(!coach&&calendarRowsReady222())weekly.mark(button,date,parentView,false);")
rep("box.append(scheduleElement037('h3','大会予定（'+meets.length+'件）'));\n   if(!meets.length)box.append(scheduleElement037('p','この月に表示する大会予定はありません。'));",
    """box.append(scheduleElement037('h3',calendarVerified222()?'大会予定（'+meets.length+'件）':'大会予定（'+(!calendarRowsReady222()?(calendarState222==='error'?'未取得':'確認中'):'出欠未確認')+'）'));
   if(!meets.length)box.append(scheduleElement037('p',calendarVerified222()?'この月に表示する大会予定はありません。':calendarUnknownMessage222()));""")
rep("if(!coach&&!parentView&&weekly.selected(day)&&!rows.some", "if(calendarRowsReady222()&&!coach&&!parentView&&weekly.selected(day)&&!rows.some")
rep("weekly.actions(details,day,locationNames,{excludeMeet:false,onlyEvent:splitMeet?raceFallback:null});",
    "if(calendarRowsReady222())weekly.actions(details,day,locationNames,{excludeMeet:false,onlyEvent:splitMeet?raceFallback:null});")
rep("const empty=scheduleElement037('p','予定なし');empty.className='empty120';details.append(empty);",
    """const attendanceUnknown222=!coach&&day>=trainingToday039()&&weekly.state222()!=='ready';
   const empty=scheduleElement037('p',!calendarVerified222()?calendarUnknownMessage222():attendanceUnknown222?'出欠情報を確認できていません。':'予定なし');empty.className='empty120';details.append(empty);""")
rep('更新221）','更新222）')
p.write_text(s)
