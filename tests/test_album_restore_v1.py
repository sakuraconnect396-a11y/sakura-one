import csv
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/verify_album_restore_v1.py'


sys.path.insert(0, str(SCRIPT.parent))
import verify_album_restore_v1 as restore
sys.path.pop(0)


class AlbumRestore(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.a, self.b = root/'before', root/'after'
        self.original, self.restored = root/'before.csv', root/'after.csv'
        (self.a/'team').mkdir(parents=True)
        (self.a/'team/private.png').write_bytes(b'fixture')
        (self.a/'team/thumb.png').write_bytes(b'thumb')
        (self.a/'team/clip.mp4').write_bytes(b'clip')
        shutil.copytree(self.a, self.b)
        self.rows = [['photo','team','album','team/private.png','team/thumb.png','7'],
                     ['video','team','album','team/clip.mp4','','4']]
        self.write(self.original, self.rows)
        self.write(self.restored, self.rows[::-1])

    def write(self, path, rows):
        with path.open('w', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow('id team_id album_id storage_path thumbnail_path file_size'.split())
            writer.writerows(rows)

    def check(self, ok=False):
        run = subprocess.run([sys.executable, SCRIPT, self.original, self.a, self.restored, self.b],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 0 if ok else 1)
        self.assertIn('2 album records, 3 objects' if ok else 'FAIL:', run.stdout+run.stderr)
        self.assertNotIn('private.png', run.stdout+run.stderr)
        self.assertNotIn(str(self.a.parent), run.stdout+run.stderr)

    def test_change_after_source_comparison(self):
        original_inventory = restore.inventory

        for root, catalog in ((self.a, self.original), (self.b, self.restored)):
            for path in (root/'team/private.png', catalog, root/'team/extra.png'):
                with self.subTest(path=path):
                    def change_after_scan(folder, sizes, observed):
                        result = original_inventory(folder, sizes, observed)
                        if folder == root.resolve():
                            # Even an equal-content replacement invalidates the scan.
                            replacement = path.with_name(path.name+'.new')
                            replacement.write_bytes(path.read_bytes() if path.exists() else b'extra')
                            replacement.replace(path)
                        return result

                    with patch.object(restore, 'inventory', change_after_scan):
                        with self.assertRaisesRegex(ValueError, 'snapshot changed'):
                            restore.verify(self.original, self.a, self.restored, self.b)
                    if path.name == 'extra.png':
                        path.unlink()

    def test_reordered_catalog(self):
        self.check(True)

    def test_equal_length_corruption(self):
        (self.b/'team/private.png').write_bytes(b'changed')
        self.check()

    def test_missing_thumbnail(self):
        (self.b/'team/thumb.png').unlink()
        self.check()

    def test_orphan(self):
        (self.b/'extra').write_bytes(b'orphan')
        self.check()

    def test_team_changed(self):
        self.rows[0][1] = 'other'
        self.write(self.restored, self.rows)
        self.check()

    def test_bad_source_and_restore(self):
        for key, size in [('team/private.png','8'),('../private.png','7'),('team/clip.mp4','7')]:
            with self.subTest(key=key):
                self.rows[0][3], self.rows[0][5] = key, size
                self.write(self.original, self.rows)
                self.write(self.restored, self.rows)
                self.check()

    def test_symlink(self):
        name = self.b/'team/private.png'
        name.unlink()
        name.symlink_to(self.a/'team/private.png')
        self.check()

    def test_same_directory(self):
        self.b = self.a
        self.check()

    def test_linked_catalog(self):
        for kind in ('symlink', 'hardlink'):
            with self.subTest(kind=kind):
                target = self.restored.with_suffix('.' + kind)
                self.restored.rename(target)
                if kind == 'symlink':
                    self.restored.symlink_to(target)
                else:
                    self.restored.hardlink_to(target)
                self.check()
                self.restored.unlink()
                target.rename(self.restored)

    def test_catalog_cannot_double_as_media(self):
        # Both exports look identical but the alleged thumbnail is the CSV itself.
        for root, source in ((self.a, self.original), (self.b, self.restored)):
            source.replace(root/'team/thumb.png')
        self.original = self.a/'team/thumb.png'
        self.restored = self.b/'team/thumb.png'
        self.write(self.restored, self.rows)
        self.check()

    def test_blank_identifiers(self):
        for index in (0, 1, 2):
            with self.subTest(index=index):
                rows = [row[:] for row in self.rows]
                rows[0][index] = '  '
                self.write(self.original, rows)
                self.write(self.restored, rows)
                self.check()

    def test_empty(self):
        self.write(self.original, [])
        self.write(self.restored, [])
        self.check()


if __name__ == '__main__':
    unittest.main()
