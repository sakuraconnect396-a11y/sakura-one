"""Exact beta290: compact injury history for coach, athlete and guardian."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='0578a2bd1e292399ab81ffb2cd8267a7f64eb39e932d22d0f2f968f271f584b6'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a))
 x=x.replace(a,b)
rep('let injuryGeneration=0,injuries=[];','let injuryGeneration=0,injuries=[],injuryLimit291=10;')
rep('for(const entry of filtered){\n    const row=scheduleElement037(\'article\'),head=scheduleElement037(\'div\');row.className=\'injury-card149\';','for(const entry of filtered.slice(0,injuryLimit291)){\n    const row=scheduleElement037(\'article\'),head=scheduleElement037(\'div\');row.className=\'injury-card149\';row.tabIndex=-1;')
rep("""    injuryList.append(row);
   }
  }
  injuryStatus.select.onchange=renderInjuries149;""","""    injuryList.append(row);
   }
   if(filtered.length>10){
    const count=scheduleElement037('p',Math.min(injuryLimit291,filtered.length)+' / '+filtered.length+'件を表示');count.setAttribute('role','status');injuryList.append(count);
    if(filtered.length>injuryLimit291){
     const more=scheduleButton037('さらに20件を表示',()=>{
      if(!injuryCurrent()||injuryStatus.select.disabled)return;
      const previous=injuryLimit291;injuryLimit291+=20;renderInjuries149();
      injuryList.querySelectorAll('.injury-card149')[previous]?.focus({preventScroll:true});
     });
     more.style.minHeight='44px';injuryList.append(more);
    }
   }
  }
  injuryStatus.select.onchange=()=>{injuryLimit291=10;renderInjuries149();};""")
rep("const g=++injuryGeneration;injuries=[];injuryStatus.select.disabled=true;","const g=++injuryGeneration;injuries=[];injuryLimit291=10;injuryStatus.select.disabled=true;")
rep('更新290','更新291')
p.write_text(x)
