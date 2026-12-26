"""Beta197 -> 198: one-touch roster follow-up for enrollment; existing read-only states."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='b5ff555cfe2ababd74b59a8f4b1bc85d271ec74020d789e7ff13a53df6913761'
s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep('（更新197）','（更新198）')
rep('<div id="athleteFilters30" hidden>','''<div id="athleteFilters30" hidden>
<section id="rosterInviteFollow198" aria-labelledby="rosterInviteHeading198">
<h3 id="rosterInviteHeading198">招待・連携状況</h3>
<p id="athleteLinkSummary154" role="status"></p>
<label>確認したい選手<select id="rosterInviteFilter198" aria-label="招待・連携状況で絞り込む">
<option value="all">すべての選手</option><option value="athlete">選手が未連携</option><option value="parent">保護者が未連携</option><option value="unknown">連携状況を確認中・未確認</option>
</select></label><p id="rosterInviteHint198" role="status" hidden></p>
</section>''')
rep('<p id="athleteCount30" role="status"></p><p id="athleteLinkSummary154" role="status"></p>','<p id="athleteCount30" role="status"></p>')
rep("function paintRosterLinks154(){",'''const rosterInviteFilter198=$('rosterInviteFilter198');
function rosterInviteMatch198(athlete,mode){
 if(mode==='all')return true;
 if(athlete.status!=='active')return false;
 if(mode==='athlete')return athlete.athleteLink154==='unlinked';
 if(mode==='parent')return athlete.parentLink154==='unlinked';
 if(mode==='unknown')return ['unknown','pending'].includes(athlete.athleteLink154)||['unknown','pending'].includes(athlete.parentLink154);
 return false;
}
function updateRosterInvite198(active,parentEnabled){
 const labels={athlete:'選手が未連携',parent:'保護者が未連携',unknown:'連携状況を確認中・未確認'};
 const parent=rosterInviteFilter198.querySelector('[value="parent"]');
 if(!parentEnabled&&rosterInviteFilter198.value==='parent')rosterInviteFilter198.value='all';
 parent.hidden=!parentEnabled;parent.disabled=!parentEnabled;
 for(const [key,label] of Object.entries(labels)){
  const count=active.filter(x=>rosterInviteMatch198(x.athlete,key)).length;
  rosterInviteFilter198.querySelector('[value="'+key+'"]').textContent=label+'（'+count+'名）';
 }
}
function paintRosterLinks154(){''')
rep(" const parentEnabled=active.some(x=>x.athlete.parentLink154!=='disabled');"," const parentEnabled=active.some(x=>x.athlete.parentLink154!=='disabled');\n updateRosterInvite198(active,parentEnabled);")
rep("  $('athleteNameFilter30').value='';\n  $('athleteOptions30').replaceChildren();","  $('athleteNameFilter30').value='';\n  rosterInviteFilter198.value='all';$('rosterInviteHint198').hidden=true;$('rosterInviteHint198').textContent='';\n  $('athleteOptions30').replaceChildren();")
rep("  const hasFilters=name!==''||[...selected.values()].some(values=>values.size);","  const quick=rosterInviteFilter198.value;\n  const hasFilters=quick!=='all'||name!==''||[...selected.values()].some(values=>values.size);")
rep("    card.hidden=!(matchesName&&matchesFacets);","    card.hidden=!(matchesName&&matchesFacets&&rosterInviteMatch198(athlete,quick));")
rep("  $('athleteFilterReset30').hidden=!hasFilters;","""  const hint=$('rosterInviteHint198');
  hint.hidden=quick==='all';
  const active=athleteCards30.filter(x=>x.athlete.status==='active');
  const pending=active.filter(x=>rosterInviteMatch198(x.athlete,'unknown')).length;
  const matches=active.filter(x=>rosterInviteMatch198(x.athlete,quick)).length;
  hint.textContent=quick==='all'?'':(quick==='unknown'?'未確認は未連携に含めません。通信が戻ってから「一覧を更新」で再確認してください。':(matches?'該当する選手の「招待・所属・手続き」から招待URLを発行できます。':'確認済みの未連携選手はいません。')+(pending?' 連携状況が未確認の選手もいます。':''))+(count<matches?' ほかの絞り込み条件も反映しています。':'');
  $('athleteFilterReset30').hidden=!hasFilters;""")
rep("$('athleteNameFilter30').oninput=applyAthleteFilters30;","rosterInviteFilter198.onchange=applyAthleteFilters30;\n$('athleteNameFilter30').oninput=applyAthleteFilters30;")
rep("$('athleteFilterReset30').onclick=()=>{\n  $('athleteNameFilter30').value='';","$('athleteFilterReset30').onclick=()=>{\n  rosterInviteFilter198.value='all';\n  $('athleteNameFilter30').value='';")
rep('</head>','''<style id="rosterInviteFollow198Style">
#cloud20 #rosterInviteFollow198{margin:0 0 12px;padding:12px;box-sizing:border-box;min-width:0;border:1px solid #e4bfd2;border-radius:12px;background:#fff0f6}
#cloud20 #rosterInviteFollow198 h3{margin:0 0 8px;color:#84244b;font-size:1rem}
#cloud20 #rosterInviteFollow198 p{margin:6px 0;line-height:1.45;overflow-wrap:anywhere}
#cloud20 #rosterInviteFollow198 label{display:block;font-weight:700;font-size:.88rem}
#cloud20 #rosterInviteFilter198{width:100%;box-sizing:border-box;min-height:48px;min-width:0;font-size:.86rem;text-overflow:ellipsis}
#cloud20 #rosterInviteHint198{font-size:.83rem;color:#614659}
</style></head>''')
p.write_text(s)
