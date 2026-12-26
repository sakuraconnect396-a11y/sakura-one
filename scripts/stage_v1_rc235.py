"""Build just the intercepted browser-test fixture; never publishes or contacts a server."""
from hashlib import sha256
from pathlib import Path
import os
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
OUTPUT_HASH = 'f40152f0b24f41c6b8a3313c373161e6317777aa14db0ea7d8b228e7e61f377d'


def stage(source, destination):
    if destination.exists() or destination.is_symlink():
        raise FileExistsError('Choose a new candidate directory')
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        work = Path(tmp) / 'candidate'
        work.mkdir()
        for line in (HERE/'v1_rc235.sha256').read_text().splitlines():
            digest, name = line.split('  ', 1)
            if Path(name).name != name or (source/name).is_symlink():
                raise ValueError('Invalid input path')
            content = (source/name).read_bytes()
            if sha256(content).hexdigest() != digest:
                raise ValueError(f'Unreviewed beta235 asset: {name}')
            (work/name).write_bytes(content)
        subprocess.run([sys.executable, HERE/'prepare_v1_invite_readback.py', work], check=True)
        if sha256((work/'index.html').read_bytes()).hexdigest() != OUTPUT_HASH:
            raise ValueError('Unexpected integration result')
        os.rename(work, destination)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('usage: stage_v1_rc235.py BETA235_SNAPSHOT NEW_TEST_DIRECTORY')
    stage(Path(sys.argv[1]), Path(sys.argv[2]))
