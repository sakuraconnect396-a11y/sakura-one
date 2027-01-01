"""Build just the intercepted browser-test fixture; never publishes or contacts a server."""
from hashlib import sha256
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
OUTPUT_HASH = '5b6525e93f01702f3cb4ee08134a3f900c32b39198eb8dc93f3a75110cfe4baf'


def check_local_modules(directory):
    """Validate literal relative JS imports in the pinned static candidate."""
    fixtures = {'chat-scoped-rehearsal-v1.mjs', 'drafts/chat-contact-integration-v1.mjs'}
    imports = re.compile(r"""(?:import\s*\(\s*|from\s+|import\s+)['"]\./([^'"]+\.m?js)['"]""")
    for file in directory.iterdir():
        if file.suffix not in {'.html', '.js', '.mjs'}:
            continue
        for name in imports.findall(file.read_text()):
            if file.name == 'index.html' and name in fixtures:
                continue  # Local rehearsal and legacy chat are disabled in this beta.
            if Path(name).name != name or not (directory/name).is_file() or (directory/name).is_symlink():
                raise ValueError(f'Missing or unsafe module: {file.name} -> {name}')


def check_runtime_assets(directory, *, version=314):
    """Verify the exact beta314 runtime graph without contacting the site."""
    subprocess.run(
        [sys.executable, str(HERE/'check_beta_public_assets_v1.py'),
         str(directory), str(version), '--list'],
        check=True, stdout=subprocess.DEVNULL,
    )


def stage(source, destination, *, version=240):
    if destination.exists() or destination.is_symlink():
        raise FileExistsError('Choose a new candidate directory')
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        work = Path(tmp) / 'candidate'
        work.mkdir()
        if version not in (240,241,242,248,249,260,261,265,268,269,272,289,290,299,314):
            raise ValueError('Unsupported beta')
        manifest = f'v1_rc{version}.sha256'
        for line in (HERE/manifest).read_text().splitlines():
            digest, name = line.split('  ', 1)
            if Path(name).name != name or (source/name).is_symlink():
                raise ValueError('Invalid input path')
            content = (source/name).read_bytes()
            if sha256(content).hexdigest() != digest:
                raise ValueError(f'Unreviewed asset: {name}')
            (work/name).write_bytes(content)
        expected = OUTPUT_HASH
        if version == 314:
            expected = '9384d904afd42ffa4e414bea8985ae7797e7e10f1f48df1d8082e90a60883b1d'
        elif version == 299:
            expected = '8443893ff7254a02fe632967840ee6495109302373172f6979062c82f171ceac'
        elif version == 290:
            expected = '2dbb663e1fb3716dde6c81f7894cb4ba9ec6e9f4d89f4d2a3b3c2e950501981f'
        elif version == 289:
            expected = 'b45fc5e38c84fd1a2230043b58677ddffdad11c5a8f4f5b00e25edaa6e249605'
        elif version == 272:
            expected = 'ec7af7ccc75ce8deac8ca69ea50ec9e7985a608f1da9e4979f8e195e7941a8e0'
        elif version == 269:
            expected = 'fada3fc9c830444fc9875f0e207e54e088570d022a65d121f7525a5a00d1fb14'
        elif version == 268:
            expected = 'dee9571217b04e6fac756f1de12510352a9d42f25492b3149151dc2250333728'
        elif version == 265:
            expected = 'd460c25229b95c0f2cfc70bbaf0232011a2c7ae492da6526ff6d13bc536f37a4'
        elif version == 261:
            expected = 'b3b2672147363bba2f243688c6b30a06446c12c2f8fdc37563cd04a1a075c5d4'
        elif version == 260:
            expected = 'c1a00bbf61a342e7ce687d6a2cc73f3f60525650ebff821142c33286bf085a45'
        elif version == 249:
            expected = 'a1337066fcaf85ef847c4f886efbdf5977d5670b8377a93c52182a1dbbace84b'
        elif version == 248:
            expected = '8c0676b635e9fe626c764c5b5654a2b35d3eb27ba4d918d9b3224cacc1063f55'
        elif version == 242:
            expected = 'a77048ec00f9df7dceeae5f616fdd568e2d8dba26529809e15141b57cfca22ae'
        elif version == 241:
            expected = 'bed2176e1b343d75b305651e8a0e7e409f97edde4ceab8d6a4660cf177489193'
        subprocess.run([sys.executable, HERE/'prepare_v1_invite_readback.py', work], check=True)
        if version in (265,268,269,272,289,290,299,314):
            from prepare_v1_attendance import apply
            apply(work/'index.html')
        if sha256((work/'index.html').read_bytes()).hexdigest() != expected:
            raise ValueError('Unexpected integration result')
        if version in (272,289,290,299,314):
            if (work/'index.html').read_text().count('data-coach-memo-v2="disabled"') != 1 or [
                f.name for f in work.glob('private-lesson*.mjs')
            ] != ['private-lesson-memo-270.mjs']:
                raise ValueError('Expected only the disabled v2 coach memo')
        if version == 314:
            check_local_modules(work)
            # The module scan alone misses HTML script src URLs with query
            # strings, manifest/icon dependencies and the offline shell.
            # Run the existing complete dependency graph in local-only mode.
            check_runtime_assets(work)
        os.rename(work, destination)


if __name__ == '__main__':
    if len(sys.argv) < 3 or sys.argv[3:] not in ([], ['--beta241'], ['--beta242'], ['--beta248'], ['--beta249'], ['--beta260'], ['--beta261'], ['--beta265'], ['--beta268'], ['--beta269'], ['--beta272'], ['--beta289'], ['--beta290'], ['--beta299'], ['--beta314']):
        raise SystemExit('usage: stage_v1_rc240.py SNAPSHOT NEW_TEST_DIRECTORY [--beta241|--beta242|--beta248|--beta249|--beta260|--beta261|--beta265|--beta268|--beta269|--beta272|--beta289|--beta290|--beta299|--beta314]')
    stage(Path(sys.argv[1]), Path(sys.argv[2]), version=int(sys.argv[3][6:]) if len(sys.argv)>3 else 240)
