"""Scale parent fee information with the user's reading size."""
from hashlib import sha256
from pathlib import Path
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='a8a86652c2cf128c1fc40b7e3c3c948f809cc0c53a2cdd2233a43d4d2978e6a4':
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
anchor='</style><style id="calendarDayEntry252Style">'
if x.count(anchor)!=1:raise ValueError('Unexpected style anchor')
css='''
/* UX341: monetary amounts, names, invoice detail and controls must scale
   with the parent reading size, not the legacy fixed 15px details rules. */
#cloud20 #account20 [data-team-fee039]{container:parent-fee-ux341 / inline-size}
#cloud20 #account20 [data-team-fee039] > summary,
#cloud20 #account20 [data-team-fee039] .parent-fees-v1 > button,
#cloud20 #account20 [data-team-fee039] .fee-card-v1 dl :is(dt,dd),
#cloud20 #account20 [data-team-fee039] .fee-family-name-v1{
 font-size:max(15px,.95rem);line-height:1.4;overflow-wrap:anywhere;
}
#cloud20 #account20 [data-team-fee039] :is(.fee-family-totals-v1 dd,.fee-family-amount-v1){
 font-size:1rem;line-height:1.4;overflow-wrap:anywhere;min-width:0;
}
#cloud20 #account20 [data-team-fee039] .fee-card-head-v1 .fee-state-v1{
 font-size:max(14px,.85rem);line-height:1.35;overflow-wrap:anywhere;
}
#cloud20 #account20 [data-team-fee039] .fee-card-v1 dl dd{min-width:0}
@container parent-fee-ux341 (max-width:12rem){
 #cloud20 #account20 [data-team-fee039] .fee-family-child-v1{grid-template-columns:minmax(0,1fr)}
 #cloud20 #account20 [data-team-fee039] .fee-family-child-v1 .fee-state-v1{max-width:100%;justify-self:start;text-align:left}
 #cloud20 #account20 [data-team-fee039] .fee-card-v1 dl{grid-template-columns:minmax(0,.9fr) minmax(0,1.1fr)}
 #cloud20 #account20 [data-team-fee039] .fee-family-totals-v1{grid-template-columns:minmax(0,1fr) minmax(0,auto)}
}
'''
p.write_text(x.replace(anchor,css+anchor))
print(sha256(p.read_bytes()).hexdigest())
