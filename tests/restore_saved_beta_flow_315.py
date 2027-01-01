"""Only synthetic inputs, no elevated operations, production files or DB connections."""
import sys
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import restore_saved_beta_315 as job
from preserve_auth_315 import metadata

SWAP = [["/dev/sdc", "partition", "2097152", "0", "-2"]]


class SavedBeta(unittest.TestCase):
    def test_vault_hold(self):
        job.restore.check_vault_count("beta", "0")
        for value in ("1", "23"):
            with self.assertRaisesRegex(RuntimeError, "^RESTORE_VAULT_KEY_VERIFICATION_REQUIRED$"):
                job.restore.check_vault_count("beta", value)
        for value in ("", "00", "unexpected"):
            with self.assertRaisesRegex(RuntimeError, "^RESTORE_VAULT_COUNT_INVALID$"):
                job.restore.check_vault_count("beta", value)

    def test_owner_path(self):
        import shutil
        for tool in (*job.restore.TOOLS, "swapoff"):
            with self.subTest(tool=tool):
                self.assertIsNotNone(shutil.which(tool, path=job.owner.OWNER_PATH))

    def test_swap_consent_and_cleanup(self):
        for choice, outcome in [('NO', 'cancel'), ('YES', 'error'), ('YES', 'ok')]:
            with (self.subTest(outcome=outcome),
                  patch.object(job, "swap_rows", side_effect=[SWAP,SWAP,[],SWAP]),
                  patch.object(job, "available_kb", return_value=7000000),
                  patch.object(job.Path, "is_block_device", return_value=True),
                  patch.object(job.os, "uname", return_value=SimpleNamespace(release='microsoft-WSL2')),
                  patch("builtins.input", return_value=choice),
                  patch.object(job.restore, "require_isolation") as check,
                  patch.object(job.subprocess, "run") as run):
                def attempt():
                    with job.isolated_memory():
                        if outcome=='error':
                            raise RuntimeError('fixture failure')
                if outcome=='cancel':
                    with self.assertRaises(job.owner.Hold):
                        attempt()
                    run.assert_not_called()
                    continue
                if outcome=='error':
                    with self.assertRaisesRegex(RuntimeError, 'fixture failure'):
                        attempt()
                else:
                    attempt()
                check.assert_called_once()
                self.assertEqual([c.args[0] for c in run.call_args_list],
                    [['/usr/bin/sudo','--','/usr/sbin/'+cmd,'/dev/sdc'] for cmd in ['swapoff','swapon']])

    def test_swap_refusals(self):
        for rows,mem in [(SWAP,9999), (SWAP*2,7000000),
                         ([['/dev/sdc','partition','2097152','1','-2']],7000000),
                         ([['/dev/x','file','100','0','-2']],7000000)]:
            with self.assertRaises(job.owner.Hold):
                job.candidate(rows,mem)

    def test_storage_auth(self):
        row = '2|0|0|44f36a640afd9fd169b9dba8caecc593|8|4ab1c221f49f697c0abfe929fdb17046|0|0|2'
        job.restore.verify_beta_storage_auth(row)
        for i in range(9):
            parts=row.split('|')
            parts[i]='99'
            with self.assertRaises(RuntimeError):
                job.restore.verify_beta_storage_auth('|'.join(parts))

    def test_no_management_secrets(self):
        data = dict(site_url='https://example.invalid',mailer_autoconfirm=False,
                    disable_signup=False,smtp_pass='fixture',jwt_secret='fixture',
                    smtp_host='mail.example.invalid',mailer_otp_length=8,
                    uri_allow_list='https://example.invalid/?token=fixture')
        out=metadata(data)
        self.assertNotIn('fixture',str(out))
        self.assertEqual(out['mailer_otp_length'],8)
        self.assertEqual(out['smtp_host'],'mail.example.invalid')

    def test_unrelated_project_refused(self):
        with patch.object(job.preserve_auth_315.auth,"urlopen") as call:
            with self.assertRaises(ValueError):
                job.preserve_auth_315.auth.fetch_config("fixture", project="other")
            call.assert_not_called()


if __name__=="__main__":
    unittest.main()
