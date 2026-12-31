"""Review-only: expose the existing supported other weather value in diary forms."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if hashlib.sha256(raw).hexdigest()!='87402555ff8d1284f8758f23677e652aa7fdf93074de04b14631919d392f6764':
 raise ValueError('Unexpected UX361 baseline')
s=raw.decode()
old=''' for(const [key,[icon,name]] of Object.entries(diaryWeather036)){
  if(key==="other")continue;
  const button=document.createElement('button'),mark=document.createElement('span');'''
new=''' // Keep the compact four choices for new logs. A historical valid
 // other value must be visible, selectable and clearable during edit.
 for(const [key,[icon,name]] of Object.entries(diaryWeather036)){
  if(key==="other"&&initial.weather!=="other")continue;
  const button=document.createElement('button'),mark=document.createElement('span');'''
if s.count(old)!=1:raise ValueError('Ambiguous diary weather anchor')
s=s.replace(old,new,1)
old_css='.diary-weather036 button{min-height:48px;padding:5px;font-size:.9rem}'
new_css='''/* Only weather text, not the shared five-face condition control. */
.diary-weather036[aria-label="天気"]{grid-template-columns:repeat(auto-fit,minmax(min(100%,max(50px,3.4rem)),1fr))}
.diary-weather036 button{min-height:48px;padding:5px;font-size:.9rem}'''
if s.count(old_css)!=1:raise ValueError('Ambiguous weather layout anchor')
p.write_bytes(s.replace(old_css,new_css,1).encode())
print(hashlib.sha256(p.read_bytes()).hexdigest())
