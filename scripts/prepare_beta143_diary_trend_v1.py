"""Exact beta142, add selected athlete diary trend using existing scoped REST/RPC."""
from pathlib import Path
import hashlib,sys,shutil
root=Path(__file__).resolve().parents[1];dist=Path(sys.argv[1])/'dist'
for f,d in {'index.html':'c7fcfac5f224b54024f214fd2b009558c5575f91ba0581d9dde257fd91fbad0d','sw.js':'47e897aa6075d1b0065a2d91d04fce280911f4db6e8a7eed88efd3fc2615b579'}.items():
 assert hashlib.sha256((dist/f).read_bytes()).hexdigest()==d,f
p=dist/'index.html';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
replace("const planned=document.createElement('section'),history=document.createElement('section'),condition=document.createElement('section');if(recordMode)root.append(history);else root.append(planned,condition,history);","""const planned=document.createElement('section'),history=document.createElement('section'),condition=document.createElement('section'),trend=document.createElement('section');
 if(recordMode)root.append(trend,history);else root.append(planned,condition,history);
 if(recordMode){
  trend.textContent='集計の準備中…';
  let opening=false;
  view.ensureTrend=()=>{
   if(!current())return;
   if(view.trend){view.trend.reload();return;}
   if(opening)return;opening=true;
   void import('./coach-diary-trend-v143.mjs').then(({mountCoachDiaryTrend143})=>{
    if(current())view.trend=mountCoachDiaryTrend143(trend,{request,team,athlete:athlete.id,user:uid,today:trainingToday039(),current});
   }).catch(()=>{if(current())trend.textContent='集計を読み込めません。日誌を開き直してください。';}).finally(()=>{opening=false;});
  };
  view.ensureTrend();
 }""")
replace("const refresh=scheduleButton037('日誌を再取得',()=>loadHistory(false));refresh.style.minHeight='44px';","const refresh=scheduleButton037('日誌を再取得',()=>{if(recordMode)view.ensureTrend?.();loadHistory(false);});refresh.style.minHeight='44px';")
replace("const denied=()=>{if(!attached())return;seq++;busy=false;list.inert=false;reset();sync();","const denied=()=>{if(!attached())return;view.trend?.pause();seq++;busy=false;list.inert=false;reset();sync();")
replace("const refreshAfterSave=()=>{if(!attached())return;if(current())loadHistory(false);","const refreshAfterSave=()=>{if(!attached())return;if(current()){view.ensureTrend?.();loadHistory(false);}")
replace("view.pause=()=>{\n  view.revision++;seq++;busy=false;list.inert=false;","view.pause=()=>{\n  view.trend?.pause();view.revision++;seq++;busy=false;list.inert=false;")
replace("const root=$('diaryHistory132');root.replaceChildren();root.individualHistoryV1=null;","const root=$('diaryHistory132');root.individualHistoryV1?.trend?.dispose();root.replaceChildren();root.individualHistoryV1=null;")
replace("root.replaceChildren();root.individualHistoryV1=null;diaryRoster132=[];picker.replaceChildren();","root.individualHistoryV1?.trend?.dispose();root.replaceChildren();root.individualHistoryV1=null;diaryRoster132=[];picker.replaceChildren();")
replace("root.individualHistoryV1=null;root.replaceChildren();\n if(a)void loadIndividual54", "root.individualHistoryV1?.trend?.dispose();root.individualHistoryV1=null;root.replaceChildren();\n if(a)void loadIndividual54")
replace("if(root.querySelector('[data-coach-correction-v1],[data-coach-comment-v1]')&&canReviewDiary132())return;","if(root.querySelector('[data-coach-correction-v1],[data-coach-comment-v1]')&&canReviewDiary132()){root.individualHistoryV1?.ensureTrend?.();return;}")
replace("else{diaryGeneration39++;diaryRoster132=[];root.individualHistoryV1=null;root.replaceChildren();","else{diaryGeneration39++;diaryRoster132=[];root.individualHistoryV1?.trend?.dispose();root.individualHistoryV1=null;root.replaceChildren();")
replace("const other=tab==='manage',admin=tab==='admin';manage.dataset.cloudTab=tab;","const other=tab==='manage',admin=tab==='admin';manage.dataset.cloudTab=tab;\n if(tab!=='records')$('diaryHistory132').individualHistoryV1?.trend?.pause();")
# Resume visible scope after layout/hiding changes have been applied.
replace("renderRecordQuickV1(tab,coach);\n $('recordQuickV1').after", "renderRecordQuickV1(tab,coach);\n if(tab==='records'&&$('diary39').open)$('diaryHistory132').individualHistoryV1?.ensureTrend?.();\n $('recordQuickV1').after")
replace('更新142','更新143')
replace('</head>','''<style>
.trend143{border:1px solid #e8dce2;border-radius:14px;background:#fff;padding:10px;margin:12px 0;min-width:0;overflow-wrap:anywhere}
.trend143 h4{font-size:1.06rem;color:#841b48;margin:0 0 8px}.trend143 p{font-size:.85rem;line-height:1.5;margin:5px 0;color:#65545f}
.trend143-kind,.trend143-actions{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:8px 0}.trend143 button{min-height:44px;white-space:normal;font-size:.84rem;margin:0;border-radius:10px;padding:6px;border:1px solid #e7d3dc;background:#fff1f6;color:#841b48;font-weight:650}
.trend143 button[aria-pressed=true]{background:#a50f50;color:white}.trend143 button:disabled{opacity:.5}
.trend143-period{display:grid;grid-template-columns:44px minmax(0,1fr) 44px;gap:4px;align-items:center}.trend143-date{text-align:center;font-weight:700;font-variant-numeric:tabular-nums}
.trend143-cards{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;margin:8px 0}.trend143-cards>div{padding:9px 7px;background:#faf3f7;border:1px solid #ecdde4;border-radius:10px;min-width:0;display:grid;gap:4px}
.trend143-cards>div:last-child{grid-column:1/-1}.trend143-cards small{font-size:.75rem;line-height:1.35;color:#67535e}.trend143-cards strong{font-size:1.1rem;color:#8a204b;line-height:1.25;font-variant-numeric:tabular-nums}
.trend143-grid{border:1px solid #e7dbe2;border-radius:10px;min-width:0;overflow:hidden}.trend143-row{display:grid;grid-template-columns:minmax(46px,.8fr) minmax(0,1fr) minmax(0,1fr);align-items:center;gap:5px;padding:6px;border-bottom:1px solid #eee5ea;font-size:.72rem;line-height:1.25;font-variant-numeric:tabular-nums}.trend143-head{background:#faf0f5;color:#84204a;font-weight:700;position:relative}.trend143-scroll{max-height:360px;overflow-y:auto;overscroll-behavior:contain}.trend143-row:last-child{border-bottom:0}.trend143-today{background:#fff4f8}.trend143-today>span:first-child{font-weight:700;color:#a10f4c}.trend143-cell{min-width:0;display:grid;gap:4px}.trend143-cell small{font-size:.63rem;color:#856c79}.trend143-track{height:5px;border-radius:5px;background:#f0e9ed;overflow:hidden}.trend143-track i{height:100%;background:#2d836a;display:block;border-radius:5px}.trend143-fatigue .trend143-track i{background:#a63f77}
</style></head>''')
p.write_text(s)
shutil.copyfile(root/'coach-diary-trend-v143.mjs',dist/'coach-diary-trend-v143.mjs')
