"""Prevent repeated standard-condition review submissions until a scoped refresh."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='990156d482429aa21b2ae04b56382804529e65ff994cc8fb1e9eade7f1688a04':
 raise ValueError('Unexpected UX355 baseline; review integration first')
x=raw.decode()
def one(a,b):
 global x
 if x.count(a)!=1:raise ValueError('Unexpected anchor '+a[:80])
 x=x.replace(a,b,1)
one('const goalPendingUx332=new Map();','const goalPendingUx332=new Map();\nconst standardReviewPendingUx356=new Map();')
one('goalPendingUx332.clear();clearCompetition56();','goalPendingUx332.clear();standardReviewPendingUx356.clear();clearCompetition56();')
one(' const goalReadUx332=goalPendingUx332.get(goalKeyUx332);',''' const standardKeyUx356=id=>JSON.stringify([uid,team,athlete.id,id]);
 // Only a read launched after a write has settled may unlock its control.
 const standardChecksUx356=new Map([...standardReviewPendingUx356].filter(([key,attempt])=>attempt.scope===goalKeyUx332&&attempt.state==='check'));
 const goalReadUx332=goalPendingUx332.get(goalKeyUx332);''')
one('  const records=developmentRecords038(allRecords),reviews=new Map(verified.map(v=>[v.standard_id,v.id]));','''  const records=developmentRecords038(allRecords),reviews=new Map(verified.map(v=>[v.standard_id,v.id]));
  for(const [key,attempt] of standardChecksUx356){
   if(standardReviewPendingUx356.get(key)===attempt&&attempt.state==='check')standardReviewPendingUx356.delete(key);
  }''')
one("""    row.append(scheduleButton037(reviewed?'出場条件の確認を取り消す':'地域・カテゴリー等の条件を確認済みにする',async()=>{
     if(!current()||!row.isConnected)return;
     try{
      if(reviewed)await request('/rest/v1/standard_reviews?id=eq.'+encodeURIComponent(reviewed),{method:'DELETE'});
      else await developmentWrite038('standard_reviews',{...identity,standard_id:entry.id});
      if(current())reload();
     }catch(e){if(current())row.append('更新できませんでした。');}
    }));""","""    const key=standardKeyUx356(entry.id),label=reviewed?'出場条件の確認を取り消す':'地域・カテゴリー等の条件を確認済みにする';
    const feedback=scheduleElement037('p');feedback.setAttribute('role','status');feedback.style.fontSize='.95rem';
    const button=scheduleButton037(label,async()=>{
     if(!current()||!row.isConnected||standardReviewPendingUx356.has(key))return;
     const attempt={scope:goalKeyUx332,state:'busy'};
     standardReviewPendingUx356.set(key,attempt);paint();
     try{
      if(reviewed)await request('/rest/v1/standard_reviews?id=eq.'+encodeURIComponent(reviewed),{method:'DELETE'});
      else await developmentWrite038('standard_reviews',{...identity,standard_id:entry.id});
      if(standardReviewPendingUx356.get(key)!==attempt)return;
      attempt.state='check';if(current())reload();
     }catch(e){
      if(standardReviewPendingUx356.get(key)!==attempt)return;
      attempt.state='check';if(current()&&row.isConnected)paint();
     }
    });
    button.style.minHeight='44px';button.dataset.standardReviewUx356='';
    const check=scheduleButton037('最新状態を確認',()=>{if(current()&&row.isConnected)reload();});
    check.style.minHeight='44px';
    function paint(){
     const pending=standardReviewPendingUx356.get(key);
     button.disabled=!!pending;
     button.textContent=pending?'確認処理中・結果未確認':label;
     feedback.hidden=!pending;
     feedback.textContent=pending?'前の操作が未確認です。再送せず、状態を確認してください。':'';
     check.hidden=!pending;
    }
    row.append(button,feedback,check);paint();""")
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
