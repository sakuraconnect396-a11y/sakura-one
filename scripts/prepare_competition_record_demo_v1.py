"""Generate a login-free sample using the exact UI helpers from index.html."""
from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
source=(root/'index.html').read_text()
helpers=source[source.index('function competitionRecordDateV1('):source.index('function competitionGrowth67(')]
helpers+=source[source.index('function formatResult56('):source.index('let competitionAthletes56=')]
html='''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<title>SAKURA ONE｜競技記録の表示例</title><style>
*{box-sizing:border-box}body{font-family:system-ui,sans-serif;background:#fff5f8;color:#30252c;line-height:1.5;padding:16px;margin:0;overflow-wrap:anywhere}main{max-width:500px;margin:auto}h1{font-size:1.35rem;color:#93043e}h2{font-size:1.1rem}.notice{background:#fff0d7;border-radius:12px;padding:12px}.item{border:1px solid #edcbd8;border-radius:12px;background:white}.muted{color:#635760;font-size:.9rem}p{margin:.6rem 0}header{display:flex;align-items:center;gap:10px}header img{width:52px;height:auto}strong{color:#30252c}
</style></head><body><main><header><img src="sakura-one-logo-transparent.png" alt=""><h1>競技記録の表示例</h1></header>
<p class="notice">すべて架空の記録です。ログインや記録の保存・送信はありません。選手・保護者・コーチ共通の表示例です。</p>
<h2>競技記録</h2><div id="records"></div></main><script>'''+helpers+'''
const sample=[
 {id:'sim1',event:'1500m',result_value:250.92,result_unit:'seconds',competition_date:'2026-12-20',competition_name:'架空の冬季陸上記録会',official:true,approval_status:'approved',wind:null},
 {id:'sim2',event:'100m',result_value:12.33,result_unit:'seconds',competition_date:'2026-12-19',competition_name:'架空の短距離記録会',official:true,approval_status:'approved',wind:0},
 {id:'sim3',event:'走幅跳',result_value:4.85,result_unit:'meters',competition_date:'2026-12-18',competition_name:'架空の跳躍記録会',official:true,approval_status:'pending',wind:-0.5},
 {id:'sim4',event:'800m',result_value:125.11,result_unit:'seconds',competition_date:'2026-12-17',competition_name:'架空の練習記録',official:false,approval_status:'approved',wind:null}
];
document.querySelector('#records').append(...sample.map(competitionRecordCardV1));
</script></body></html>'''
(root/'demo-competition-record-cards-v1.html').write_text(html)
