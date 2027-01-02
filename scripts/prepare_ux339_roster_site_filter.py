"""Keep an explicit coach roster location filter during asynchronous refresh."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='1756650ab654cfa7ae98c07c48ae194d1cbaee72245c589c0b4e62852c9ecaa8':
 raise ValueError('Unexpected base; review current source before integration')
s=p.read_text()
old="  $('athleteCount30').textContent=count+'名を表示（取得した選手 '+athleteCards30.length+'名）';"
new="""  const locationFilterUx339=selected.get('locations155');
  const uncertainLocationsUx339=[...locationFilterUx339].some(value=>value.startsWith('site:'))&&athleteCards30.some(({athlete})=>athlete.locations155.some(value=>(value==='pending'||value==='unknown')&&!locationFilterUx339.has(value)));
  $('athleteCount30').textContent=count+'名を表示（取得した選手 '+athleteCards30.length+'名）'+(uncertainLocationsUx339?'。所属拠点が確認中・未確認の選手は表示対象に含めていません。':'');"""
anchor="""    if(key==='parentLink154'&&values.every(v=>v==='disabled'||v==='former'))continue;"""
replace="""    // A same-team roster reload first returns athletes, then location links.
    // Never silently broaden a location selection during that intermediate state.
    const availableUx339=new Set(values);
    if(key==='locations155')for(const value of selected.get(key))
      if(value.startsWith('site:')&&!availableUx339.has(value))values.push(value);
    if(key==='parentLink154'&&values.every(v=>v==='disabled'||v==='former'))continue;"""
label="""      choice.append(control,value?(key==='status'?(labels21[value]??value):key==='competition_category'?({male:'男子',female:'女子'}[value]||'未設定'):key.endsWith('Link154')?(linkLabels154[value]??value):key==='locations155'?siteLabel155(value):value):'未設定');"""
labelnew="""      // Do not retain the previous site's label if its scope is no longer returned.
      // The existing checkbox still lets a coach clear the selected condition.
      const retainedUx339=key==='locations155'&&!availableUx339.has(value);
      if(retainedUx339)choice.dataset.retainedSiteUx339='true';
      choice.append(control,retainedUx339?'選択済み拠点（確認中・該当なし）':value?(key==='status'?(labels21[value]??value):key==='competition_category'?({male:'男子',female:'女子'}[value]||'未設定'):key.endsWith('Link154')?(linkLabels154[value]??value):key==='locations155'?siteLabel155(value):value):'未設定');"""
for a,b in [(old,new),(anchor,replace),(label,labelnew)]:
 if s.count(a)!=1:raise ValueError('Unexpected roster site filter anchor')
 s=s.replace(a,b,1)
p.write_text(s)
print(hashlib.sha256(p.read_bytes()).hexdigest())
