import csv
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/verify_album_restore_v1.py'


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

    def test_empty(self):
        self.write(self.original, [])
        self.write(self.restored, [])
        self.check()


if __name__ == '__main__':
    unittest.main()
