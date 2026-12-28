"""β211 -> β212: clarify partial notice counts, focus newly visible unread."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]);p=root/'index.html';old=root/'parent-inbox-v1.mjs'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='96c720d0b187d41af49311cbda4d6eefe5ce71a607b6b2d4e8b9cbf741a762b3'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='f8e5f5d1b5de2813747f462a9b16c148d699b9f203461dd4b7b2a0b700a6f238'
page=p.read_text().replace('（更新211）','（更新212）').replace("import('./parent-inbox-v1.mjs')","import('./parent-inbox-212.mjs')")
def rep(s,a,b):
 assert s.count(a)==1,(a[:100],s.count(a))
 return s.replace(a,b)
page=rep(page,"const draw=(focusId)=>{\n  if(!visible())return;\n  const unread=rows.filter(x=>!x.read_at).length;count.textContent=unread?'（表示中の通知に未読 '+unread+'件）':'';","""const draw=(focusId,focusMore=false)=>{
  if(!visible())return;
  const unread=rows.filter(x=>!x.read_at).length;
  count.textContent=rows.length?'（取得済み '+rows.length+'件・未読 '+unread+'件'+(nextExpected?'／過去未確認':'')+'）':'';""")
page=rep(page,"{kind:'ready',rows,focusId,unreadOnly:parentInboxFilterV1.unreadOnly","{kind:'ready',rows,focusId,focusMore,unreadOnly:parentInboxFilterV1.unreadOnly")
page=rep(page,"confirm(checked);rows=rows.map(row=>row.id===id?{...row,read_at:checked[0].read_at}:row);draw(id);return true;","""confirm(checked);const index=rows.findIndex(row=>row.id===id);
   rows=rows.map(row=>row.id===id?{...row,read_at:checked[0].read_at}:row);
   const nextUnread=rows.slice(index+1).find(row=>!row.read_at)||rows.slice(0,index).reverse().find(row=>!row.read_at);
   draw(parentInboxFilterV1.unreadOnly?(nextUnread?.id||null):id,parentInboxFilterV1.unreadOnly&&!nextUnread);return true;""")
page=rep(page,"moreLoading=false;draw(page[0]?.id);","""moreLoading=false;
   const first=page.find(row=>!parentInboxFilterV1.unreadOnly||!row.read_at);
   draw(first?.id,!first);""")
s=old.read_text()
s=rep(s,"  const cards=[];","  const hasMore=state.hasMore??state.rows.length===50;\n  const cards=[];")
s=rep(s,"? (unread ? '表示中の通知に未読が'+unread+'件あります。' : '表示中の通知に未読はありません。既読の通知を見るには「未読だけ表示」を外してください。')\n        : (state.rows.length+'件を新しい順に表示しています。'+(unread?'（未読 '+unread+'件）':''));","""? ('取得済み'+state.rows.length+'件のうち、未読は'+unread+'件です。'+(!unread?(hasMore?' 過去の通知に未読がある場合があります。下のボタンで確認してください。':' 既読の通知を見るには「未読だけ表示」を外してください。'):''))
        : (state.rows.length+'件を新しい順に表示しています。'+'（未読 '+unread+'件）');""")
s=rep(s,"  if(state.hasMore??state.rows.length===50){\n    append(root,'p','表示対象は取得済みの通知です。過去の通知は追加で読み込めます。');\n    const more=append(root,'button',","""  let more;
  if(hasMore){
    append(root,'p','件数は取得済みの範囲です。過去の通知は追加で確認できます。');
    more=append(root,'button',""")
s=rep(s,"  if(state.focusId)(focusHeading||filter||refresh)?.focus();","""  if(state.focusId||state.focusMore)(focusHeading||(state.focusMore&&more)||filter||refresh)?.focus();""")
(root/'parent-inbox-212.mjs').write_text(s)
p.write_text(page)
