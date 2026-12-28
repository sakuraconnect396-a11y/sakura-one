"""Exact beta282: display server cutoff (JST), including non-midnight deadlines."""
import hashlib,sys
from pathlib import Path
root=Path(sys.argv[1]);p=root/'index.html';old=root/'team-notes-279.js'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='b791d37dabacec47b7d555d30f7d7f6b3a8316007583cecd6cef28273f617262'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='651dce68d34d04e75a98c0c9cebdec02c1777401be420e14412714e289ff0abc'
x=old.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a))
 x=x.replace(a,b)
rep("  const older=(a,b)=>stamp(a.createdAt)<stamp(b.createdAt)||stamp(a.createdAt)===stamp(b.createdAt)&&a.id<b.id;","""  const cutoffTime283=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Tokyo',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'});
  function deadlineLabel283(value){
    const exact=stamp(value),at=new Date(Math.floor(exact/1000));
    const parts=Object.fromEntries(cutoffTime283.formatToParts(at).map(p=>[p.type,p.value]));
    const fraction=((exact%1000000)+1000000)%1000000;
    if(parts.hour==='00'&&parts.minute==='00'&&parts.second==='00'&&fraction===0)
      return dateFormat.format(new Date(at.getTime()-1))+'中';
    const seconds=parts.second!=='00'||fraction!==0?':'+parts.second:'';
    return dateFormat.format(at)+' '+parts.hour+':'+parts.minute+seconds+(fraction?'.'+String(fraction).padStart(6,'0').replace(/0+$/,''):'');
  }
  const older=(a,b)=>stamp(a.createdAt)<stamp(b.createdAt)||stamp(a.createdAt)===stamp(b.createdAt)&&a.id<b.id;""")
rep("dateFormat.format(new Date(Date.parse(row.deadline)-1))+'（日本時間） ／ 匿名'","deadlineLabel283(row.deadline)+'（日本時間） ／ 匿名'")
(root/'team-notes-283.js').write_text(x)
x=p.read_text()
rep('./team-notes-279.js?v=279','./team-notes-283.js?v=283')
rep('更新282','更新283');p.write_text(x)
