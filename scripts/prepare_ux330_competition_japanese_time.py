"""Accept the existing Japanese goal-time notation in competition/PB forms."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='94cad087c9967a4e6b52a580866d2d3382e385bdc07bf68a109d64dea815e5ae':
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
def replace(a,b,n=1):
 global x
 if x.count(a)!=n:raise ValueError(('Unexpected anchor count',x.count(a),a[:80]))
 x=x.replace(a,b)
replace("""function parseCompetition66(raw,unit){
 const s=String(raw).trim().normalize('NFKC');
 if(!['seconds','meters','points'].includes(unit))return null;
 let result;""",r"""function parseCompetition66(raw,unit){
 let s=String(raw).trim().normalize('NFKC');
 if(!['seconds','meters','points'].includes(unit))return null;
 // The goal input already accepts Japanese hour/minute/second notation.
 // Translate only that exact notation, then keep all existing record rules.
 if(unit==='seconds'){
  const jp=s.match(/^(?:(\d+)時間)?(?:(\d+)分)?(\d+(?:\.\d{1,3})?)秒$/);
  if(jp){if(jp[1]!=null&&jp[2]==null)return null;s=(jp[1]!=null?[jp[1],jp[2],jp[3]]:jp[2]!=null?[jp[2],jp[3]]:[jp[3]]).join(':');}
 }
 let result;""")
replace("例：4:51.94、2:35:08","例：4分51.94秒、2:35:08",2)
p.write_text(x)
print(hashlib.sha256(p.read_bytes()).hexdigest())
