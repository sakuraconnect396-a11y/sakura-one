"""Build just the intercepted browser-test fixture; never publishes or contacts a server."""
from hashlib import sha256
from pathlib import Path
import os
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
OUTPUT_HASH = '5b6525e93f01702f3cb4ee08134a3f900c32b39198eb8dc93f3a75110cfe4baf'


def stage(source, destination):
    if destination.exists() or destination.is_symlink():
        raise FileExistsError('Choose a new candidate directory')
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        work = Path(tmp) / 'candidate'
        work.mkdir()
        for line in (HERE/'v1_rc240.sha256').read_text().splitlines():
            digest, name = line.split('  ', 1)
            if Path(name).name != name or (source/name).is_symlink():
                raise ValueError('Invalid input path')
            content = (source/name).read_bytes()
            if sha256(content).hexdigest() != digest:
                raise ValueError(f'Unreviewed beta240 asset: {name}')
            (work/name).write_bytes(content)
        subprocess.run([sys.executable, HERE/'prepare_v1_invite_readback.py', work], check=True)
        if sha256((work/'index.html').read_bytes()).hexdigest() != OUTPUT_HASH:
            raise ValueError('Unexpected integration result')
        os.rename(work, destination)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('usage: stage_v1_rc240.py BETA240_SNAPSHOT NEW_TEST_DIRECTORY')
    stage(Path(sys.argv[1]), Path(sys.argv[2]))
