"""No connections, prompts, encrypted archives or real users required."""
from pathlib import Path
import sys
import unittest
import tempfile
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import backup_production_owner_v1 as backup
from check_315_archive_pair import pair, _components
from restore_production_owner_v1 import _check_digest


class DualArchive(unittest.TestCase):
    def test_freeze_and_integrity(self):
        with tempfile.TemporaryDirectory() as root:
            paths = []
            for project in ('production', 'beta'):
                db, roles, manifest = backup.archive_paths(Path(root), project, '20200101T000000Z')
                for f in (db, roles):
                    f.write_bytes(b'fictional-' + project.encode() + f.name.encode())
                    f.chmod(0o600)
                manifest.write_text(''.join(f'{backup.checksum(f)}  {f.name}\n' for f in (db, roles)))
                manifest.chmod(0o600)
                paths.append(manifest)
            frozen = datetime(2020, 1, 1, tzinfo=timezone.utc)
            components = _components(*paths, frozen)
            self.assertEqual(len(components), 4)
            for f, m in components:
                _check_digest(f, m)
            if any((p / ".git").exists() for p in (Path(root), *Path(root).parents)):
                with self.assertRaisesRegex(RuntimeError, "outside Git"):
                    pair(*paths, frozen)
            else:
                pair(*paths, frozen)
            with self.assertRaises(ValueError):
                pair(*reversed(paths), frozen)
            with self.assertRaises(ValueError):
                pair(*paths, frozen.replace(second=1))
            db.write_bytes(b'corrupt')
            with self.assertRaisesRegex(RuntimeError, "checksum mismatch"):
                _check_digest(db, manifest)
            db.unlink()
            db.hardlink_to(roles)
            with self.assertRaises(ValueError):
                pair(*paths, frozen)

    def test_scope(self):
        host = 'aws-0-example.pooler.supabase.com'
        stamp = '20270101T000000Z'
        seen = set()
        for project in ('production', 'beta'):
            env = backup.project_session_connection(host, '/fixture/ca.crt', project)
            self.assertEqual(env['PGUSER'], 'postgres.' + backup.owner.PROJECTS[project])
            self.assertEqual((env['PGPORT'], env['PGSSLMODE']), ('5432', 'verify-full'))
            paths = backup.archive_paths(Path('/fixture'), project, stamp)
            self.assertEqual(len(paths), 3)
            self.assertTrue(all(p.name.startswith(f'sakura-{project}-{stamp}-') for p in paths))
            seen.update(paths)
            with self.assertRaises(ValueError):
                backup.project_session_connection('db.' + backup.owner.PROJECTS[project] +
                                                  '.supabase.co', '/fixture/ca.crt', project)
        self.assertEqual(len(seen), 6)
        self.assertEqual(backup.production_session_connection(host, '/fixture/ca.crt'),
                         backup.project_session_connection(host, '/fixture/ca.crt', 'production'))
        for project, date in [('demo', stamp), ('beta','../invalid')]:
            with self.assertRaises(ValueError):
                backup.archive_paths(Path('/fixture'), project, date)


if __name__ == '__main__':
    unittest.main()
