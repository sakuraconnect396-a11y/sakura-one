"""Exact beta299: advance home month after JST rollover if following current month."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html';assert hashlib.sha256(p.read_bytes()).hexdigest()=='c6f19955c520f26d37f9f6452e5afbedb45881197db5209db1a124265d2e8b66'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a,x.count(a))
 x=x.replace(a,b)
rep('let homeMonth51=null;','let homeMonth51=null,homeCurrentMonth300=null;')
rep('homeMonth51=null;','homeMonth51=null;homeCurrentMonth300=null;')
rep(" if(!homeMonth51)homeMonth51=today.slice(0,7)+'-01';"," const currentMonth300=today.slice(0,7)+'-01';\n if(!homeMonth51||homeMonth51===homeCurrentMonth300)homeMonth51=currentMonth300;\n homeCurrentMonth300=currentMonth300;")
rep(" homeMonth51=date.slice(0,7)+'-01';loadHome45();"," homeMonth51=date.slice(0,7)+'-01';homeCurrentMonth300=trainingToday039().slice(0,7)+'-01';loadHome45();")
rep('更新299','更新300')
p.write_text(x)
