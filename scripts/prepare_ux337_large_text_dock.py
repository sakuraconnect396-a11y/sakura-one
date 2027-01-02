"""Keep all signed-in tabs readable at enlarged text without growing the fixed dock."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='843a6d3f5d1141e51c3761fcbbb46753da45855cb1c3381dd48720b545a81335':
 raise ValueError('Unexpected base; review current source before integration')
s=p.read_text()
anchor='</style><style id="requiredSetup259Style">'
if s.count(anchor)!=1:raise ValueError('Unexpected nav style anchor')
# Query the fixed nav's own width, not the user's physical device width.
# No containing block is added to its ancestor. The labels, roles, handlers,
# aria state and both independent badges remain the same DOM nodes.
css='''
<style id="navLargeTextUx337">
#cloud20 #account20 #cloudNav49{container:large-text-dock-ux337 / inline-size;flex-wrap:wrap}
#cloud20 #account20 #cloudNav49 button{flex:1 1 auto;min-width:44px;width:auto}
#cloud20 #account20 #cloudNav49 .nav-label247{width:auto;max-width:100%}
@container large-text-dock-ux337 (max-width:13.5rem){
 #cloud20 #account20 #cloudNav49 button{
  flex:1 1 calc((100% - 4px)/3);min-width:0;min-height:44px;
  flex-direction:row;flex-wrap:wrap;align-items:center;justify-content:center;
  gap:2px;padding:4px 1px;
 }
 #cloud20 #account20 #cloudNav49 .nav-label247{width:auto;max-width:100%;text-align:center}
 #cloud20 #account20 #cloudNav49 .nav-icon247{display:none}
 #cloud20 #account20 #cloudNav49 .nav-icon247:has(#setupNavBadge259:not([hidden])){display:flex;order:2;position:static}
 #cloud20 #account20 #cloudNav49 .nav-icon247 svg{display:none}
 #cloud20 #account20 #cloudNav49 #setupNavBadge259{position:static;min-width:1em;min-height:1em;padding:0 .18em}
 #cloud20 #account20 #cloudNav49 #chatUnreadBadgeV1:not([hidden]){position:static}
}
</style>
'''
# Put after both original style blocks: the pending-setup badge styles must
# not override the large-text inline badge positioning.
a=s.index(anchor)+len(anchor)
end=s.index('</style>',a)+len('</style>')
p.write_text(s[:end]+css+s[end:])
print(hashlib.sha256(p.read_bytes()).hexdigest())
