"""Exact beta284: reduce initial competition history card count across all roles."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='5eb8c6edd491f23d6a76efd5c8ee8b8d19202d85723223a5d49af7b8000e01b6'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a))
 x=x.replace(a,b)
rep('function appendCompetitionList56(root,rows,current,render,initialCount=50){','function appendCompetitionList56(root,rows,current,render,initialCount=10){')
rep('const end=Math.min(shown+(reset?50:initialCount),matching.length);','const end=Math.min(shown+(reset?10:initialCount),matching.length);')
rep('},Math.max(50,resume?.count??0,targetIndex<0?0:Math.ceil((targetIndex+1)/50)*50));','},Math.max(10,resume?.count??0,targetIndex+1));')
rep('更新284','更新285')
p.write_text(x)
