"""Add the standalone synthetic route without replacing any live screen."""
import sys,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
rc,dist=map(Path,sys.argv[1:])
src=(rc/'index.html').read_text()
if hashlib.sha256(src.encode()).hexdigest()!='2dbb663e1fb3716dde6c81f7894cb4ba9ec6e9f4d89f4d2a3b3c2e950501981f':raise ValueError('review candidate first')
def block(start,end='\n}'):
 i=src.index(start)
 return src[i:src.index(end,i)+len(end)]
editor=(here/'joint_editor_289.js').read_text().replace("if(current()&&$('team21').value===team)void loadEvents46(true);","")
picker=block('function scheduleTargetsV1(').replace("if($('team21').value===team)void loadEvents46(true);","")
picker=picker.replace('if(sent){save.disabled=true;', "if(sent&&error?.code!=='23505'){save.disabled=true;")
body=(here/'demo_joint_290.js').read_text().replace('// JOINT_EDITOR',editor)
(dist/'demo-joint-290.mjs').write_text('\n'.join([block('const dates120=(()=>{','\n})();'),block('function rankingDivision68('),block('function scheduleButton037(',';}'),picker,body]))
(dist/'demo-joint-290.html').write_bytes((here.parent/'demo-joint-290.html').read_bytes())
