"""Apply just the sibling fee UI to the Codex beta build already deployed via Sites.

This is an offline, deliberately narrow overlay. It raises before writing files
if an integration marker has moved. Never supplies a URL, key, or toggle.
"""
from pathlib import Path
import argparse
import hashlib
import re

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("coach-sibling-fees-v1.mjs", "parent-fees-v1.mjs",
           "coach-fee-enrollment-v1.mjs", "coach-fee-receipts-v1.mjs")


def once(page, old, new):
    if page.count(old) != 1:
        raise ValueError("Expected exactly one beta integration marker: " + old[:80])
    return page.replace(old, new, 1)


def block(page, start, end):
    if page.count(start) != 1:
        raise ValueError("Unexpected block header: " + start)
    pos = page.index(start)
    return page[pos:page.index(end, pos + len(start))]


def upgrade(dist):
    path = dist / "index.html"
    page = path.read_text()
    original = page
    source = (ROOT / "index.html").read_text()
    if "const rawPagesPreviewV1=false;" not in page or "β版 0.52" not in page:
        raise ValueError("Not a beta package")
    urls = re.findall(r"(?m)^const base='(https://[a-z0-9]{20}\.supabase\.co)';$", page)
    if urls != ["https://ueyiqauadzsghsvwchhj.supabase.co"] or any((dist / m).exists() for m in MODULES):
        raise ValueError("Use the existing dedicated beta package without the fee overlay")

    css = block(source, ".sibling-fee-editor-v1 fieldset", "\n\n.family-period-v1")
    page = once(page, "#familyQuickV1 button::after", css + "\n#familyQuickV1 button::after")
    details = block(source, '<details id="coachSiblingFeeV1"', '<details id="clubFinance041"')
    page = once(page, '<details id="clubFinance041"', details + '<details id="clubFinance041"')
    for start,end in [
        ("async function request(path,opts={}){", "function showPassword31("),
        ("function appendParentFees035(", "const scheduleKinds037="),
        ("function closeFinance041(){", "async function openFinance041(){"),
    ]:
        page = once(page,block(page,start,end),block(source,start,end))
    hook = block(source, "$('coachSiblingFeeV1').ontoggle=", "$('clubFinance041').ontoggle=")
    page = once(page, "$('clubFinance041').ontoggle=", hook + "$('clubFinance041').ontoggle=")

    # Preserve Codex's child picker and its schedule synchronization when adding fees.
    old = """  content.replaceChildren();
  appendMemberAthlete035(content,team,athlete,'parent',session);
  appendParentFees035(content,team,athlete,session);
  updateMemberTab035(panel,$('manage45').dataset.cloudTab);"""
    new = """  const feeWasOpen=!!content.querySelector('[data-team-fee039][open]:not([hidden])');
  content.replaceChildren();
  appendMemberAthlete035(content,team,athlete,'parent',session);
  const fee=appendParentFees035(content,team,athlete,session);
  updateMemberTab035(panel,$('manage45').dataset.cloudTab);
  if(feeWasOpen&&!fee.hidden)fee.open=true;"""
    page = once(page,old,new)

    anchor = """ if(coach)return;
 const items="""
    page = once(page,anchor,""" if(coach)return;
 if(parent&&[...$('member22').querySelectorAll('[data-team-fee039]')]
      .some(el=>teamSettings039.get(el.dataset.teamFee039)?.show_fees!==false)){
  const fees=scheduleButton037('月謝の確認',()=>{
   chooseCloudTab49('records');
   const fee=[...$('member22').querySelectorAll('[data-team-fee039]')].find(el=>!el.hidden);
   if(!fee){$('recordsTab49').focus();return;}
   fee.open=true;
   fee.firstElementChild.focus({preventScroll:true});
   fee.scrollIntoView({block:'start'});
  });
  fees.setAttribute('aria-label','月謝の確認');
  group.append(fees);
 }
 const items=""")
    if re.findall(r"(?m)^const (?:base|key)=.*?;$",page)!=re.findall(r"(?m)^const (?:base|key)=.*?;$",original):
        raise ValueError("Beta configuration changed")

    worker = dist / "sw.js"
    sw = worker.read_text()
    digest = hashlib.sha256(page.encode())
    for module in MODULES:
        digest.update((ROOT / module).read_bytes())
    sw, count = re.subn(r'(?<=offline-)[0-9a-f]{12}(?=")',digest.hexdigest()[:12],sw)
    if count != 1:
        raise ValueError("Unexpected beta cache marker")
    path.write_text(page)
    worker.write_text(sw)
    for fname in MODULES:
        (dist / fname).write_bytes((ROOT / fname).read_bytes())


if __name__ == "__main__":
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("dist", type=Path)
    upgrade(cmd.parse_args().dist)
