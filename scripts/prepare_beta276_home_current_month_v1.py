"""Exact Beta275: keep current/upcoming home rows visible; fold only past dates."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='dd35971aa8244cdf7d3038565c8b8c553b9c20b6fa4851254913e3a50ee8f4f2'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a))
 x=x.replace(a,b)
rep("const todayFirst266=!coach103&&ownSources&&todayMonth;", "const todayFirst266=todayMonth;")
rep(""" if(todayFirst266&&rows.length){
  const header=scheduleElement037('h3','今日の練習・日誌');header.className='home-today-heading266';menus.append(header);
  if(!rows.some(r=>r.training_date===today)&&!missingHomeSources224.length)menus.append(scheduleElement037('p','今日の公開済み予定・記録はありません。'));
 }
 let otherHeading266=false;
 for(const row of rows){if(todayFirst266&&row.training_date!==today&&!otherHeading266){otherHeading266=true;const h=scheduleElement037('h3','その他の日付');h.className='home-today-heading266';menus.append(h);}
""",""" const currentRows276=todayFirst266?rows.filter(r=>r.training_date===today):[];
 const futureRows276=todayFirst266?rows.filter(r=>r.training_date>today):[];
 const pastRows276=todayFirst266?rows.filter(r=>r.training_date<today):[];
 const heading276=(text)=>{const h=scheduleElement037('h3',text);h.className='home-today-heading266';menus.append(h);};
 if(todayFirst266&&rows.length){
  heading276(coach103?'今日の練習':'今日の練習・日誌');
  if(!currentRows276.length&&!missingHomeSources224.length)menus.append(scheduleElement037('p',coach103?'今日の公開済み練習予定はありません。':'今日の公開済み予定・記録はありません。'));
 }
 function appendHomeRow276(row,target){
""")
rep("item.append(summary,detail);menus.append(item);}", """item.append(summary,detail);target.append(item);}
 if(todayFirst266){
  currentRows276.forEach(row=>appendHomeRow276(row,menus));
  if(futureRows276.length){heading276(futureRows276.some(r=>r.diary)?'今後の予定・日誌':'今後の練習予定');futureRows276.forEach(row=>appendHomeRow276(row,menus));}
  if(pastRows276.length){
   const past=document.createElement('details');past.dataset.homePast276='';
   const label=coach103?'過去の練習予定':'過去の予定・記録';
   const title=scheduleElement037('summary',label+'（'+pastRows276.length+'件）');
   const body=document.createElement('div');past.append(title,body);menus.append(past);
   pastRows276.forEach(row=>appendHomeRow276(row,body));
  }
 }else rows.forEach(row=>appendHomeRow276(row,menus));""")
rep('</style><style id="growthComparison275">','''</style><style id="homeCurrentMonth276">
#homeMenus45 [data-home-past276]{margin:.7rem 0 0;border:1px solid #e3cad5;border-radius:9px;background:#f9e8f0;min-width:0}
#homeMenus45 [data-home-past276]>summary{min-height:44px;padding:.6rem .65rem;color:#86194b;font-weight:700;overflow-wrap:anywhere;cursor:pointer}
#homeMenus45 [data-home-past276]>div{padding:0 .4rem .35rem;min-width:0}
#homeMenus45 [data-home-past276]:not([open])>div{display:none}
</style><style id="growthComparison275">''')
rep('更新275','更新276')
p.write_text(x)
