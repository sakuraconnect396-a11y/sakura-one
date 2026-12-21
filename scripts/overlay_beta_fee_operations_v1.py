"""Stage the fee operations on an already sibling-enabled, unpacked beta.

Offline only. Requires reviewed digests of the HTML, worker and both fee modules. This
does not fetch a package, apply SQL or publish; never run it on a live path.
"""
import argparse
import hashlib
from pathlib import Path
import re

from overlay_beta_sibling_fees_v1 import ROOT, block, once

MODULES = ("coach-fee-enrollment-v1.mjs", "coach-fee-receipts-v1.mjs")
REQUIRED = ("coach-sibling-fees-v1.mjs", "parent-fees-v1.mjs")
MARKER = "    api:coachSiblingFeesApi({request,list:scheduleRows037,team,active}),onSaved:clear});\n"
BOUNDARY = "  }\n }catch{if(active())root.textContent='設定画面を開けませんでした。通信を確認して、閉じてから開き直してください。';}"
HOOK = "$('coachSiblingFeeV1').ontoggle="
NEXT = "$('clubFinance041').ontoggle="
OLD_TITLE = '<details id="coachSiblingFeeV1" class="diary036" hidden><summary>月謝の兄弟割</summary>'
NEW_TITLE = OLD_TITLE.replace("月謝の兄弟割", "月謝の管理・兄弟割")
BETA = "https://ueyiqauadzsghsvwchhj.supabase.co"
CACHE = re.compile(r'(?<=offline-)[0-9a-f]{12}(?=")')
PARENT_CARD_GUIDANCE = """   const alreadyPaid=el(article,'p',null,'fee-guide-v1');
   el(alreadyPaid,'strong','すでに支払った方：');
   alreadyPaid.append('払い直さず、コーチの確認をお待ちください。');
"""
PARENT_SUMMARY_GUIDANCE = """ if([...current,...waiting,...upcoming].some(f=>f.tone==='waiting')){
  const warning=el(root,'p',null,'fee-guide-v1');
  el(warning,'strong','確認待ちの月謝をすでに支払った方へ');
  el(warning,'span','払い直さず、コーチの確認をお待ちください。').style.display='block';
 }
"""
PARENT_CARD = " function card(panel,fee,{future=false}={}){\n"


def parent_previous_copy(current):
    """Accept the previous wording/layout only, never replace unrelated parent logic."""
    prior = once(current, "['unpaid','コーチの支払い確認はまだです']", "['unpaid','確認待ち']")
    prior = once(prior, "'ほかの月で支払い確認が済んでいない分'", "'ほかの月の確認待ち'")
    prior = once(prior, PARENT_CARD_GUIDANCE, "")
    return once(prior, PARENT_CARD, PARENT_SUMMARY_GUIDANCE + PARENT_CARD)



def digest(data):
    return hashlib.sha256(data).hexdigest()


def upgrade(dist, *, index_sha256, worker_sha256, sibling_sha256, parent_sha256, root=ROOT):
    html, worker = dist / "index.html", dist / "sw.js"
    for file in (html, worker, *(dist / name for name in REQUIRED)):
        if file.is_symlink() or not file.is_file():
            raise ValueError("Not a local sibling-enabled beta package: " + file.name)
    index_data, worker_data = html.read_bytes(), worker.read_bytes()
    reviewed = ((html.name, index_data, index_sha256), (worker.name, worker_data, worker_sha256),
                (REQUIRED[0], (dist / REQUIRED[0]).read_bytes(), sibling_sha256),
                (REQUIRED[1], (dist / REQUIRED[1]).read_bytes(), parent_sha256))
    for name, data, expected in reviewed:
        if digest(data) != expected:
            raise ValueError(f"Beta source changed since review: {name}; start from the new version")
    original = index_data.decode("utf-8")
    urls = re.findall(r"(?m)^const base='([^']+)';$", original)
    if urls != [BETA] or "const rawPagesPreviewV1=false;" not in original or "β版 0.52" not in original:
        raise ValueError("Only the existing dedicated beta is allowed")
    for name in MODULES:
        if name in original or (dist / name).exists() or (dist / name).is_symlink():
            raise ValueError("Beta already contains a new month-fee module; inspect manually")
    existing_hook = block(original, HOOK, NEXT)
    repo_hook = block((root / "index.html").read_text(encoding="utf-8"), HOOK, NEXT)
    if existing_hook.count(MARKER + BOUNDARY) != 1 or repo_hook.count(MARKER) != 1 or repo_hook.count(BOUNDARY) != 1:
        raise ValueError("Existing fee hook changed; inspect before overlaying")
    extra = repo_hook.split(MARKER, 1)[1].split(BOUNDARY, 1)[0]
    if any(extra.count("import('./" + name + "')") != 1 for name in MODULES):
        raise ValueError("New fee integrations changed; inspect them before overlaying")
    updated = once(original, existing_hook, once(existing_hook, MARKER + BOUNDARY, MARKER + extra + BOUNDARY))
    updated = once(updated, OLD_TITLE, NEW_TITLE)
    if re.findall(r"(?m)^const (?:base|key)=.*?;$", updated) != re.findall(r"(?m)^const (?:base|key)=.*?;$", original):
        raise ValueError("Beta connection settings changed")
    modules = {name: (root / name).read_bytes() for name in MODULES}
    parent_source = reviewed[3][1]
    parent_candidate = (root / REQUIRED[1]).read_bytes()
    if parent_source != parent_candidate:
        if parent_source != parent_previous_copy(parent_candidate.decode("utf-8")).encode("utf-8"):
            raise ValueError("Parent fee module has unrelated changes; inspect before overlaying")
        modules[REQUIRED[1]] = parent_candidate
    updated_bytes = updated.encode("utf-8")
    hashed = hashlib.sha256(updated_bytes)
    for data in modules.values():
        hashed.update(data)
    sw, count = CACHE.subn(hashed.hexdigest()[:12], worker_data.decode("utf-8"))
    if count != 1 or sw.encode("utf-8") == worker_data:
        raise ValueError("Unexpected beta worker cache marker")
    # No writes before all validation. Replace these files only in the staging copy.
    html.write_bytes(updated_bytes)
    worker.write_bytes(sw.encode("utf-8"))
    for name, data in modules.items():
        (dist / name).write_bytes(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", type=Path)
    parser.add_argument("--index-sha256", required=True)
    parser.add_argument("--worker-sha256", required=True)
    parser.add_argument("--sibling-sha256", required=True)
    parser.add_argument("--parent-sha256", required=True)
    args = parser.parse_args()
    upgrade(args.dist, index_sha256=args.index_sha256, worker_sha256=args.worker_sha256,
            sibling_sha256=args.sibling_sha256, parent_sha256=args.parent_sha256)
