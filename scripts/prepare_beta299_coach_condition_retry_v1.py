"""Exact beta298: distinguish unavailable health read from no shared data."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html';assert hashlib.sha256(p.read_bytes()).hexdigest()=='33d1764b4ce6953baa7f671b9a2fc3e6b58316801c0f4be3716fc537eeb12ae3'
x=p.read_text()
start=x.index('async function loadCondition65(');end=x.index('\nasync function loadIndividual54(',start)
f=x[start:end]
def rep(a,b):
 global f
 assert f.count(a)==1,(a,f.count(a))
 f=f.replace(a,b)
rep("root.replaceChildren(title,period,out);let seq=0;", "root.replaceChildren(title,period,out);let seq=0;const failure299=(message,valid)=>{if(!valid())return;out.replaceChildren(scheduleElement037('p',message));const retry=scheduleButton037('推移を再取得',()=>{if(valid()&&retry.isConnected)void load();});retry.style.minHeight='44px';out.append(retry);};")
rep("const disclosed=await readHealth040(team,athlete.id,dates[0],dates.at(-1),['diary_condition']).catch(()=>[]);if(!valid())return;const scores=new Map(disclosed.map(r=>[r.id,r.numeric_value]));", "let disclosed;try{disclosed=await readHealth040(team,athlete.id,dates[0],dates.at(-1),['diary_condition']);if(!Array.isArray(disclosed))throw Error('invalid health response');}catch(e){failure299('共有された体調を取得できませんでした。',valid);return;}if(!valid())return;const ids=new Set(rows.map(r=>r.id));const scores=new Map(disclosed.filter(r=>r&&r.field==='diary_condition'&&ids.has(r.id)).map(r=>[r.id,r.numeric_value]));")
rep("if(valid())out.textContent='コンディションの取得に失敗しました。';", "failure299('コンディションの取得に失敗しました。',valid);")
x=x[:start]+f+x[end:];assert x.count('更新298')==1;x=x.replace('更新298','更新299');p.write_text(x)
