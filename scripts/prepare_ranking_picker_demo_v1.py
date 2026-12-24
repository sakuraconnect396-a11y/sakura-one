from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve()
s=(root/'index.html').read_text()
start=s.index('<fieldset id="rankingPickerV1">')
markup=s[start:s.index('</fieldset>',start)+11]
helper=s[s.index('function mountRankingAthletePickerV1('):s.index('let rankingBusy41=')]
css=s[s.index('<style id="ranking-cards-v1-style">'):s.index('</style>',s.index('<style id="ranking-cards-v1-style">'))+8]
html="""<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex"><title>SAKURA ONE 練習量ランキング・選手選択</title><style>*{box-sizing:border-box}body{margin:0;padding:16px;background:#fff5f8;color:#32232c;font-family:system-ui,sans-serif;line-height:1.45;overflow-wrap:anywhere}main{max-width:520px;margin:auto}header{display:flex;align-items:center;gap:8px}header img{width:48px}h1{font-size:1.3rem;color:#a30b4c}fieldset{margin:0;border:1px solid #edcbd8;border-radius:14px;background:white;padding:.7rem;min-width:0}legend{font-weight:bold}p{margin:.55rem 0}label,input{display:block}input[type=search]{width:100%;min-height:44px;border:1px solid #e8c9d6;border-radius:8px;padding:.5rem;font:inherit}button{min-height:44px;font:inherit;border:0;border-radius:8px;background:#a90b52;color:white;padding:.4rem}.soft{background:#f5e1eb;color:#8c1749}button:disabled{opacity:.5}.demo-note{background:#fff0d1;padding:.7rem;border-radius:12px}.track{background:white;border-radius:12px;border:1px solid #ecdbe3;padding:12px;margin-top:.6rem}</style>"""+css+"""</head><body><main><header><img src="sakura-one-logo-transparent.png" alt=""><h1>練習量ランキング</h1></header><p class="demo-note">架空の選手1,003人で検索・複数選択を確認できます。実際のデータは変更されません。</p>"""+markup+"""<button type="button" id="run" disabled style="width:100%;margin-top:.75rem">選択した選手を確認</button><div id="out" role="status"></div></main><script>"""+helper+"""
const rows=Array.from({length:1003},(_,i)=>({id:String(i+1),name:i<2?'架空 同姓同名':'架空選手'+String(i+1).padStart(4,'0'),grade:i%2?'高校2年':'中学1年',event:i%2?'短距離':'中長距離'}));
const run=document.getElementById('run'),out=document.getElementById('out');
const picker=mountRankingAthletePickerV1(document.getElementById('rankingPickerV1'),{onSelection:()=>{run.disabled=!picker.ids().length;out.replaceChildren();}});
picker.setRows(rows);
run.onclick=()=>{out.replaceChildren();const title=document.createElement('p');title.textContent='集計対象：'+picker.ids().length+'人（架空）';out.append(title);const byId=new Map(rows.map(r=>[r.id,r]));for(const id of picker.ids().slice(0,50)){const p=document.createElement('p'),r=byId.get(id);p.textContent=r.name+' ／ '+r.grade+' ／ '+r.event;out.append(p);}if(picker.ids().length>50)out.append(document.createTextNode('ほか '+(picker.ids().length-50)+'人'));};
</script></body></html>"""
(root/'demo-ranking-picker-v1.html').write_text(html)
