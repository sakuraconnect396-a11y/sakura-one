"""Offline comparison for two independent snapshots of the private album bucket."""
import argparse
import csv
import hashlib
from pathlib import Path
import stat
import sys

FIELDS = ['id', 'team_id', 'album_id', 'storage_path', 'thumbnail_path', 'file_size']


def catalog(path):
    rows, sizes = {}, {}
    with path.open(encoding='utf-8-sig', newline='') as source:
        reader = csv.reader(source, strict=True)
        if next(reader, None) != FIELDS:
            raise ValueError('unexpected columns')
        for row in reader:
            ident, team, album, media, thumb, size = row
            if not all(field.strip() for field in (ident, team, album, media)) or ident in rows or not size.isdecimal():
                raise ValueError('missing or duplicate record')
            if not 0 < int(size) <= 20 * 1024 * 1024:
                raise ValueError('invalid declared size')
            rows[ident] = (team, album, media, thumb, int(size))
            for key, length in ((media, int(size)), (thumb, None)):
                if not key:
                    continue
                if key in sizes or '\\' in key or any(p in ('', '.', '..') for p in key.split('/')):
                    raise ValueError('ambiguous object name')
                sizes[key] = length
    if not rows:
        raise ValueError('empty export')
    return rows, sizes


def fingerprint(info):
    # Reading changes atime. Track identity and edits without comparing atime.
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def inventory(root, sizes, observed):
    # Walk the actual tree. Never open a path constructed from CSV input.
    result = {}
    def visit(folder):
        for entry in folder.iterdir():
            info = entry.lstat()
            observed[entry] = fingerprint(info)
            if stat.S_ISDIR(info.st_mode):
                visit(entry)
                continue
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise ValueError('linked or special file')
            key = entry.relative_to(root).as_posix()
            if key not in sizes or not info.st_size or info.st_size > 20 * 1024 * 1024:
                raise ValueError('unknown or invalid object')
            if sizes[key] is not None and sizes[key] != info.st_size:
                raise ValueError('declared size mismatch')
            with entry.open('rb') as stream:
                result[key] = hashlib.file_digest(stream, 'sha256').digest()
    visit(root)
    if result.keys() != sizes.keys():
        raise ValueError('incomplete object set')
    return result


def verify(source_csv, source_dir, restored_csv, restored_dir):
    if source_csv.samefile(restored_csv) or source_dir.is_symlink() or restored_dir.is_symlink():
        raise ValueError('snapshots must be independent')
    a, b = source_dir.resolve(strict=True), restored_dir.resolve(strict=True)
    if a.is_relative_to(b) or b.is_relative_to(a) or a.samefile(b):
        raise ValueError('overlapping directories')
    observed = {root: fingerprint(root.lstat()) for root in (a, b)}
    for path in (source_csv, restored_csv):
        info = path.lstat()
        observed[path] = fingerprint(info)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError('linked or special catalog')
        resolved = path.resolve(strict=True)
        if resolved.is_relative_to(a) or resolved.is_relative_to(b):
            raise ValueError('catalog inside media inventory')
    rows, sizes = catalog(source_csv)
    if catalog(restored_csv)[0] != rows:
        raise ValueError('catalog mismatch')
    if inventory(a, sizes, observed) != inventory(b, sizes, observed):
        raise ValueError('object content mismatch')
    # A match is inconclusive if either snapshot changed during the scan.
    for path, before in observed.items():
        if fingerprint(path.lstat()) != before:
            raise ValueError('snapshot changed during verification')
    return len(rows), len(sizes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source_csv', 'source_dir', 'restored_csv', 'restored_dir'):
        parser.add_argument(name, type=Path)
    try:
        records, objects = verify(**vars(parser.parse_args()))
    except (OSError, ValueError, csv.Error, RecursionError):
        # Paths and media identifiers can contain private information.
        print('FAIL: check snapshot separation, CSV, object inventory, sizes and SHA-256.', file=sys.stderr)
        return 1
    print(f'PASS: {records} album records, {objects} objects matched.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
