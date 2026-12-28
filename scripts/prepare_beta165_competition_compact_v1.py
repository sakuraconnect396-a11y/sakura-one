"""Beta164 -> compact competition records UI. No API/schema changes."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'dist'/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='566d52ed51578d23ab4a1d5eeaf3c36da5409ba2998c71b0bb87105660b68e68'
s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
# Keep a single mounted form so closing/reopening cannot discard inputs or in-flight state.
replace('form.append(save,verify,status);root.append(form);\n const scope=JSON.stringify([team,athlete,coach]);',
'''form.append(save,verify,status);
 const entryPanel=document.createElement('details'),entryHeading=document.createElement('summary');
 entryPanel.className='competitionEntry165';entryHeading.textContent=pb?'自己ベストを入力':'新しい競技記録を登録';
 entryPanel.append(entryHeading,form);root.append(entryPanel);
 const scope=JSON.stringify([team,athlete,coach]);''')
replace("let attempt=competitionPending66.get(scope),pending=attempt?.payload??null,phase=pending?'check':'edit',busy=false;",
"let attempt=competitionPending66.get(scope),pending=attempt?.payload??null,phase=pending?'check':'edit',busy=false;\n entryPanel.open=Boolean(pending);if(pending)entryHeading.textContent='登録状況を確認する必要があります';")
# Show the outstanding operation in the summary even when collapsed; never send on toggling.
replace("save.textContent=phase==='retry'?'同じ内容で登録する':saveLabel;\n  verify.hidden=phase!=='check';verify.disabled=waiting;",
"""save.textContent=phase==='retry'?'同じ内容で登録する':saveLabel;
  entryHeading.textContent=waiting?'競技記録を登録中…':phase==='check'?'登録状況を確認する必要があります':phase==='retry'?'登録の再試行が必要です':pb?'自己ベストを入力':'新しい競技記録を登録';
  verify.hidden=phase!=='check';verify.disabled=waiting;""")
# Chart is a separate optional view; leave record history and PB overview at the top.
replace("function appendCompetitionGrowth67(root,rows,truncated=false){const section=document.createElement('section'),heading=document.createElement('h4');heading.textContent='種目別の成長推移';section.append(heading);root.append(section);",
"function appendCompetitionGrowth67(root,rows,truncated=false){const section=document.createElement('details'),heading=document.createElement('summary');section.className='competitionGrowth165';heading.textContent='種目別の成長推移・PB更新履歴';section.append(heading);root.append(section);")
# Remove repetitive text while retaining the PB validity caveat in overview and chart.
replace("  const note=document.createElement('p');note.textContent='PB候補は閲覧できる全期間の公式・承認済記録から暫定集計。種目別の風条件・規格の確認は未実装です。';root.prepend(note);\n", "")
# More natural count labels; duplicate names still have disambiguating details.
replace("+'名が一致（全'+competitionAthletes56.length.toLocaleString('ja-JP')+'名）'", "+'名を表示（全'+competitionAthletes56.length.toLocaleString('ja-JP')+'名）'")
replace('</head>', '''<style id="competitionCompact165">
#cloud20 :is(.competitionEntry165,.competitionGrowth165){margin:10px 0;border:1px solid #ead0df;border-radius:12px;background:#fff0f6;min-width:0;overflow:hidden}
#cloud20 :is(.competitionEntry165,.competitionGrowth165)>summary{padding:12px 10px;min-height:44px;box-sizing:border-box;background:#fae9f1;color:#841344;font-weight:700;overflow-wrap:anywhere;cursor:pointer}
#cloud20 .competitionEntry165>form{margin:0;padding:10px;min-width:0}
#cloud20 .competitionEntry165>form>h4:first-child{display:none}
#cloud20 .competitionGrowth165>select{margin:10px;max-width:calc(100% - 20px);box-sizing:border-box}
#cloud20 .competitionGrowth165>div,#cloud20 .competitionGrowth165>p{padding:0 10px;min-width:0;overflow-wrap:anywhere}
</style></head>''')
replace('更新164','更新165')
p.write_text(s)
