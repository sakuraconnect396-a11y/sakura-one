"""Review-only team-settings panel: one scoped read per load, one form."""
import hashlib
import sys
from pathlib import Path
BEFORE='585924681f56f3c7d49ecedaed2d39e71c461ced5cfdce12446713bfecc860ab'
def apply(root):
 p=Path(root)/'index.html';raw=p.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=BEFORE:raise ValueError('Unexpected UX358 index digest')
 s=raw.decode('utf-8')
 start=s.index('function appendTeamTraining039(')
 end=s.index('function applyTeamFeatures039()',start)
 block=s[start:end]
 def replace(old,new):
  nonlocal block
  if block.count(old)!=1:raise ValueError('Ambiguous team-settings anchor')
  block=block.replace(old,new,1)
 replace(""" panel.ontoggle=async()=>{
  if(!panel.open||panel.querySelector('form'))return;
  const loading=scheduleElement037('p','設定を取得中…');panel.append(loading);""",""" const loading=scheduleElement037('p');loading.setAttribute('role','status');
 loading.style.fontSize='.95rem';loading.style.overflowWrap='anywhere';loading.hidden=true;
 const retry=scheduleButton037('チーム設定を再取得',()=>void loadUx359());
 retry.style.minHeight='44px';retry.hidden=true;
 panel.append(loading,retry);
 let loadingUx359=false;
 async function loadUx359(){
  if(!current()||!panel.isConnected||!panel.open||loadingUx359||panel.querySelector('form'))return;
  loadingUx359=true;loading.hidden=false;loading.textContent='設定を取得中…';retry.hidden=true;""")
 replace("   loading.remove();","   loading.hidden=true;")
 replace("""  }catch(e){if(current())loading.textContent='チーム設定を取得できませんでした。';}
 };""","""  }catch(e){
   if(current()&&panel.isConnected){loading.hidden=false;loading.textContent='チーム設定を取得できませんでした。';retry.hidden=false;}
  }finally{loadingUx359=false;}
 }
 panel.ontoggle=()=>{if(panel.open)void loadUx359();};""")
 out=(s[:start]+block+s[end:]).encode()
 p.write_bytes(out)
 print(hashlib.sha256(out).hexdigest())
if __name__=='__main__':apply(sys.argv[1])
