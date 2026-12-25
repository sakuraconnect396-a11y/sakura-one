"""Beta175 -> retain refresh focus and success feedback after a guarded note-list retry."""
from pathlib import Path
import hashlib,sys
dist=Path(sys.argv[1])/'dist';p=dist/'index.html';m=dist/'team-notes-172.js'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='5389969049edc157f6af7aa0b78f133e30f20ccbcb34378602e19ce626297f9b'
assert hashlib.sha256(m.read_bytes()).hexdigest()=='b4a02c0df8844dcc76eaa023906d70a301d99ebb2d053ac349a29fece41a383c'
s=m.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a));s=s.replace(a,b)
replace("if (focus === 'team') select.focus({preventScroll:true});","if (focus === 'team') select.focus({preventScroll:true});\n    else if(focus==='refresh')refresh.focus({preventScroll:true});")
replace("let invalidated = false, parentLoading = false, refreshed = false;","let invalidated = false, parentLoading = false, refreshed = focus==='refresh';")
replace("if(invalidated&&audienceReady){rerender();return;}","if(invalidated&&audienceReady){rerender('refresh');return;}")
new=dist/'team-notes-176.js';assert not new.exists();new.write_text(s)
s=p.read_text()
replace('src="./team-notes-172.js?v=172"','src="./team-notes-176.js?v=176"')
replace('更新175','更新176');p.write_text(s)
print('index',hashlib.sha256(p.read_bytes()).hexdigest(),'js',hashlib.sha256(new.read_bytes()).hexdigest())
