"""Exact beta182 album UI candidate (not a release). Do not publish before live album enable/verification.
All reads/writes use reviewed beta-only Edge; no local album fallback.
"""
from pathlib import Path
import hashlib,sys,shutil
ROOT=Path(__file__).resolve().parents[1]
dist=Path(sys.argv[1])/'dist';p=dist/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='68b79bc85c952fd002b82c9e86f2d36b3ed326b3e7d1b2ec5379fcf64c25c072'
s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:90],s.count(a));s=s.replace(a,b)
for file in ['album-photo-hub-v3.mjs','album-photo-gallery-v3.mjs','album-photo-client-v3.mjs','album-photo-normalize-v3.mjs']:
 assert not (dist/file).exists()
 shutil.copyfile(ROOT/'drafts'/file,dist/file)
replace('<section id="teamNotes052"></section></div><section id="home45">','<section id="teamNotes052"></section><details id="albumPhoto162" hidden><summary><span>チームアルバム（写真）</span></summary><div id="albumPhoto162Body" role="region" aria-label="チームの写真一覧"></div></details></div><section id="home45">')
# Mount only on explicit open, dispose before navigation, account refresh/logout,
# role/membership replacement, hidden page or unresolved asynchronous import.
code=r'''let albumPhotoDispose162=null,albumPhotoGeneration162=0;
const albumPhotoPending162=new Map();
const albumPhotoAllowed162=()=>location.origin==='https://sakura-one-beta.sproutingchicory65.chatgpt.site'&&
 base==='https://ueyiqauadzsghsvwchhj.supabase.co'&&!!token&&!!uid&&$('status20').dataset.authReady==='true'&&
 teamNotesMembership052.some(m=>m.teams?.id&&['coach','athlete','parent'].includes(m.role));
function clearAlbumPhoto162(hide=true){
 albumPhotoGeneration162++;albumPhotoDispose162?.();albumPhotoDispose162=null;
 $('albumPhoto162Body').replaceChildren();
 if(hide){$('albumPhoto162').open=false;$('albumPhoto162').hidden=true;}
}
async function openAlbumPhoto162(){
 clearAlbumPhoto162(false);
 const panel=$('albumPhoto162'),root=$('albumPhoto162Body'),session=token,owner=uid,revision=authRevision,
  members=teamNotesMembership052,membership=membershipGeneration22,turn=albumPhotoGeneration162,identity={};
 const current=()=>turn===albumPhotoGeneration162&&session===token&&owner===uid&&revision===authRevision&&
  members===teamNotesMembership052&&membership===membershipGeneration22&&albumPhotoAllowed162()&&$('manage45').dataset.cloudTab==='contact'&&panel.open&&!panel.hidden;
 if(!current()||document.hidden)return;
 root.textContent='アルバムを読み込み中…';
 try{
  const {mountAlbumPhotoHubV3}=await import('./album-photo-hub-v3.mjs');
  if(!current()||document.hidden)return;
  albumPhotoDispose162=mountAlbumPhotoHubV3(root,{enabled:true,origin:base,publicKey:key,
   getToken:()=>current()&&!document.hidden?session:null,getIdentity:()=>current()&&!document.hidden?identity:null,
   getMemberships:()=>current()?members:[],pendingCreates:albumPhotoPending162,initialTeam:$('team21').value});
 }catch{if(current()){root.textContent='アルバムを開けませんでした。通信を確認して開き直してください。';}}
}
$('albumPhoto162').addEventListener('toggle',()=>{
 if($('albumPhoto162').open)void openAlbumPhoto162();else clearAlbumPhoto162(false);
});
window.addEventListener('pagehide',()=>clearAlbumPhoto162());
window.addEventListener('pageshow',()=>{if($('manage45').dataset.cloudTab==='contact'&&albumPhotoAllowed162())$('albumPhoto162').hidden=false;});
'''
replace('function showCloudTab49(tab){',code+'\nfunction showCloudTab49(tab){\n clearAlbumPhoto162();')
replace("function reset(){clearAthleteRankingHub167();","function reset(){clearAlbumPhoto162();albumPhotoPending162.clear();clearAthleteRankingHub167();")
replace("function advanceAuthRevision20(){","function advanceAuthRevision20(){\n  clearAlbumPhoto162();albumPhotoPending162.clear();")
replace("async function membership22(){","async function membership22(){\n clearAlbumPhoto162();")
replace(" teamNotesMembership052=rows;"," teamNotesMembership052=rows;\n for(const team of albumPhotoPending162.keys())if(!rows.some(m=>m.teams?.id===team&&m.role==='coach'))albumPhotoPending162.delete(team);")
replace(" $('status20').dataset.authReady='true';\n return true;"," $('status20').dataset.authReady='true';\n if($('manage45').dataset.cloudTab==='contact')$('albumPhoto162').hidden=!albumPhotoAllowed162();\n return true;")
replace("refreshChatUnreadV1();if(tab==='contact'){openScopedChatRehearsalV1();openBetaChatV1();}","refreshChatUnreadV1();if(tab==='contact'){openScopedChatRehearsalV1();openBetaChatV1();$('albumPhoto162').hidden=!albumPhotoAllowed162();}")
replace("</head>","""<style id="albumPhoto162Style">
#albumPhoto162{min-width:0;margin:12px 0;padding:0;border:1px solid #efd8e3;border-radius:14px;background:#fff0f6;overflow:hidden}
#albumPhoto162>summary{background:#fae9f1;color:#841344;font-weight:750;min-height:44px;padding:14px;cursor:pointer;overflow-wrap:anywhere}
#albumPhoto162Body{padding:12px;min-width:0}
#albumPhoto162Body>h2{display:none}
#albumPhoto162Body>label,#albumPhoto162Body form label{display:block;font-weight:650;margin:8px 0}
#albumPhoto162Body :is(button,select,input){box-sizing:border-box;max-width:100%;min-width:0;min-height:44px;font-size:inherit}
#albumPhoto162Body :is(select,input:not([type=file])){width:100%}
#albumPhoto162Body button{overflow-wrap:anywhere}
#albumPhoto162Body details{border:1px solid #eed8e3;border-radius:10px;padding:8px;margin:10px 0;background:#fff8fb}
#albumPhoto162Body .album-photo-grid{min-width:0}
#albumPhoto162Body .album-photo-grid>article{min-width:0}
#albumPhoto162Body .album-photo-grid img{max-width:100%;height:auto}
#albumPhoto162Body p[role=status]:empty{display:none}
</style></head>""")
p.write_text(s) # candidate only, never assign a public release number here
