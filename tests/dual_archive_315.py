"""No connections, prompts, encrypted archives or real users required."""
from pathlib import Path
from contextlib import nullcontext
import sys
import unittest
import tempfile
import os
from types import SimpleNamespace
from unittest.mock import patch
import secrets
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import backup_production_owner_v1 as backup
from check_315_archive_pair import pair, _components
from restore_production_owner_v1 import _check_digest
import restore_production_owner_v1 as drill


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

    def test_beta_restore_profile(self):
        self.assertEqual(set(drill.expected_extensions("production")) -
                         set(drill.expected_extensions("beta")), {"pg_cron"})
        self.assertEqual(len(drill.expected_extensions("beta")), 5)
        root = Path("/fixture")
        old = backup.archive_paths(root, "production", "20270101T000000Z")
        beta = backup.archive_paths(root, "beta", "20270101T000000Z")
        self.assertEqual(drill.archive_origin(*beta), "beta")
        self.assertEqual(drill.archive_origin(*old), "production")
        with self.assertRaises(RuntimeError):
            drill.archive_origin(beta[0], old[1], beta[2])

    def test_beta_preflight_before_encryption(self):
        args = SimpleNamespace(project="beta", rehearse=False)
        cases = [
            (0, "17|on|postgres|f", "", "BACKEND_TLS_REQUIRED"),
            (0, "17|on|postgres|", "", "BACKEND_TLS_UNKNOWN"),
            (2, "", "password authentication failed for user fixture", "DB_AUTH_REJECTED"),
            (2, "", "no password supplied: fixture", "DB_CREDENTIAL_UNAVAILABLE"),
            (2, "", "unrelated network error fixture", "DB_CONNECT_FAILED"),
        ]
        with (patch.object(backup.owner, "prompt_credentials", side_effect=lambda *_: nullcontext({})),
              patch.object(backup.subprocess, "check_output", return_value="psql (PostgreSQL) 17.12"),
              patch.object(backup.subprocess, "run") as run,
              patch.object(backup, "prompt_archive_passphrase") as prompt,
              patch.object(backup, "write_archives") as export):
            for status, out, err, reason in cases:
                with self.subTest(reason=reason):
                    run.return_value = SimpleNamespace(returncode=status, stdout=out, stderr=err)
                    with self.assertRaisesRegex(backup.BackupHold, reason) as caught:
                        backup.run_backup(args, Path("/fixture"), {})
                    self.assertNotIn("fixture", str(caught.exception))
            prompt.assert_not_called()
            export.assert_not_called()

    def test_one_prompt_only_and_close_on_restore_failure(self):
        args = SimpleNamespace(project="beta", rehearse=True)
        root = Path("/fixture")
        paths = backup.archive_paths(root, "beta", "20270101T000000Z")
        with (patch.object(backup.owner, "prompt_credentials", side_effect=lambda *_: nullcontext({})),
              patch.object(backup.subprocess, "check_output", side_effect=["psql (PostgreSQL) 17.12"] * 4 + ["t"]),
              patch.object(backup.subprocess, "run", return_value=SimpleNamespace(returncode=0, stdout="17|on|postgres|t")),
              patch.object(drill, "prepare_runtime"),
              patch.object(drill, "require_isolation") as isolation,
              patch.object(backup, "prompt_archive_passphrase", return_value=secrets.token_hex(24)) as prompt,
              patch.object(backup, "write_archives", return_value=paths) as export,
              patch.object(drill, "verify_manifest") as verify,
              patch.object(drill, "restore", side_effect=RuntimeError("fixture stop")) as restore):
            isolation.side_effect = RuntimeError("isolation unavailable")
            with self.assertRaisesRegex(RuntimeError, "isolation unavailable"):
                backup.run_backup(args, root, {})
            prompt.assert_not_called()
            export.assert_not_called()
            isolation.side_effect = None
            with self.assertRaisesRegex(RuntimeError, "fixture stop"):
                backup.run_backup(args, root, {})
            prompt.assert_called_once()
            self.assertEqual(verify.call_count, 2)
            fd = export.call_args.args[3]
            restore.assert_called_once_with(paths[0], paths[1], fd, project="beta")
            with self.assertRaises(OSError):
                os.fstat(fd)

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
