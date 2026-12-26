"""Distinguish genuine empty home menu from independent unavailable reads."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='5d55319154d4b54a180429a51479202b3a7b20b33b36d95472ea7a1f31a1ebd7'
s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
rep("p.textContent=message;retry.type='button';retry.className='soft';retry.textContent=label;",
    "p.textContent=message;p.setAttribute('role','status');retry.type='button';retry.className='soft';retry.textContent=label;")
rep("""const [diaries,published,practices]=await Promise.all([sessions,request('/rest/v1/training_menus?'+params),practiceDays47(team,first,shiftMonth(first,1),valid).catch(()=>null)]);
 if(!valid())return;menus.replaceChildren();
 if(!practices)showRetry(menus,'練習予定を取得できませんでした。','再取得',loadMenus);
 if(!diaries)showRetry(menus,'練習日誌を取得できませんでした。','日誌を再取得',loadMenus);
 const rows=published.filter(homeAllowed).concat((practices||[]).filter(r=>homeAllowed(r.event)),diaries||[]).sort((a,b)=>a.training_date.localeCompare(b.training_date));
 if(!rows.length){const p=document.createElement('p');p.textContent='公開済みメニューはありません。';menus.append(p);}""",
"""const [diaries,published,practices]=await Promise.all([sessions,request('/rest/v1/training_menus?'+params).catch(()=>null),practiceDays47(team,first,shiftMonth(first,1),valid).catch(()=>null)]);
 if(!valid())return;menus.replaceChildren();
 const missingHomeSources224=[];
 if(!Array.isArray(published))missingHomeSources224.push(['練習メニュー','練習メニューを再取得']);
 if(!Array.isArray(practices))missingHomeSources224.push(['練習予定','再取得']);
 if(!Array.isArray(diaries))missingHomeSources224.push(['練習日誌','日誌を再取得']);
 if(missingHomeSources224.length){
  showRetry(menus,missingHomeSources224.map(([name])=>name).join('・')+'を取得できませんでした。',missingHomeSources224.length===1?missingHomeSources224[0][1]:'再取得',loadMenus);
 }
 const rows=(Array.isArray(published)?published:[]).filter(homeAllowed).concat((Array.isArray(practices)?practices:[]).filter(r=>homeAllowed(r.event)),Array.isArray(diaries)?diaries:[]).sort((a,b)=>a.training_date.localeCompare(b.training_date));
 if(missingHomeSources224.length&&rows.length)menus.append(scheduleElement037('p','取得できた内容のみ表示しています。'));
 if(!rows.length&&!missingHomeSources224.length){const p=document.createElement('p');p.textContent='公開済みメニューはありません。';menus.append(p);}""")
rep('更新223）','更新224）')
p.write_text(s)
