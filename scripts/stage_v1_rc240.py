"""Build just the intercepted browser-test fixture; never publishes or contacts a server."""
from hashlib import sha256
from pathlib import Path
import os
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
OUTPUT_HASH = '5b6525e93f01702f3cb4ee08134a3f900c32b39198eb8dc93f3a75110cfe4baf'


def stage(source, destination, *, beta241=False):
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
        expected = OUTPUT_HASH
        if beta241:
            subprocess.run([sys.executable, HERE/'prepare_beta241_reflection_pages_v1.py', work], check=True)
            module = work/'reflection-app-241.mjs'
            if sha256(module.read_bytes()).hexdigest() != '02e3906983bdb217b2d77d974b0126a2bc4af393f8c17127fee02b7b0ac3fd2a':
                raise ValueError('Unexpected reflection module')
            expected = 'bed2176e1b343d75b305651e8a0e7e409f97edde4ceab8d6a4660cf177489193'
        subprocess.run([sys.executable, HERE/'prepare_v1_invite_readback.py', work], check=True)
        if sha256((work/'index.html').read_bytes()).hexdigest() != expected:
            raise ValueError('Unexpected integration result')
        os.rename(work, destination)


if __name__ == '__main__':
    if len(sys.argv) < 3 or sys.argv[3:] not in ([], ['--beta241']):
        raise SystemExit('usage: stage_v1_rc240.py BETA240_SNAPSHOT NEW_TEST_DIRECTORY [--beta241]')
    stage(Path(sys.argv[1]), Path(sys.argv[2]), beta241=bool(sys.argv[3:]))
