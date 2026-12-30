"""Local review only. Keep #122's complete asset graph under the four overlays."""
import os
from pathlib import Path
import shutil
import sys
import tempfile

import prepare_external_manager_315 as manager
import prepare_scoped_coach_315 as scoped
import prepare_scoped_makeup_315 as makeup
import prepare_coach_invites_315 as invites
from stage_v1_rc240 import stage, check_runtime_assets, check_local_modules


def assemble(snapshot, output):
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        candidate = Path(tmp) / 'candidate'
        stage(snapshot, candidate, version=314)
        source = candidate / 'index.html'
        for overlay in (manager, scoped, makeup, invites):
            folder = Path(tmp) / overlay.__name__
            overlay.patch(source, folder)
            for asset in folder.iterdir():
                shutil.copyfile(asset, candidate / asset.name)
        check_local_modules(candidate)
        check_runtime_assets(candidate)
        os.rename(candidate, output)


if __name__ == '__main__':
    assemble(*map(Path, sys.argv[1:]))
