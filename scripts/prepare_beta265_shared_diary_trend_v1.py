"""β264 exact base: extend coach month navigation and read-only details to athlete self only."""
from pathlib import Path
import hashlib,sys
d=Path(sys.argv[1]);p=d/'index.html';m=d/'coach-diary-trend-v265.mjs'
assert hashlib.sha256(m.read_bytes()).hexdigest()=='e447ad7bacf183cfa117b689e2b4f1fb82b8f1edf5d3c3f56fc1f4c78395283f'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='083a7ba7b7c98511c92f043180feb90765ae93a7ad51b18c0ce1cf821f232b20'
h=m.read_text()
assert h.count("!own&&typeof renderDetail==='function'")==1
h=h.replace("!own&&typeof renderDetail==='function'","typeof renderDetail==='function'").replace('coachDetail','showDayDetail').replace('after a coach selects one recorded day','after a coach or the verified athlete selects one recorded day')
(d/'diary-trend-v265.mjs').write_text(h)
x=p.read_text()
old="""    void import('./diary-trend-v144.mjs').then(({mountDiaryTrend144})=>{
      if(turn===ownTrendTurn&&ownTrendCurrent())ownTrend=mountDiaryTrend144(ownTrendRoot,{request,team,athlete:athlete.id,user:ownUser,today:trainingToday039(),current:ownTrendCurrent,role:'athlete'});"""
new="""    void import('./diary-trend-v265.mjs').then(({mountDiaryTrend144})=>{
      if(turn===ownTrendTurn&&ownTrendCurrent())ownTrend=mountDiaryTrend144(ownTrendRoot,{request,team,athlete:athlete.id,user:ownUser,today:trainingToday039(),current:ownTrendCurrent,role:'athlete',renderDetail:(row,i,total)=>{const item=calendarDiaryEntryV1({...row,detail:row.detail??'',calendarDetailsV1:true},i,total,athlete.name);item.open=true;return item;}});"""
assert x.count(old)==1
x=x.replace(old,new)
assert x.count("import('./coach-diary-trend-v265.mjs')")==1
x=x.replace("import('./coach-diary-trend-v265.mjs')","import('./diary-trend-v265.mjs')")
assert x.count('更新264')==1
p.write_text(x.replace('更新264','更新265'))
