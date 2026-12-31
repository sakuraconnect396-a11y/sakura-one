"""Review-only: show the exact record registration destination alongside save."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='1d521eef075c5216cc937f9b02068c309e9ea0c68cb97baf27231b0a7b829c51':
 raise ValueError('Unexpected UX376 baseline; review integration first')
x=p.read_text()
def replace(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor',a[:100],x.count(a)))
 x=x.replace(a,b)
replace("function competitionEntry66(root,team,athlete,coach,current,reload,pb=false){","function competitionEntry66(root,team,athlete,coach,current,reload,pb=false,destinationUx377=''){")
replace(" form.append(save,verify,clearDraft302,status);",""" if(destinationUx377){
  // Confirm the already selected, authorized destination next to the action.
  // No additional lookup, picker, confirmation dialog or change of payload.
  const destination=scheduleElement037('p','登録先：'+destinationUx377);
  destination.dataset.competitionDest203='';destination.dataset.competitionSaveScopeUx377='';
  destination.style.cssText='font-size:.95rem;line-height:1.4;font-weight:600;overflow-wrap:anywhere;margin:.55em 0 .25em;color:#6e2547';
  form.append(destination);
 }
 form.append(save,verify,clearDraft302,status);""")
replace("""  competitionEntry66(entry,team,athlete.id,false,current,load);
  const name=teamName||'所属チーム';
  const dest=scheduleElement037('p','登録先：'+name+' ／ '+athlete.name);dest.dataset.competitionDest203='';entry.querySelector('form h4')?.after(dest);""","""  const name=teamName||'所属チーム';
  // Move the existing destination to the save action instead of duplicating it.
  competitionEntry66(entry,team,athlete.id,false,current,load,false,name+' ／ '+athlete.name);""")
replace("  root.replaceChildren();competitionEntry66(root,team,athlete,true,current,notice=>loadCompetitionSelection56(notice));","""  const selectedUx377=competitionAthletes56.find(a=>a.id===athlete);
  const teamNameUx377=teamNotesMembership052.find(m=>m.role==='coach'&&m.teams?.id===team)?.teams?.name||'所属チーム';
  root.replaceChildren();competitionEntry66(root,team,athlete,true,current,notice=>loadCompetitionSelection56(notice),false,
   selectedUx377?teamNameUx377+' ／ '+selectedUx377.label:'');""")
replace("""      },true);
     }
     const healthView=""","""      },true,(teamNotesMembership052.find(m=>m.role==='athlete'&&m.teams?.id===t)?.teams?.name||'所属チーム')+' ／ '+selected.name);
     }
     const healthView=""")
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
