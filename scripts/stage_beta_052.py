"""Create an unpublished, pinned SAKURA ONE beta cutover package. No network or DB writes."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from build_beta_052 import ROOT, build, canonical_site_origin

sys.path.insert(0, str(ROOT / "tests"))
from build_beta_upgrade_rehearsal_052 import DRAFTS, TX_LINE, selected_sql

BETA_URL = "https://ueyiqauadzsghsvwchhj.supabase.co"
SHA = re.compile(r"[0-9a-f]{40}")
BLOCKERS = ["verified_target_backup", "approved_distinct_host", "target_schema_and_access",
            "actual_email_and_invitation", "owner_phone_check"]


def git(root, *args):
    return subprocess.check_output(("git", "-C", str(root), *args), stderr=subprocess.PIPE)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def static_inventory(path):
    files = {}
    for entry in sorted(path.iterdir()):
        if not entry.is_file() or entry.is_symlink():
            raise ValueError("Expected flat static assets; unexpected directory or link.")
        content = entry.read_bytes()
        files[entry.name] = {"sha256": sha(content), "bytes": len(content)}
    return files


def check_snapshot(root, commit, files):
    if not SHA.fullmatch(commit) or git(root, "rev-parse", "HEAD").decode().strip() != commit:
        raise ValueError("Pass the exact full SHA for the checked-out candidate.")
    if git(root, "status", "--porcelain", "--untracked-files=no"):
        raise ValueError("Tracked source changes exist; stage only a reviewed commit.")
    for name in files:
        path = root / name
        if path.is_symlink() or not path.is_file() or git(root, "show", f"{commit}:{name}") != path.read_bytes():
            raise ValueError(f"Source file differs from the pinned commit: {name}")


def stage(commit, site_origin, anon_key, output, *, root=ROOT, beta_url=BETA_URL):
    site_origin = canonical_site_origin(site_origin)
    if output.exists() or output.is_symlink():
        raise FileExistsError("Refusing to overwrite an existing package.")
    drafts = [f"drafts/{name}.sql" for name in DRAFTS]
    checks = ["scripts/check_beta_schema_052.sql", "scripts/check_beta_access_052.sql"]
    build_sources = ["index.html","manifest.webmanifest","scripts/build_beta_052.py",
                     "scripts/beta_offline_052.html","scripts/beta_worker_052.js",
                     "tests/build_beta_upgrade_rehearsal_052.py"]
    check_snapshot(root, commit, [*build_sources, *drafts, *checks])
    for name in drafts:
        selected_sql(root / name)  # same patch and transaction contract as the rehearsal
    for name in checks:
        if any(TX_LINE.fullmatch(line) for line in (root / name).read_text().splitlines()):
            raise ValueError("Unexpected transaction control in a read-only check.")

    with TemporaryDirectory(dir=output.parent) as directory:
        package = Path(directory) / "package"
        package.mkdir()
        site = package / "site"
        audit = package / "audit"
        audit.mkdir()
        build(beta_url, anon_key, site_origin, site, root=root)
        generated = {"index.html","manifest.webmanifest","offline.html","sw.js"}
        inventory = static_inventory(site)
        check_snapshot(root, commit, sorted(set(inventory) - generated))
        manifest = {
            "sourceCommit": commit, "betaProject": beta_url, "siteOrigin": site_origin, "published": False,
            "gatesNotVerifiedByStaging": BLOCKERS, "siteFiles": inventory,
            "orderedSql": [{"path": name, "sha256": sha((root / name).read_bytes())} for name in drafts],
            "readOnlyChecks": [{"path": name, "sha256": sha((root / name).read_bytes())} for name in checks],
        }
        (audit / "candidate.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if output.exists() or output.is_symlink():
            raise FileExistsError("Refusing to overwrite an existing package.")
        package.rename(output)
    return manifest


def verify(output, *, root=ROOT, beta_url=BETA_URL):
    audit = output / "audit/candidate.json"
    if any(path.is_symlink() for path in (output, output / "site", audit.parent, audit)):
        raise ValueError("Package paths must not be symbolic links.")
    manifest = json.loads(audit.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or manifest.get("betaProject") != beta_url:
        raise ValueError("Unexpected beta project.")
    commit = manifest.get("sourceCommit")
    if not isinstance(commit, str) or not SHA.fullmatch(commit):
        raise ValueError("Missing or invalid source revision.")
    if manifest.get("published") is not False or manifest.get("gatesNotVerifiedByStaging") != BLOCKERS:
        raise ValueError("Expected an unpublished candidate; review the source independently.")
    origin = manifest.get("siteOrigin")
    if origin != canonical_site_origin(origin):
        raise ValueError("Staged beta hostname does not match the browser origin format.")
    if manifest.get("siteFiles") != static_inventory(output / "site"):
        raise ValueError("Staged assets changed; regenerate from the reviewed source.")
    # The manifest and site are writable together. Independently rebuild from
    # the reviewed checkout, including the SQL order and both catalog checks.
    page = (output / "site/index.html").read_text(encoding="utf-8")
    keys = re.findall(r"^const key='([^']+)';$", page, re.MULTILINE)
    if len(keys) != 1:
        raise ValueError("Expected one beta browser key.")
    with TemporaryDirectory() as directory:
        expected = stage(commit, origin, keys[0], Path(directory) / "candidate",
                         root=root, beta_url=beta_url)
    if expected != manifest:
        raise ValueError("Staged candidate differs from the reviewed checkout.")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    create = sub.add_parser("stage")
    create.add_argument("--commit", required=True)
    create.add_argument("--site-origin", required=True)
    create.add_argument("--anon-key-file", type=Path, required=True)
    create.add_argument("--output", type=Path, required=True)
    check = sub.add_parser("verify")
    check.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.action == "stage":
            manifest = stage(args.commit,args.site_origin,args.anon_key_file.read_text(encoding="utf-8").strip(),args.output)
        else:
            manifest = verify(args.output)
        print(f"Unpublished beta candidate {manifest['sourceCommit']}; pending gates must be checked separately.")
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
