"""Review-only fixture. Patches exact beta314 or #120 staged index; never publishes."""
from hashlib import sha256
from pathlib import Path
import shutil,sys
ROOT=Path(__file__).resolve().parent.parent
ALLOWED={'68f156fcb4ecf8f32ad50d8a5b74f4b6b6ee6a4248fa33106be4e8451223b296','9384d904afd42ffa4e414bea8985ae7797e7e10f1f48df1d8082e90a60883b1d'}
def patch(src,dst):
 raw=src.read_bytes()
 if sha256(raw).hexdigest() not in ALLOWED: raise ValueError('Review exact beta314 / staged formal candidate first')
 s=raw.decode()
 def one(old,new):
  nonlocal s
  if s.count(old)!=1: raise ValueError('Unexpected integration anchor: '+old[:70])
  s=s.replace(old,new,1)
 one('<div id="athletes21" hidden><details id="locationAdmin58">','<div id="athletes21" hidden><details id="externalManager315" hidden><summary>コーチの担当拠点</summary><div id="externalManagerBody315"></div></details><details id="locationAdmin58">')
 one('</head>','<link rel="stylesheet" href="./external-team-manager-315.css"></head>')
 one('function resetLocationAdmin164(){','''let externalManagerGeneration315=0,externalManagerDispose315=null;
function resetExternalManager315(){externalManagerGeneration315++;externalManagerDispose315?.dispose();externalManagerDispose315=null;
 const details=$('externalManager315');details.hidden=true;details.open=false;$('externalManagerBody315').replaceChildren();}
async function revealExternalManager315(){
 resetExternalManager315();const team=$('team21').value,session=token,n=externalManagerGeneration315,details=$('externalManager315'),body=$('externalManagerBody315');
 const active=()=>n===externalManagerGeneration315&&locationAdminCurrent164(team,session)&&$('manage45').dataset.cloudTab==='admin';
 if(!active())return;
 try{const {managerLocationsApi315,mountManagerLocations315}=await import('./external-team-manager-315.mjs');
 if(!active())return;
 const teamLabel=$('team21').selectedOptions[0]?.textContent||'チーム';
 externalManagerDispose315=mountManagerLocations315(body,{api:managerLocationsApi315({request,team,active}),active,teamLabel,onReady:()=>{if(active())details.hidden=false;},onDenied:()=>{resetExternalManager315();}});
 }catch{if(active())resetExternalManager315();}
}
function resetLocationAdmin164(){resetExternalManager315();''')
 one('if(admin){ensureLocationAdmin164();}else $(\'locationAdmin58\').open=false;', 'if(admin){ensureLocationAdmin164();void revealExternalManager315();}else {$(\'locationAdmin58\').open=false;resetExternalManager315();}')
 one("if($('manage45').dataset.cloudTab==='admin')ensureLocationAdmin164();closeHistorical139();","if($('manage45').dataset.cloudTab==='admin'){ensureLocationAdmin164();void revealExternalManager315();}closeHistorical139();")
 # Existing generic tab toggle must not reveal manager panel before server authorization.
 one("for(const el of Array.from(coachPanel.children)){if(el.id==='dashboard51'", "for(const el of Array.from(coachPanel.children)){if(el.id==='externalManager315'){el.hidden=true;continue;}if(el.id==='dashboard51'")
 dst.mkdir(parents=True,exist_ok=False)
 (dst/'index.html').write_text(s)
 for name in ('external-team-manager-315.mjs','external-team-manager-315.css'):shutil.copyfile(ROOT/name,dst/name)
 print('review candidate only',sha256((dst/'index.html').read_bytes()).hexdigest())
if __name__=='__main__':patch(Path(sys.argv[1]),Path(sys.argv[2]))
