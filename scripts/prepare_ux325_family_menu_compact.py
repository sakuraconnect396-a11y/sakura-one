"""Month/week family practice menus: retain detail while reducing scroll."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='d23da0d31b0a44997ebbc3ff0a78e9d6d315811f80524a7128326c79ab9c0dfc':
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
def replace(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor',x.count(a),a[:80]))
 x=x.replace(a,b)
replace("let menuKey='',menus=[],menuState='',menuSequence=0;","let menuKey='',menus=[],menuState='',menuSequence=0,menuRenderedUx325='';")
replace("if(menuPanel.hidden){if(menuKey){menuKey='';menus=[];menuSequence++;}menuBody.replaceChildren();return;}","if(menuPanel.hidden){if(menuKey){menuKey='';menus=[];menuSequence++;}menuRenderedUx325='';menuBody.replaceChildren();return;}")
replace("""    menuBody.replaceChildren();
    if(selectedDay&&!visible.length&&menuState!=='loading')writeButton(menuBody,selectedDay,'');
    for(const menu of visible){""",
"""    // Keep all authorized menu titles. For a longer calendar period, reveal
    // the nearest practice date's complete menu(s) first. A selected day
    // and short lists retain their fully expanded original display.
    const compactUx325=!selectedDay&&visible.length>3;
    const nearestUx325=compactUx325?(visible.find(m=>m.training_date>=today)||visible[visible.length-1]).training_date:'';
    const renderKeyUx325=JSON.stringify([menuSequence,key,selectedDay]);
    const previousUx325=new Map();
    if(renderKeyUx325===menuRenderedUx325)for(const item of menuBody.querySelectorAll(':scope > details')){
     if(item.menuUx325)previousUx325.set(item.menuUx325,item.open);
    }
    menuRenderedUx325=renderKeyUx325;
    if(menuState==='done'&&compactUx325)menuStatus.textContent=visible.length+'件。初期表示では直近の練習メニューを展開します。各日付をタップして詳細を確認できます。';
    menuBody.replaceChildren();
    if(selectedDay&&!visible.length&&menuState!=='loading')writeButton(menuBody,selectedDay,'');
    for(const menu of visible){""")
replace("""     body.textContent=[menuKindLabels29.get(kind),detail.split('\\n').slice(1).join('\\n'),menu.notes].filter(Boolean).join('\\n');item.append(summary,body);item.open=true;
     writeButton(item,menu.training_date,detail);menuBody.append(item);""",
"""     body.textContent=[menuKindLabels29.get(kind),detail.split('\\n').slice(1).join('\\n'),menu.notes].filter(Boolean).join('\\n');item.append(summary,body);
     item.menuUx325=menu;
     item.open=previousUx325.has(menu)?previousUx325.get(menu):!compactUx325||menu.training_date===nearestUx325;
     if(compactUx325){summary.style.minHeight='44px';summary.style.overflowWrap='anywhere';}
     writeButton(item,menu.training_date,detail);menuBody.append(item);""")
p.write_text(x)
print(hashlib.sha256(p.read_bytes()).hexdigest())
