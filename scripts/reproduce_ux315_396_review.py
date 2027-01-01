"""Rebuild the frozen #124 UX396 review artifact from exact #120 test assets.

Offline only. Neither a delivery bundle nor a deployment tool. Input is never
modified. The output wrapper is exclusively created; dist appears by rename
only after the entire manifest has been checked.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "ux315_396_review_manifest.json"
MANIFEST_SHA = "3e9216ee1c2dda91cb4a668d7ad218faf635b3978696c80603cbdc253351a7bf"
ARTIFACT_SHA = "8f8707324a6c91d8ecf32c700c784561f42f7677aac087c1f178e208f0e895fb"
BASE_INDEX = "9384d904afd42ffa4e414bea8985ae7797e7e10f1f48df1d8082e90a60883b1d"
FINAL_INDEX = "4c324b2068056f85dd65a0ad84d9cb581800321f5d7d420749e8d4aa9e98f375"


def checked_bytes(path, expected):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError(f"Not a regular file: {path.name}")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Hash mismatch: {path.name}")
    return data


def flat_names(root, expected):
    for name in expected:
        if not name or name in (".", "..") or "/" in name or "\\" in name:
            raise ValueError("Unsafe manifest filename")
    actual = {p.name for p in root.iterdir()}
    if actual != set(expected):
        raise ValueError("Input/output file list differs from the frozen manifest")


def verify_tree(root, expected):
    flat_names(root, expected)
    for name, digest in expected.items():
        checked_bytes(root / name, digest)


def artifact_digest(root, expected):
    verify_tree(root, expected)
    h = hashlib.sha256()
    for name in sorted(expected):
        h.update(name.encode() + b"\0")
        h.update(bytes.fromhex(expected[name]))
    return h.hexdigest()


def reproduce(source, output):
    if not stat.S_ISDIR(source.lstat().st_mode):
        raise ValueError("Input must be a real directory")
    source = source.resolve()
    output = output.absolute()
    # Parent must already exist, and the output must not be inside the input.
    output = output.parent.resolve(strict=True) / output.name
    if output.exists() or output.is_symlink():
        raise FileExistsError("Output already exists; choose a new path")
    if source == output or source in output.parents:
        raise ValueError("Output must be separate from input")

    manifest = json.loads(checked_bytes(MANIFEST, MANIFEST_SHA))
    if manifest["artifact_sha256"] != ARTIFACT_SHA:
        raise ValueError("Manifest artifact mismatch")
    steps = manifest["steps"]
    if [s["ux"] for s in steps] != list(range(315, 397)):
        raise ValueError("Unexpected overlay sequence")
    expected = manifest["input_files"].copy()
    final = manifest["output_files"]
    if expected["index.html"] != BASE_INDEX or final["index.html"] != FINAL_INDEX:
        raise ValueError("Wrong baseline or final index")
    flat_names(source, expected)
    # Pin all scripts before executing any of them; never run a changed or
    # missing overlay from a newer branch, even with Python -O.
    script_bytes = {}
    for step in steps:
        name = step["script"]
        if not name.startswith(f"prepare_ux{step['ux']}_") or Path(name).name != name:
            raise ValueError("Unexpected overlay script")
        script_bytes[name] = checked_bytes(HERE / name, step["sha256"])

    with tempfile.TemporaryDirectory(prefix=".ux-review-", dir=output.parent) as tmp:
        scratch = Path(tmp)
        dist = scratch / "dist"
        code = scratch / "overlays"
        dist.mkdir()
        code.mkdir()
        for name, digest in expected.items():
            (dist / name).write_bytes(checked_bytes(source / name, digest))
        for name, blob in script_bytes.items():
            (code / name).write_bytes(blob)
        for step in steps:
            if expected["index.html"] != step["input_index"]:
                raise ValueError("Overlay predecessor mismatch")
            subprocess.run(
                [sys.executable, "-I", "-B", "-O", str(code / step["script"]), str(dist)],
                cwd=scratch, check=True, capture_output=True, timeout=30,
            )
            expected.update(step["output_files"])
            verify_tree(dist, expected)
            print(f"UX{step['ux']} verified {expected['index.html'][:12]}", flush=True)
        if expected != final or artifact_digest(dist, final) != ARTIFACT_SHA:
            raise ValueError("Final artifact mismatch")
        # Source must remain unchanged throughout this operation.
        verify_tree(source, manifest["input_files"])
        # Exclusive mkdir never overwrites an existing user path. The
        # independently validated dist is committed under our new wrapper.
        output.mkdir(exist_ok=False)
        try:
            dist.rename(output / "dist")
        except BaseException:
            output.rmdir()
            raise
    print(f"REVIEW ONLY: {len(steps)} overlays, {len(final)} files, {ARTIFACT_SHA}")
    print("Not a complete runtime delivery bundle. No deployment performed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        reproduce(args.source, args.output)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"REJECT: {error}\n")


if __name__ == "__main__":
    main()
