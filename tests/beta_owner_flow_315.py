"""Synthetic checks of the beta owner command. No network, database or user secrets."""
from contextlib import ExitStack
import os
from pathlib import Path
import sys
import tempfile
from unittest import TestCase, main
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import beta_owner_315 as job


class OwnerFlow(TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.root = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.files = job.backup.archive_paths(self.root, "beta", "20270101T000000Z")

    def setup_flow(self, ready):
        for obj, attr, value in [
            (job, "owner_root", None), (job, "isolation", ready),
            (job.sys.stdin, "isatty", True), (job.sys.stdout, "isatty", True),
            (job, "cert", "test.crt"), (job, "tls_probe", None),
            (job.getpass, "getpass", "fixture"), (job.restore, "verify_manifest", None),
            (job.restore, "main", None), (job.backup, "main", None)]:
            self.stack.enter_context(patch.object(obj, attr, return_value=value))
        def fake_export(argv):
            for f in self.files:
                f.write_text("fixture")
                f.chmod(0o600)
        job.backup.main.side_effect = fake_export

    def test_git_refused(self):
        (self.root / ".git").mkdir()
        with self.assertRaises(job.Hold):
            job.run(self.root)

    def test_incomplete_stops(self):
        self.files[0].write_text("incomplete")
        with self.assertRaises(job.Hold):
            job.latest(self.root)

    def test_invalid_host_no_connection(self):
        for value in ("postgres://invalid", "aws-0-ap-northeast-1.pooler.supabase.com.evil"):
            with self.assertRaises(job.Hold):
                job.tls_probe(value, None)

    def test_export_only_then_reuse(self):
        self.setup_flow(False)
        self.assertEqual(job.run(self.root), "ARCHIVE_ONLY")
        self.assertNotIn("--rehearse", job.backup.main.call_args.args[0])
        self.assertEqual(job.run(self.root), "ARCHIVE_ONLY")
        job.restore.main.assert_not_called()
        job.isolation.return_value = True
        self.assertEqual(job.run(self.root), "RESTORED")
        job.restore.main.assert_called_once_with(list(map(str,self.files)))
        job.getpass.getpass.assert_called_once()
        job.backup.main.assert_called_once()
        self.assertEqual(job.run(self.root), "PREVIOUSLY_RESTORED")

    def test_failure_keeps_archive_without_receipt(self):
        self.setup_flow(False)
        job.run(self.root)
        job.isolation.return_value = True
        job.restore.main.side_effect = RuntimeError("stop")
        with self.assertRaises(RuntimeError):
            job.run(self.root)
        self.assertFalse(job.completed(self.files).exists())
        self.assertTrue(all(p.exists() for p in self.files))

    def test_combined(self):
        self.setup_flow(True)
        self.assertEqual(job.run(self.root), "RESTORED")
        self.assertIn("--rehearse",job.backup.main.call_args.args[0])
        job.restore.main.assert_not_called()


if __name__ == "__main__":
    os.umask(0o077)
    main()
