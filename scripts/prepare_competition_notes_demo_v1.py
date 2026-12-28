"""Demo of existing competition notes field using exact shared card helper."""
from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
s=(root/'index.html').read_text()
helpers=s[s.index('function competitionRecordDateV1('):s.index('function competitionGrowth67(')]+s[s.index('function formatResult56('):s.index('let competitionAthletes56=')]
html='''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>SAKURA ONE｜競技記録の備考</title><style>
*{box-sizing:border-box}body{font:1rem/1.5 system-ui,sans-serif;background:#fff5f8;color:#30252c;padding:16px;margin:0;overflow-wrap:anywhere}main{max-width:520px;margin:auto}h1{font-size:1.3rem;color:#92043f}h2{font-size:1.1rem}.notice{background:#fff0d7;border-radius:12px;padding:12px}.item{border:1px solid #edcbd8;border-radius:12px;background:white}select,textarea,button{font:inherit;width:100%;min-height:44px;border:1px solid #edcbd8;border-radius:8px;padding:8px;background:white;color:#30252c}button{margin-top:8px;background:#a90b4d;color:white}label{display:block;margin-top:12px}
</style></head><body><main><h1>競技記録の備考</h1><p class="notice">すべて架空データです。ログイン・保存・送信はありません。</p>
<label>画面の切り替え<select id="role"><option value="athlete">選手本人</option><option value="coach">コーチ</option><option value="parent">保護者（従来表示）</option></select></label>
<section id="entry"><label>備考（任意）<textarea id="note" rows="3" maxlength="500" placeholder="レースの振り返りや記録の補足など"></textarea></label><button type="button" id="preview">表示例を更新</button></section><h2>競技記録</h2><div id="records"></div></main><script>'''+helpers+'''
const row={id:'sim',event:'1500m',result_value:250.92,result_unit:'seconds',competition_date:'2026-12-20',competition_name:'架空の冬季陸上記録会',official:true,approval_status:'approved',wind:null,notes:'前半は落ち着いて走れた。\\n次はラスト200mを意識したい。'};
const $=id=>document.getElementById(id);$('note').value=row.notes;
function draw(){const own=$('role').value!=='parent';$('entry').hidden=!own;$('records').replaceChildren(competitionRecordCardV1(row,own));}
$('role').onchange=draw;$('preview').onclick=()=>{row.notes=$('note').value;draw();};draw();
</script></body></html>'''
(root/'demo-competition-notes-v1.html').write_text(html)
