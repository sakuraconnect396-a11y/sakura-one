"""Exact β266 → β267: goal/growth before secondary tools, no data or permission change."""
import sys,hashlib
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='f9eec152fbb75ee3087dbd5aaf493113fde32add6c0d0e3114d1ae2f81668e14'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a))
 x=x.replace(a,b)
# Use native disclosure: unchanged form, saved settings, handlers and permissions.
rep(" const heading=scheduleElement037('h3','ペース計算・通過タイム');"," const heading=scheduleElement037('summary','ペース計算・通過タイム');")
rep(" const pace=document.createElement('section'),managed=document.createElement('section');"," const pace=document.createElement('details'),managed=document.createElement('section');\n pace.setAttribute('data-pace-tool267','');")
rep('</style><style id="homePriority266Style">','''</style><style id="developmentPriority267Style">
#development038 details[data-pace-tool267]{margin:10px 0;padding:0 10px;background:#f8eaf1;border:1px solid #e3c4d2;border-radius:12px;min-width:0}
#development038 details[data-pace-tool267]>summary{min-height:44px;box-sizing:border-box;padding:11px 4px;color:#8e1748;font-size:1rem;font-weight:650;overflow-wrap:anywhere;line-height:1.4}
</style><style id="homePriority266Style">''')
# Explicit parent role only. No inferred access, no change to readHealth or other queries.
rep("loadDevelopmentAthlete038(display,t,selected,coach,alive,canJump?null:summary,healthView);","loadDevelopmentAthlete038(display,t,selected,coach,alive,canJump?null:summary,healthView,memberRole==='parent');")
rep("async function loadDevelopmentAthlete038(root,team,athlete,coach,current,summary,healthView){","async function loadDevelopmentAthlete038(root,team,athlete,coach,current,summary,healthView,parentGrowth267=false){")
rep("const reload=()=>loadDevelopmentAthlete038(root,team,athlete,coach,current,summary,healthView);","const reload=()=>loadDevelopmentAthlete038(root,team,athlete,coach,current,summary,healthView,parentGrowth267);")
rep("  appendReport038(root,logs,records,attendance,goals,standards,athlete,reviews,team,current);","  appendReport038(root,logs,records,attendance,goals,standards,athlete,reviews,team,current);\n  if(parentGrowth267)goalBox.after(root.lastElementChild);")
rep('更新266','更新267')
p.write_text(x)
