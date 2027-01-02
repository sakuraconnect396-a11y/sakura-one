"""Keep actual diary content readable on constrained, enlarged mobile layouts."""
from pathlib import Path
from hashlib import sha256
import sys

p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='ecf0ad583bc0dad5b89b88c2773cc3cbf50a0eb6c853ec711d31014392fe047c':
 raise ValueError('Unexpected UX349 baseline; review integration first')
x=raw.decode()
def one(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor',a[:100],x.count(a)))
 x=x.replace(a,b,1)
one('<style id="parentJointUx315Style">','''<style id="diarySheetUx350Style">
/* Actual diary rows only; the independently reviewed team plan has its own layout. */
#cloud20 [data-diary-sheet-ux350]{container-type:inline-size;container-name:diary-sheet-ux350}
@container diary-sheet-ux350 (max-width:13.5rem){
 #cloud20 [data-diary-sheet-ux350="calendar"] .diary-sheet-head134{grid-template-columns:2.3rem minmax(0,1fr) 2.6rem}
 #cloud20 [data-diary-sheet-ux350="calendar"] .athlete-daily-row-v1{grid-template-columns:2.3rem minmax(0,1fr)}
 #cloud20 [data-diary-sheet-ux350="calendar"] .diary-sheet-columns134{grid-template-columns:minmax(0,1fr) 2.6rem}
 #cloud20 [data-diary-sheet-ux350="history"] .diary-sheet-head134,
 #cloud20 [data-diary-sheet-ux350="history"] .diary-sheet-with-date134{grid-template-columns:min(2.7rem,28%) minmax(0,1fr) min(2.6rem,30%)}
 #cloud20 [data-diary-sheet-ux350] .diary-sheet-metric134{padding-inline:3px;overflow-wrap:anywhere}
 #cloud20 [data-diary-sheet-ux350] .diary-sheet-date134{padding-inline:3px}
}
</style>
<style id="parentJointUx315Style">''')
one("logMonthPanel.toggleAttribute('data-daily-plan-team-ux343',teamWide);","""logMonthPanel.toggleAttribute('data-daily-plan-team-ux343',teamWide);
  if(teamWide)delete logMonthPanel.dataset.diarySheetUx350;
  else logMonthPanel.dataset.diarySheetUx350='calendar';""")
one("list.classList.add('diary-sheet-list134');history.append(guide,monthFilter.root,status,refresh,diarySheetHeader134(),list,more);","""list.classList.add('diary-sheet-list134');history.dataset.diarySheetUx350='history';history.append(guide,monthFilter.root,status,refresh,diarySheetHeader134(),list,more);""")
one("history.classList.add('diary-sheet-list134');section.append(summary,past,historyGuide,monthFilter.root,status,retry,diarySheetHeader134(),history,more,statsPanel);","""history.classList.add('diary-sheet-list134');section.dataset.diarySheetUx350='history';section.append(summary,past,historyGuide,monthFilter.root,status,retry,diarySheetHeader134(),history,more,statsPanel);""")
# Permit a wrap before pace units instead of splitting "km" across lines.
one("const time=scheduleElement037('span',diaryDisplayTimes264(row)||'—');time.className='sheet-text134';metrics.append(time);", """const time=scheduleElement037('span');time.className='sheet-text134';
  const rawTime=diaryDisplayTimes264(row)||'—';
  const pieces=rawTime.length<=100?rawTime.split(/(?=[/／](?:km|m)\\b)/i):[rawTime];
  for(const [i,piece] of pieces.entries()){if(i)time.append(document.createElement('wbr'));time.append(document.createTextNode(piece));}
  metrics.append(time);""")
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
