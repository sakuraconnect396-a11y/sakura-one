"""Independent review only: defer hidden current-month history DOM until opened."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='09ee18ef8c56401ac84a81f9e7f2156fd0dd1f15eb059bdb50d7bc5f5c6f2a05':
    raise ValueError('Unexpected UX410 baseline')
s=raw.decode('utf-8')
old='''   const body=document.createElement('div');past.append(title,body);menus.append(past);
   pastRows276.forEach(row=>appendHomeRow276(row,body));'''
new='''   const body=document.createElement('div');past.append(title,body);menus.append(past);
   // Use only the rows already verified for this month and account. Do not
   // build the hidden history until requested; retain its details on reopen.
   let renderedUx411=false;
   past.addEventListener('toggle',()=>{
    if(!past.open||renderedUx411||!past.isConnected||!valid())return;
    renderedUx411=true;
    pastRows276.forEach(row=>appendHomeRow276(row,body));
   });'''
if s.count(old)!=1:raise ValueError('Ambiguous home history anchor')
p.write_bytes(s.replace(old,new,1).encode('utf-8'))
print(sha256(p.read_bytes()).hexdigest())
