"""Synthetic GPG stream test; no database, credentials, or user data."""
from pathlib import Path
from io import BytesIO
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import backup_production_owner_v1 as backup
import backup_beta_owner_v1 as owner


class EncryptedStream(unittest.TestCase):
    def test_repeated_gpg_archives_rewind_passphrase_fd(self):
        with tempfile.TemporaryDirectory() as tmp, \\
             tempfile.TemporaryDirectory(prefix="sakura-gpg-repeat-", dir="/dev/shm") as home_name:
            root = Path(tmp)
            home = Path(home_name)
            os.chmod(home, 0o700)
            fd = backup.secret_fd("synthetic only passphrase 2026")
            source = [sys.executable, "-c", "import sys;sys.stdout.buffer.write(b'fictional role SQL')"]
            try:
                first = root / "first.gpg"
                backup.encrypted_stream(source, {"PATH": os.environ["PATH"]}, first, fd, home)
                backup.verify_roles_archive(first, fd, home)
                self.assertGreater(os.lseek(fd, 0, os.SEEK_CUR), 0)

                second = root / "second.gpg"
                backup.encrypted_stream(source, {"PATH": os.environ["PATH"]}, second, fd, home)
                backup.verify_roles_archive(second, fd, home)
                self.assertEqual(sorted(p.name for p in root.iterdir()), ["first.gpg", "second.gpg"])
            finally:
                subprocess.run(["gpgconf", "--homedir", str(home), "--kill", "gpg-agent"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
                os.close(fd)

    def test_restore_list_early_close_still_drains_plaintext(self):
        class EarlyClose:
            def __init__(self):
                self.calls = 0
                self.closed = False

            def write(self, data):
                self.calls += 1
                if self.calls > 1:
                    raise BrokenPipeError
                return len(data)

            def close(self):
                self.closed = True

        source = BytesIO(b"fictional archive payload" * 64)
        consumer = EarlyClose()
        backup.stream_to_consumer_and_drain(source, consumer, chunk_size=32)
        self.assertEqual(source.tell(), len(source.getvalue()))
        self.assertTrue(consumer.closed)

    def test_source_preflight_requires_backend_tls(self):
        backup.validate_source_state("17|on|postgres|t\\n")
        with self.assertRaisesRegex(RuntimeError, "backend_tls='f'"):
            backup.validate_source_state("17|on|postgres|f\\n")
        with self.assertRaisesRegex(RuntimeError, "read_only='off'"):
            backup.validate_source_state("17|off|postgres|t\\n")

    def test_session_pooler_connection_is_ipv4_tls_and_read_only_ready(self):
        env = backup.production_session_connection(
            "aws-1-ap-northeast-1.pooler.supabase.com", "/private/ca.crt")
        self.assertEqual(env["PGPORT"], "5432")
        self.assertEqual(env["PGHOST"], "aws-1-ap-northeast-1.pooler.supabase.com")
        self.assertEqual(env["PGUSER"], "postgres." + owner.PROJECTS["production"])
        self.assertEqual(env["PGSSLMODE"], "verify-full")
        self.assertEqual(env["PGSSLROOTCERT"], "/private/ca.crt")
        with self.assertRaises(ValueError):
            backup.production_session_connection(
                "db." + owner.PROJECTS["production"] + ".supabase.co", "/private/ca.crt")

    def test_encrypt_decrypt_and_verify_fixture_stream(self):
        with tempfile.TemporaryDirectory() as tmp, \
             tempfile.TemporaryDirectory(prefix="sakura-gpg-test-", dir="/dev/shm") as home_name:
            output = Path(tmp) / "fixture.gpg"
            home = Path(home_name)
            os.chmod(home, 0o700)
            secret = "synthetic test passphrase 2027"
            fd = backup.secret_fd(secret)
            payload = b"fictional database bytes only"
            try:
                backup.encrypted_stream(
                    [sys.executable, "-c", "import sys;sys.stdout.buffer.write(b'fictional database bytes only')"],
                    {"PATH": os.environ["PATH"]}, output, fd, home)
                os.lseek(fd, 0, os.SEEK_SET)
                decrypted = subprocess.check_output(
                    backup.gpg_command(fd, home, "--decrypt", str(output)),
                    env={"PATH": os.environ["PATH"]}, pass_fds=(fd,), stderr=subprocess.DEVNULL)
                self.assertEqual(decrypted, payload)
                self.assertEqual([p.name for p in Path(tmp).iterdir()], ["fixture.gpg"])
            finally:
                subprocess.run(["gpgconf", "--homedir", str(home), "--kill", "gpg-agent"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
                os.close(fd)


if __name__ == "__main__":
    unittest.main()
