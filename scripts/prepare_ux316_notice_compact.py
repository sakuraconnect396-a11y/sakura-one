"""Review-only: fold older read notifications while preserving all fetched unread."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1])
index=root/'index.html'
module=root/'parent-inbox-307.mjs'
dest=root/'parent-inbox-ux316.mjs'
EXPECTED={
 index:'96ba9bbe32ff84af71034439b2a66abf485c11b6fcea7da89129dc1c6b28da1d',
 module:'3a0d8937b405dfbaca74c18f8cb38d457529fb64eecc62af8cb0783c4f5d7abe',
}
for p,digest in EXPECTED.items():
 if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise ValueError('Unexpected review baseline: '+p.name)
if dest.exists():raise ValueError('Existing candidate module; use a fresh review directory')
def replace(s,a,b):
 if s.count(a)!=1:raise ValueError(('Unexpected anchor',a[:100],s.count(a)))
 return s.replace(a,b)
x=index.read_text()
x=replace(x,' const expandedNotices237=new Set();',' const expandedNotices237=new Set(),olderReadUx316={expanded:false};')
x=replace(x,'focusMore,expandedNotices237,unreadOnly:','focusMore,expandedNotices237,olderReadUx316,unreadOnly:')
x=replace(x,'rows.push(...page);nextExpected=next[pageSize]||null;moreLoading=false;','rows.push(...page);nextExpected=next[pageSize]||null;moreLoading=false;olderReadUx316.expanded=true;')
x=replace(x,"import('./parent-inbox-307.mjs')","import('./parent-inbox-ux316.mjs')")
s=module.read_text()
s=replace(s,'  let filter, applyFilter;','''  // Presentation state is shared only within this verified load; no storage.
  const older=state.olderReadUx316||{expanded:false};
  let focusPin=state.focusId||null;
  let filter, applyFilter, fold;''')
s=replace(s,'''    status.hidden=true;
    applyFilter=()=>{
      const unread=cards.filter(({row})=>!row.read_at).length;
      for(const {row,card} of cards)card.hidden=filter.checked&&!!row.read_at&&!state.expandedNotices237?.has(row.id);
      filterStatus.textContent=filter.checked
        ? ('取得済み'+state.rows.length+'件のうち、未読は'+unread+'件です。'+(!unread?(hasMore?' 過去の通知に未読がある場合があります。下のボタンで確認してください。':' 既読の通知を見るには「未読だけ表示」を外してください。'):''))
        : (state.rows.length+'件を新しい順に表示しています。'+'（未読 '+unread+'件）');
    };
    filter.onchange=()=>{setUnreadOnly?.(filter.checked);applyFilter();};''','''    status.hidden=true;
    fold=append(root,'button');fold.type='button';fold.className='soft';
    fold.dataset.noticeOlderUx316='';fold.style.minHeight='44px';
    fold.onclick=()=>{older.expanded=!older.expanded;focusPin=null;applyFilter();};
    applyFilter=()=>{
      const unread=cards.filter(({row})=>!row.read_at).length;
      let foldable=0,shown=0;
      for(const [index,{row,card}] of cards.entries()){
        const open=state.expandedNotices237?.has(row.id);
        const canFold=index>=10&&!!row.read_at&&!open&&row.id!==focusPin;
        if(canFold)foldable++;
        // Do not fold unread or an open/focused confirmed read. The unread
        // filter keeps its original behavior, regardless of this disclosure.
        card.hidden=filter.checked?(!!row.read_at&&!open):(!older.expanded&&canFold);
        if(!card.hidden)shown++;
      }
      fold.hidden=filter.checked||foldable===0;
      fold.setAttribute('aria-expanded',String(older.expanded));
      fold.textContent=(older.expanded?'前の既読通知をまとめる':'前の既読通知を表示')+'（'+foldable+'件）';
      filterStatus.textContent=filter.checked
        ? ('取得済み'+state.rows.length+'件のうち、未読は'+unread+'件です。'+(!unread?(hasMore?' 過去の通知に未読がある場合があります。下のボタンで確認してください。':' 既読の通知を見るには「未読だけ表示」を外してください。'):''))
        : ('表示中'+shown+'件'+(shown<state.rows.length?'（取得済みの未読はすべて表示）':''));
    };
    filter.onchange=()=>{setUnreadOnly?.(filter.checked);applyFilter();};''')
# All checks and patch construction completed before writing either artifact.
dest.write_text(s)
index.write_text(x)
print('index',hashlib.sha256(index.read_bytes()).hexdigest())
print('module',hashlib.sha256(dest.read_bytes()).hexdigest())
