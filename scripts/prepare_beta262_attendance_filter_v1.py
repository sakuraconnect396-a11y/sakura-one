"""Beta261 -> beta262: retain the selected attendance list filter on same-scope redraw."""
from pathlib import Path
import sys,hashlib
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='fb2204d89a2e2b1293271acdaf5ac09fe881681dad849e127bbe37fd8e9e35f9'
h=p.read_text()
def rep(a,b):
 global h
 assert h.count(a)==1,(a,h.count(a))
 h=h.replace(a,b)
rep('（更新261）','（更新262）')
rep(' function upcoming(root,first,locations,selectDay){',' function upcoming(root,first,locations,selectDay,chosenFilter262){')
rep("    if(value==='確認が必要'&&!count)continue;filter.add", "    if(value==='確認が必要'&&!count&&chosenFilter262!==value)continue;filter.add")
rep("   list.append(filterLabel,rowsBox,empty);", """   if([...filter.options].some(o=>o.value===chosenFilter262)){
    filter.value=chosenFilter262;filter.onchange();
   }
   list.append(filterLabel,rowsBox,empty);""")
rep(" let attendanceScope223='',attendanceOpen223=false;", " let attendanceScope223='',attendanceOpen223=false,attendanceFilter262='all';")
rep("""  if(attendanceScope223!==scope223){attendanceOpen223=false;attendanceScope223=scope223;}
  else if(oldAttendance223)attendanceOpen223=oldAttendance223.open;""", """  if(attendanceScope223!==scope223){attendanceOpen223=false;attendanceFilter262='all';attendanceScope223=scope223;}
  else if(oldAttendance223){
   attendanceOpen223=oldAttendance223.open;
   const oldFilter=oldAttendance223.querySelector('.upcomingFilter174 select');
   if(oldFilter)attendanceFilter262=oldFilter.value;
  }""")
rep("""   (target||details).scrollIntoView({block:'center'});
  });
  const list223""","""   (target||details).scrollIntoView({block:'center'});
  },attendanceFilter262);
  const list223""")
p.write_text(h)
print(hashlib.sha256(p.read_bytes()).hexdigest())
