"""Offline file pairing only. No credentials, extraction, restore or DB access."""
import argparse
import os
from datetime import datetime, timezone
from pathlib import Path
import re
from restore_production_owner_v1 import verify_manifest


def pair(production, beta, frozen_at):
    for archive, manifest in _components(production, beta, frozen_at):
        verify_manifest(archive, manifest)


def _components(production, beta, frozen_at):
    if frozen_at.tzinfo is None or frozen_at.utcoffset() is None:
        raise ValueError("Freeze time needs an explicit timezone")
    now = datetime.now(timezone.utc)
    seen = set()
    filesets = []
    for origin, manifest in [('production', production), ('beta', beta)]:
        match = re.fullmatch('sakura-' + origin + r'-([0-9]{8}T[0-9]{6}Z)-SHA256SUMS', manifest.name)
        if not match:
            raise ValueError("Manifest has the wrong source or name")
        stamp = datetime.strptime(match[1], '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc)
        if not frozen_at <= stamp <= now:
            raise ValueError("Snapshot outside the write freeze")
        if manifest.parent.resolve(strict=True) != manifest.parent.absolute():
            raise ValueError("Noncanonical archive directory")
        if manifest.parent.stat().st_uid != os.getuid():
            raise ValueError("Directory owner mismatch")
        prefix = manifest.name.removesuffix('SHA256SUMS')
        files = [manifest.with_name(prefix + suffix) for suffix in ('database.dump.gpg', 'roles.sql.gpg')]
        for p in [manifest, *files]:
            st = p.lstat()
            key = (st.st_dev, st.st_ino)
            if not p.is_file() or p.is_symlink() or st.st_nlink != 1 or key in seen or not st.st_size or st.st_uid != os.getuid():
                raise ValueError("Invalid, linked or reused archive component")
            seen.add(key)
        for f in files:
            filesets.append((f, manifest))
    return filesets


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--production', type=Path, required=True)
    parser.add_argument('--beta', type=Path, required=True)
    parser.add_argument('--frozen-at', type=datetime.fromisoformat, required=True)
    args = parser.parse_args()
    try:
        pair(args.production, args.beta, args.frozen_at)
    except (ValueError, RuntimeError, OSError):
        parser.error("Hold cutover. Check both origins, freeze time, ownership and checksums.")
    print("PASS two file sets and checksums only. Separate decryption and restore checks required.")
