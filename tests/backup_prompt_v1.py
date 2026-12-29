"""No real database, credentials or mail."""
import getpass
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import backup_beta_owner_v1 as backup


class PromptTest(unittest.TestCase):
    def test_child_only_reads_escaped_memory_file(self):
        env = backup.connection(backup.DIRECT, "ca")
        with patch.object(getpass, "getpass", return_value=r"fake:pass\word"):
            with backup.prompt_credentials(env) as child:
                path = Path(child["PGPASSFILE"])
                self.assertEqual(path.stat().st_mode & 0o777,0o600)
                self.assertNotIn("PGPASSWORD",child)
                data = subprocess.check_output(["/bin/cat",path], env=child)
                self.assertTrue(data.endswith(b":5432:*:postgres:fake\\:pass\\\\word\n"))
            self.assertFalse(path.exists())
            self.assertNotIn("PGPASSFILE",env)

    def test_invalid(self):
        for value in ("","bad\npass"):
            with patch.object(getpass,"getpass",return_value=value):
                with self.assertRaises(ValueError), backup.prompt_credentials({}):
                    self.fail("unexpected credential")


if __name__ == "__main__":
    unittest.main()
