"""Exact beta279: direct coach competition ranking read retry and refresh with scope-safe filter state."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='2503fdd4feb31fd3b54431465ef6de0a9fe11175a76801c47ca788578b277c0e'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a))
 x=x.replace(a,b)
rep("async function loadTeamRanking68(){const team=$('team21').value,session=token,root=$('teamRankRows68'),generation=++teamRankingGeneration68;const current=()=>session===token&&team===$('team21').value&&generation===teamRankingGeneration68;root.textContent='取得中…';if(!session||!team)return;try{", """async function loadTeamRanking68(resume=null){const team=$('team21').value,session=token,root=$('teamRankRows68'),generation=++teamRankingGeneration68;
 const current=()=>!!session&&session===token&&team===$('team21').value&&generation===teamRankingGeneration68&&$('teamRanking68').open&&$('manage45').dataset.cloudTab==='records';
 if(!team||!current())return;
 const action280=(text,state)=>{const b=scheduleButton037(text,()=>{if(current())void loadTeamRanking68(state());});b.style.minHeight='44px';return b;};
 root.textContent='取得中…';try{""")
rep("if(!groups.length){root.textContent='集計できる公式・承認済み記録がありません。';return;}", "if(!groups.length){root.append(scheduleElement037('p','集計できる公式・承認済み記録がありません。'),action280('競技記録ランキングを更新',()=>resume));return;}")
rep("grade.value='all';category.value='all';const filters=document.createElement('div');", """grade.value=resume&&rankingDivisions68.includes(resume.grade)?resume.grade:'all';category.value=resume&&['male','female'].includes(resume.category)?resume.category:'all';
 if(resume&&groups.some(g=>g.key===resume.event))event.value=resume.event;
 else if(resume?.event)root.append(scheduleElement037('p','選択した種目の記録がなくなったため、表示種目を変更しました。'));
 const filters=document.createElement('div');""")
rep("root.append(filters,out);const draw=()=>{if(!current())return;const group=groups.find", "root.append(filters,action280('競技記録ランキングを更新',()=>({event:event.value,grade:grade.value,category:category.value})),out);const draw=()=>{if(!current())return;const group=groups.find")
rep("}catch(e){if(current())root.textContent=e?.code==='RANKING_LIMIT'?'記録が多く、全件を集計できないため順位は表示していません。':'ランキングを取得できません。';}}","""}catch(e){if(current()){
 root.replaceChildren(scheduleElement037('p',e?.code==='RANKING_LIMIT'?'記録が多く、全件を集計できないため順位は表示していません。':'ランキングを取得できません。'),action280('競技記録ランキングを再取得',()=>resume));
}}}""")
rep('更新279','更新280')
p.write_text(x)
