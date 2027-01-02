"""Offline positive and negative tests using exact, synthetic review assets.

Pass the known #120 review input directory, not a live deployment.
"""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
RUNNER = "reproduce_ux315_410_review.py"
MANIFEST = "ux315_410_review_manifest.json"
M = json.loads((SCRIPTS / MANIFEST).read_text())


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def digest(root):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.iterdir()}


def run(scripts, source, output, success, label, expected_error=None):
    before = set(output.parent.iterdir())
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-O", str(scripts / RUNNER),
         str(source), str(output)], capture_output=True, text=True, timeout=180,
    )
    check((result.returncode == 0) == success, f"{label}: {result.stderr}")
    if success:
        check(digest(output / "dist") == M["output_files"], "Output differs")
        check("96 overlays, 99 files" in result.stdout, "Incomplete reproduction")
        check(set(output.iterdir()) == {output / "dist"}, "Unexpected wrapper items")
        check(set(output.parent.iterdir()) == before | {output}, "Scratch leak")
    else:
        check("REJECT:" in result.stderr, f"{label}: no rejection diagnostic")
        if expected_error:
            check(expected_error in result.stderr, f"{label}: wrong rejection reason")
        check(set(output.parent.iterdir()) == before, f"{label}: partial output or scratch")
    print("PASS", label, flush=True)


def main(source):
    source = source.resolve()
    check(digest(source) == M["input_files"], "Wrong test input")
    with tempfile.TemporaryDirectory(prefix="ux-repro-test-") as temp:
        t = Path(temp)
        scripts = t / "scripts"
        scripts.mkdir()
        for name in [RUNNER, MANIFEST] + [s["script"] for s in M["steps"]]:
            shutil.copyfile(SCRIPTS / name, scripts / name)
        run(scripts, source, t / "good", True, "exact 96-step rebuild under -O")
        existing = t / "existing"
        existing.mkdir()
        (existing / "keep.txt").write_text("do not overwrite")
        run(scripts, source, existing, False, "existing output", "already exists")
        check((existing / "keep.txt").read_text() == "do not overwrite", "Overwritten")
        check(set(existing.iterdir()) == {existing / "keep.txt"}, "Existing path changed")
        run(scripts, source, source / "forbidden-output", False,
            "output nested in source", "separate from input")
        fixture = t / "input-copy"
        shutil.copytree(source, fixture)
        for name, label in (("index.html", "corrupt base index"),
                            ("parent-inbox-307.mjs", "corrupt module"),
                            ("team-notes-283.js", "corrupt pinned note module"),
                            ("reflection-app-242.mjs", "corrupt pinned reflection module"),
                            ("ranking-share-167.mjs", "corrupt ranking source module")):
            path = fixture / name
            original = path.read_bytes()
            path.write_bytes(original + b"\nchanged\n")
            run(scripts, fixture, t / "bad", False, label, "Hash mismatch")
            path.write_bytes(original)
        (fixture / "parent-fees-268.mjs").unlink()
        run(scripts, fixture, t / "bad", False, "missing module", "file list differs")
        shutil.copyfile(source / "parent-fees-268.mjs", fixture / "parent-fees-268.mjs")
        (fixture / "unexpected.txt").write_text("synthetic extra")
        run(scripts, fixture, t / "bad", False, "extra file", "file list differs")
        (fixture / "unexpected.txt").unlink()
        # A symlink to an otherwise identical, authorized fixture must fail.
        (fixture / "parent-fees-268.mjs").unlink()
        (fixture / "parent-fees-268.mjs").symlink_to(source / "parent-fees-268.mjs")
        run(scripts, fixture, t / "bad", False, "symlink", "Not a regular file")
        (fixture / "parent-fees-268.mjs").unlink()
        shutil.copyfile(source / "parent-fees-268.mjs", fixture / "parent-fees-268.mjs")
        overlay = scripts / M["steps"][-1]["script"]
        data = overlay.read_bytes()
        overlay.write_bytes(data + b"\n# modified\n")
        run(scripts, fixture, t / "bad", False, "changed script", "Hash mismatch")
        overlay.unlink()
        run(scripts, fixture, t / "bad", False, "missing script")
        overlay.write_bytes(data)
        # Pin every script up front, including early and final overlays.
        extra_overlay = scripts / M["steps"][69]["script"]
        extra_data = extra_overlay.read_bytes()
        extra_overlay.write_bytes(extra_data + b"\n# stale additional overlay\n")
        run(scripts, fixture, t / "bad", False, "changed UX384 overlay", "Hash mismatch")
        extra_overlay.write_bytes(extra_data)
        # The new ranking transformer is also pinned before any execution.
        ranking_overlay = scripts / M["steps"][80]["script"]
        ranking_data = ranking_overlay.read_bytes()
        ranking_overlay.write_bytes(ranking_data + b"\n# changed ranking overlay\n")
        run(scripts, fixture, t / "bad", False, "changed UX395 ranking overlay", "Hash mismatch")
        ranking_overlay.write_bytes(ranking_data)
        # Recently incorporated overlays are pinned before any execution.
        for ux in (397, 402, 405, 407, 408, 409, 410):
            added = scripts / M["steps"][ux - 315]["script"]
            saved = added.read_bytes()
            added.write_bytes(saved + b"\n# changed additional overlay\n")
            run(scripts, fixture, t / "bad", False, f"changed UX{ux} overlay", "Hash mismatch")
            added.write_bytes(saved)
        old_overlay = scripts / M["steps"][15]["script"]
        old_data = old_overlay.read_bytes()
        old_overlay.write_bytes(old_data + b"\n# stale baseline script\n")
        run(scripts, fixture, t / "bad", False, "changed early script", "Hash mismatch")
        old_overlay.write_bytes(old_data)
        manifest = scripts / MANIFEST
        data = manifest.read_bytes()
        altered = json.loads(data)
        altered["steps"][0], altered["steps"][1] = altered["steps"][1], altered["steps"][0]
        manifest.write_text(json.dumps(altered))
        run(scripts, fixture, t / "bad", False, "reordered overlay manifest", "Hash mismatch")
        altered["steps"].pop()
        manifest.write_text(json.dumps(altered))
        run(scripts, fixture, t / "bad", False, "truncated overlay manifest", "Hash mismatch")
        manifest.write_bytes(data)
        check(digest(fixture) == M["input_files"], "Fixture changed")
    check(digest(source) == M["input_files"], "Source changed")
    print("PASS input unchanged and failed outputs absent")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
