"""Only exercise the new export-to-rehearsal boundary."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import backup_beta_owner_v1 as owner


class Handoff(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        for name in ("database.dump", "roles.sql"):
            (self.folder/name).write_bytes(b"synthetic")
        (self.folder/"SHA256SUMS").write_text(owner.checksums(self.folder))

    @patch.object(owner.subprocess, "run")
    def test_restore_receives_only_checked_path(self, run):
        with patch.dict(os.environ, PGPASSFILE="private", DOCKER_HOST="tcp://invalid"):
            owner.rehearse(self.folder)
        run.assert_called_once()
        self.assertEqual(run.call_args.args[0][-1], self.folder/"database.dump")
        self.assertTrue(run.call_args.kwargs["check"])
        self.assertLessEqual(set(run.call_args.kwargs["env"]), {"HOME","PATH"})

    @patch.object(owner.subprocess, "run")
    def test_incomplete_or_changed_blocks_restore(self, run):
        for name in ("database.dump", "roles.sql"):
            file = self.folder/name
            for bad in (b"", b"synthetix"):
                file.write_bytes(bad)
                with self.assertRaises(RuntimeError):
                    owner.rehearse(self.folder)
            file.write_bytes(b"synthetic")
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
