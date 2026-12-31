"""Reuse authorized family menu DOM on unrelated local attendance filters."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='341402c5796aeeb4a266453f295a8688ec6ee996a0085bbcfcb50c68ec9e0795':
 raise ValueError('Unexpected base; review current source before integration')
s=p.read_text()
old="""    menuRetry.hidden=menuState!=='error'&&menuState!=='inconsistent';
    const visible=selectedDay?menus.filter(menu=>menu.training_date===selectedDay):menus;"""
new="""    menuRetry.hidden=menuState!=='error'&&menuState!=='inconsistent';
    // Attendance-only filters do not change this authorized menu's data.
    // Include the request state so a pending -> done/error transition always renders.
    const renderKeyUx325=JSON.stringify([menuSequence,key,selectedDay,menuState]);
    if(renderKeyUx325===menuRenderedUx325)return;
    menuRenderedUx325=renderKeyUx325;
    const visible=selectedDay?menus.filter(menu=>menu.training_date===selectedDay):menus;"""
prev="""    const renderKeyUx325=JSON.stringify([menuSequence,key,selectedDay]);
    const previousUx325=new Map();
    if(renderKeyUx325===menuRenderedUx325)for(const item of menuBody.querySelectorAll(':scope > details')){
     if(item.menuUx325)previousUx325.set(item.menuUx325,item.open);
    }
    menuRenderedUx325=renderKeyUx325;
"""
openold="""     item.menuUx325=menu;
     item.open=previousUx325.has(menu)?previousUx325.get(menu):!compactUx325||menu.training_date===nearestUx325;"""
opennew="""     item.open=!compactUx325||menu.training_date===nearestUx325;"""
for a,b in ((old,new),(prev,''),(openold,opennew)):
 if s.count(a)!=1:raise ValueError('Unique family menu render anchor not found')
 s=s.replace(a,b,1)
p.write_text(s)
print(hashlib.sha256(p.read_bytes()).hexdigest())
