"""Exact beta140, read-only personal archive and coach exit impact. No exit write."""
from pathlib import Path
import hashlib,sys,shutil
root=Path(__file__).resolve().parents[1];dist=Path(sys.argv[1])/'dist'
for f,d in {'index.html':'3685a18af6a41ebc5223afc6a90c66fdb730bcf659c4c1e621c7b8173e165aaf','historical-records-v140.mjs':'e33790d89a5401ca6876e0a2e4e2c211c29bbad3c6faaab957a10c550ed98873','sw.js':'47e897aa6075d1b0065a2d91d04fce280911f4db6e8a7eed88efd3fc2615b579'}.items():
 assert hashlib.sha256((dist/f).read_bytes()).hexdigest()==d,f
p=dist/'index.html';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
guard="""function formerReadLive141(){
 return !!token&&!!uid&&base==='https://ueyiqauadzsghsvwchhj.supabase.co'&&location.origin==='https://sakura-one-beta.sproutingchicory65.chatgpt.site';
}
"""
replace("function formerArchiveRehearsalEnabledV1(){\n return !!token",guard+"function formerArchiveRehearsalEnabledV1(){\n return formerReadLive141()||!!token")
replace('function exitImpactRehearsalEnabledV1(){\n return !!token','function exitImpactRehearsalEnabledV1(){\n return formerReadLive141()||!!token')
replace("const canWrite=()=>fixture&&window.sakuraExitWriteFixtureV1===fixture&&","const canWrite=()=>!formerReadLive141()&&location.hostname==='127.0.0.1'&&base==='https://ffffffffffffffffffff.supabase.co'&&fixture&&window.sakuraExitWriteFixtureV1===fixture&&")
replace("title.textContent='卒業・退会の影響を確認（検証用）';","title.textContent=formerReadLive141()?'卒業・退会の事前確認':'卒業・退会の影響を確認（検証用）';")
replace("const fields=[\n  ['guardian_links'","const fields=[\n  ['guardian_links'")
replace("notice.textContent=labels21[kind]+'の場合の事前確認です。所属・アカウント・記録は変更していません。';","""notice.textContent=labels21[kind]+'の場合の事前確認です。'+(result.athlete_has_account?'本人のアカウントが紐付いています。':'本人のアカウントは未紐付けです。')+'所属・アカウント・記録は変更していません。';
    if(formerReadLive141())notice.textContent+=' 確定処理の接続準備中です。';""")
replace("$('formerArchiveRehearsalV1').hidden=!other||!formerArchiveRehearsalEnabledV1();","""$('formerArchiveRehearsalV1').hidden=!other||!formerArchiveRehearsalEnabledV1()||formerReadLive141();
 if(other&&formerReadLive141())void revealFormerArchive141();""")
replace("window.addEventListener('pagehide',()=>closeFormerArchiveRehearsalV1());","""async function revealFormerArchive141(){
 const detail=$('formerArchiveRehearsalV1'),turn=formerArchiveGenerationV1,session=token,revision=authRevision,owner=uid;
 const current=()=>turn===formerArchiveGenerationV1&&session===token&&revision===authRevision&&owner===uid&&formerReadLive141()&&$('manage45').dataset.cloudTab==='manage';
 try{
  const rows=await request('/rest/v1/rpc/former_athlete_archive_v1',{method:'POST',body:JSON.stringify({p_kind:'profiles',p_team:null,p_athlete:null,p_before_date:null,p_before_id:null})});
  if(current()&&Array.isArray(rows)&&rows.length>0&&rows.length<=51&&rows.every(r=>['graduated','withdrawn'].includes(r.status)))detail.hidden=false;
 }catch{if(current()&&!teamNotesMembership052.length)detail.hidden=false;}
}
window.addEventListener('pagehide',()=>closeFormerArchiveRehearsalV1());""")
replace('更新140','更新141')
p.write_text(s)
shutil.copyfile(root/'former-athlete-archive-v1.mjs',dist/'former-athlete-archive-v1.mjs')
