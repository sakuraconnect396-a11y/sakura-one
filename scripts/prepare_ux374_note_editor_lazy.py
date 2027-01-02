"""Review only: defer unopened note edit forms, retaining recoverable drafts."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1])
idx=root/'index.html';js=root/'team-notes-ux370.js'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if sha(idx)!='b24dc86ae7fe3c4b4de8d7cca20fbfc0c8e205bcd22dc91b724e1b29b1dfce8c' or sha(js)!='cf941df9cd4672b1aee00533b8078c805c0ed53998cff11711257ec983b27c1a':
 raise ValueError('Unexpected UX373 or notes baseline')
out=root/'team-notes-ux374.js'
if out.exists():raise ValueError('Output already exists')
s=js.read_text();h=idx.read_text()
old="""          edit.append(editSummary,formFor(row));
          if(edit.querySelector('[data-restore-draft]'))edit.open=true;
          card.append(edit);"""
new="""          edit.append(editSummary);
          const key=team+'|'+row.id;
          const mountEditUx374=()=>{
            if(!notesValid()||!edit.isConnected||edit.querySelector('form'))return;
            edit.append(formFor(row));
          };
          // Recovery controls must be apparent immediately; clean forms only
          // need their fields once the coach opens the editor.
          if(drafts.has(key)||uncertain.has(key)||pendingNotes.has(key)){
            edit.append(formFor(row));
            if(edit.querySelector('[data-restore-draft]'))edit.open=true;
          }
          edit.addEventListener('toggle',()=>{if(edit.open)mountEditUx374();});
          card.append(edit);"""
if s.count(old)!=1 or h.count('team-notes-ux370.js')!=1:raise ValueError('Ambiguous notes overlay')
out.write_text(s.replace(old,new,1));idx.write_text(h.replace('team-notes-ux370.js','team-notes-ux374.js',1))
print(sha(idx),sha(out))
