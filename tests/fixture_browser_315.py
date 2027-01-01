"""Select the local Playwright browser and verify the WSL shared libraries."""
import ctypes
import os
from pathlib import Path


def launch_options(pw, engine):
    if engine == 'chromium':
        return {'executable_path': os.environ['SAKURA_TEST_CHROMIUM']}
    if engine != 'webkit':
        raise ValueError('Unsupported browser')
    qa = Path.home()/'.local/share/sakura-one-qa/314'
    if os.environ.get('PLAYWRIGHT_BROWSERS_PATH') != str(qa/'browsers'):
        return {}
    launcher = qa/'browsers/webkit-2413/pw_run.sh'
    if Path(pw.webkit.executable_path) != launcher or not launcher.is_file():
        raise RuntimeError('WebKit bundle mismatch')
    for lib in ('libGLESv2.so.2', 'libx264.so.165'):
        ctypes.CDLL(lib)
    return {'executable_path': str(launcher)}
