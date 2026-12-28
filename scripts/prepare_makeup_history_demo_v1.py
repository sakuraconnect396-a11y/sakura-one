from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
s=(root/'index.html').read_text()
helper=s[s.index('function makeupStatus82('):s.index('function appendMakeup50(')]
html='''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>SAKURA ONE｜振替申請の履歴</title><style>
*{box-sizing:border-box}body{font:1rem/1.5 system-ui,sans-serif;background:#fff5f8;color:#30252c;padding:16px;margin:0;overflow-wrap:anywhere}main{max-width:520px;margin:auto}h1{font-size:1.3rem;color:#92043f}h2{font-size:1.1rem}.notice{background:#fff0d7;border-radius:12px;padding:12px}.item{border:1px solid #edcbd8;border-radius:12px;background:white}button{font:inherit;width:100%;min-height:44px;border:1px solid #edcbd8;border-radius:8px;padding:8px;background:#a90b4d;color:white}
</style></head><body><main><h1>振替申請の履歴</h1><p class="notice">すべて架空の練習予定です。ログインや実際の申請はありません。</p>
<div id="result" role="status">申請結果を確認できませんでした。再送せず、申請状況を確認してください。</div><button id="verify" type="button">申請状況を確認する</button><h2>申請履歴</h2><div id="history"></div></main><script>'''+helper+'''
const events=new Map([['source',{date:'12月20日（日）',time:'10:00',loc:'世田谷',title:'定例練習'}],['target',{date:'12月26日（土）',time:'16:00',loc:'新横浜',title:'定例練習'}],['oldsource',{date:'12月13日（日）',time:'10:00',loc:'世田谷',title:'定例練習'}],['oldtarget',{date:'12月19日（土）',time:'16:00',loc:'新横浜',title:'定例練習'}]]);
const label=e=>[e.date,e.time,e.loc,e.title].join(' ／ '),old={id:'old',source_event_id:'oldsource',target_event_id:'oldtarget',status:'approved'},next={id:'new',source_event_id:'source',target_event_id:'target',status:'pending'},attempt={source:'source',target:'target',known:new Set(['old']),returnedId:null};
const list=document.querySelector('#history');list.append(makeupHistoryCard82(old,events,label));
document.querySelector('#verify').onclick=()=>{const match=makeupMatched82(attempt,[next,old]);if(match){list.replaceChildren(makeupHistoryCard82(next,events,label),makeupHistoryCard82(old,events,label));document.querySelector('#result').textContent='申請を確認しました。'+makeupStatus82(match.status)+'。';document.querySelector('#verify').hidden=true;}};
</script></body></html>'''
(root/'demo-makeup-history-v1.html').write_text(html)
