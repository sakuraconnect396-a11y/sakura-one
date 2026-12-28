"""Build a login-free synthetic picker using the same live picker functions."""
from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
s=(root/'index.html').read_text()
helpers=s[s.index('let competitionAthletes56=[];'):s.index('function clearCompetition56(){')]
controls=s[s.index('<label>選手名で検索<input id="competitionAthleteSearch56"'):s.index('<div id="competitionPB56"')]
handlers=s[s.index("$('competitionAthleteSearch56').addEventListener('input'"):s.index('async function attachCompetitionDecision56')].replace('loadCompetitionSelection56();','showSelection();')
html='''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>SAKURA ONE｜競技記録・選手検索</title><style>
*{box-sizing:border-box}body{font-family:system-ui,sans-serif;background:#fff5f8;color:#30252c;line-height:1.5;padding:16px;margin:0;overflow-wrap:anywhere}main{max-width:500px;margin:auto}h1{font-size:1.3rem;color:#93043e}label{display:block;margin:.8rem 0}input,select,button{font:inherit;min-height:44px;max-width:100%;padding:8px;border:1px solid #e7b5c8;border-radius:10px;background:white;color:#30252c}input,select{display:block;width:100%}button{background:#fce9f2;color:#a00047}button:disabled{opacity:.5}.notice{background:#fff0d7;border-radius:12px;padding:12px}.muted{color:#635760;font-size:.95rem}#selectedDemo{padding:12px;background:white;border-radius:12px}
</style></head><body><main><h1>競技記録・自己ベスト</h1><p class="notice">コーチ画面の選手検索の例です。1,003名の架空選手のみ。ログイン・送信はありません。</p><p>「架空 A」「1001」などを検索してみてください。</p>'''+controls+'''<div id="selectedDemo" role="status">選手を選択してください。</div></main><script>const $=id=>document.getElementById(id);'''+helpers+'''
function showSelection(){const selected=competitionAthletes56.find(a=>a.id===$('competitionAthlete56').value);$('selectedDemo').textContent=selected?'選んだ選手の競技記録：'+selected.label+'（架空の表示例）':'選手を選択してください。';}
const synthetic=Array.from({length:1001},(_,i)=>({id:'p'+(i+1),name:'架空選手'+String(i+1).padStart(4,'0')}));
synthetic.push({id:'a',name:'架空 Ａ',grade:'中1',event:'800m'},{id:'b',name:'架空A',grade:'高2',event:'1500m'});
competitionAthletes56=competitionPickerRows56(synthetic);$('competitionAthleteSearch56').disabled=false;$('competitionAthlete56').disabled=false;renderCompetitionPicker56();
'''+handlers+'''</script></body></html>'''
(root/'demo-competition-picker-v1.html').write_text(html)
