"""Generate exact body from existing historical function definitions. Defaults only;
explicit team OFF and all individual consent/revision/role checks are retained."""
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/'drafts/historical_team_records_v1.sql').read_text()
names=['setting','consent','rows','options']
parts=['alter table private.historical_team_visibility_v1 alter column enabled set default true;']
for name in names:
 pat=r'create function private\.historical_record_'+name+r'_v1\(.*?\nend \$\$;'
 hits=re.findall(pat,src,flags=re.S);assert len(hits)==1,name
 body=hits[0].replace('create function','create or replace function',1)
 if name=='setting':
  old="return coalesce((select enabled from private.historical_team_visibility_v1 where team_id=t),false);"
  assert body.count(old)==1;body=body.replace(old,old.replace(',false)',',true)'))
 else:
  old="exists(select 1 from private.historical_team_visibility_v1 where team_id=t and enabled)"
  n=2 if name=='consent' else 1;assert body.count(old)==n,(name,body.count(old))
  body=body.replace(old,"coalesce((select enabled from private.historical_team_visibility_v1 where team_id=t),true)")
 parts.append(body)
out='\n\n'.join(parts)+'\n'
(ROOT/'drafts/historical_default_open_v1.sql').write_text(out)
