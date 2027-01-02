"""Review only: enlarge schedule section headings on all three role screens."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='36846e0b3154856d8bf4d081fb5319d58bc98f8fcbf39b6f6d84f4862cf57876':
 raise ValueError('Unexpected UX381 baseline; review integration first')
x=p.read_text()
a='.family-attendance-v1 .planner-modes button{min-height:44px;padding:4px;margin:0}'
b=a+'''
/* Existing adjacent attendance/makeup headings are only one line tall.
   Keep the native disclosure marker and expand the whole tap area. */
#cloud20 :is(#eventCreate47,#makeupCoach50,.family-attendance-v1,.family-makeup-ux382)>summary{
 min-height:44px;box-sizing:border-box;padding:8px 6px;align-content:center;
 border-block-end:1px solid #e5cbd8;overflow-wrap:anywhere;cursor:pointer;
}
#cloud20 :is(#eventCreate47,#makeupCoach50,.family-attendance-v1,.family-makeup-ux382)>summary:focus-visible{
 outline:2px solid #762347;outline-offset:-2px
}'''
c="head.textContent=athlete.name+'：振替申請';section.append(head,root);panel.append(section);"
d="section.classList.add('family-makeup-ux382');"+c
if x.count(a)!=1 or x.count(c)!=1:raise ValueError('Unexpected schedule section anchors')
p.write_text(x.replace(a,b).replace(c,d))
print(sha256(p.read_bytes()).hexdigest())
