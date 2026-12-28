from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
s=(root/'index.html').read_text()
helper=s[s.index('function makeupStatus82('):s.index('function appendMakeup50(')]+s[s.index('function makeupCoachEventLabel83('):s.index('async function loadMakeup50(')]
html='''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>SAKURA ONE｜コーチの振替申請確認</title><style>
*{box-sizing:border-box}body{font:1rem/1.5 system-ui,sans-serif;background:#fff5f8;color:#30252c;padding:16px;margin:0;overflow-wrap:anywhere}main{max-width:520px;margin:auto}h1{font-size:1.3rem;color:#92043f}.notice{background:#fff0d7;border-radius:12px;padding:12px}.item{border:1px solid #edcbd8;border-radius:12px;background:white}button{font:inherit;width:100%;min-height:44px;border:1px solid #edcbd8;border-radius:8px;padding:8px;background:#a90b4d;color:white;margin-top:6px}button:disabled{opacity:.5}
</style></head><body><main><h1>振替申請の確認</h1><p class="notice">コーチ画面の架空デモ。実際の承認・送信はされません。</p><p id="count">承認待ち 1件</p><div id="cards"></div></main><script>'''+helper+'''
const events=new Map([['source',{event_date:'2026-12-20',start_time:'10:00',calendar_location_id:'s',title:'定例練習',location:'駒沢'}],['target',{event_date:'2026-12-26',start_time:'16:00',calendar_location_id:'y',title:'定例練習',location:'小机'}]]),sites=new Map([['s','世田谷'],['y','新横浜']]);
const row={id:'r',source_event_id:'source',target_event_id:'target',status:'pending'};let phase='pending',intended='approved';const list=document.querySelector('#cards');
function render(){const card=makeupHistoryCard82(row,events,e=>makeupCoachEventLabel83(e,sites)),name=document.createElement('h4');name.textContent='架空選手 A';card.prepend(name);
 const status=document.createElement('p');status.setAttribute('role','status');card.append(status);
 const action=(label,fn)=>{const b=document.createElement('button');b.type='button';b.textContent=label;b.onclick=fn;card.append(b);};
 if(phase==='pending'){action('承認',()=>{intended='approved';phase='unknown';render();});action('見送り',()=>{intended='rejected';phase='unknown';render();});}
 if(phase==='unknown'){status.textContent='処理結果を確認できません。再送せず、処理状況を確認してください。';action('処理状況を確認する',()=>{phase='confirmed';row.status=intended;render();});}
 if(phase==='confirmed'){status.textContent='最新の処理状況：'+makeupCoachDecisionLabel83(row.status);document.querySelector('#count').textContent='承認待ち 0件 ／ 確認した処理 1件';}
 list.replaceChildren(card);}
render();
</script></body></html>'''
(root/'demo-coach-makeup-v1.html').write_text(html)
