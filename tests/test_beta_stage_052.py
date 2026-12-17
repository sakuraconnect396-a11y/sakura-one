"""Isolated release packaging tests. No keys, accounts or database are needed."""
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_beta_build_052 import FIXTURE_SITE, FIXTURE_URL, fixture_key
from build_beta_052 import BETA_APP_MODULES
from stage_beta_052 import BLOCKERS, DRAFTS, ROOT, stage, static_inventory, verify as verify_candidate


def run(root, *args):
    return subprocess.check_output(("git","-C",str(root),*args),stderr=subprocess.PIPE).decode().strip()


class BetaStage(unittest.TestCase):
    def test_reproducible_candidate_and_tamper_detection(self):
        with TemporaryDirectory() as directory:
            out = Path(directory) / "out"
            second = Path(directory) / "same"
            root = Path(directory) / "checkout"
            root.mkdir()
            # Build a standalone reviewed fake checkout from the app's tracked input files.
            reviewed_inputs = {
                "index.html", "manifest.webmanifest", "tests/build_beta_upgrade_rehearsal_052.py",
                "former-athlete-archive-v1.mjs", "demo-contact-v1.mjs", "demo-contact-v1.html",
                "demo-attendance-v1.mjs", "chat-scoped-rehearsal-v1.mjs", *BETA_APP_MODULES,
            }
            for name in run(ROOT, "ls-files").splitlines():
                if name in reviewed_inputs or name.startswith(("reflection-", "scripts/", "drafts/", "icon-", "sakura-one-logo")):
                    p = root / name
                    p.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(ROOT/name, p)
            run(root,"init","-q")
            run(root,"add",".")
            run(root,"-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","-qm","Synthetic candidate")
            commit = run(root,"rev-parse","HEAD")
            def make(path, origin=FIXTURE_SITE, pinned=commit):
                return stage(pinned,origin,fixture_key(),path,root=root,beta_url=FIXTURE_URL)
            with self.assertRaises(ValueError):
                make(out,pinned="0"*40)
            with self.assertRaises(ValueError):
                make(out,origin="http://127.0.0.1:18766")
            self.assertFalse(out.exists())

            def verify(path):
                return verify_candidate(path, root=root, beta_url=FIXTURE_URL)

            first = make(out)
            self.assertEqual(first, make(second, origin="HTTPS://Beta.Example.Invalid:443/"))
            self.assertEqual(first, verify(out))
            self.assertEqual(first["siteOrigin"], FIXTURE_SITE)
            self.assertEqual(first["gatesNotVerifiedByStaging"], BLOCKERS)
            self.assertFalse(first["published"])
            self.assertEqual([x["path"] for x in first["orderedSql"]], [f"drafts/{x}.sql" for x in DRAFTS])
            self.assertNotIn("candidate.json", first["siteFiles"])
            for dev_file in ("former-athlete-archive-v1.mjs", "demo-contact-v1.mjs", "demo-contact-v1.html",
                             "demo-attendance-v1.mjs", "chat-scoped-rehearsal-v1.mjs"):
                self.assertTrue((root/dev_file).is_file())
                self.assertNotIn(dev_file, first["siteFiles"])
            self.assertNotIn("drafts", {p.name for p in (out/"site").iterdir()})
            self.assertFalse(any("former_athlete_exit" in x["path"] for x in first["orderedSql"]))
            public_inputs = [p for p in out.rglob("*") if p.is_file() and p.suffix in {".html", ".mjs", ".sql"}]
            for path in public_inputs:
                content = path.read_bytes()
                for internal in (b"fixture_prepare_exit_v1", b"fixture_confirm_exit_v1",
                                 b"former_athlete_exit_tickets_v1"):
                    self.assertNotIn(internal, content)
            with self.assertRaises(FileExistsError): make(out)
            extra = out/"site/untracked.txt"
            extra.write_text("Unreviewed file")
            with self.assertRaises(ValueError): verify(out)
            extra.unlink()
            self.assertEqual(first, verify(out))
            audit = out / "audit/candidate.json"
            for change in ({"orderedSql": first["orderedSql"][::-1]}, {"readOnlyChecks": []},
                           {"sourceCommit": "0"*40}, {"betaProject": "https://other.example.invalid"},
                           {"siteOrigin": "https://other.example.invalid"}):
                with self.subTest(field=next(iter(change))):
                    audit.write_text(json.dumps({**first, **change}))
                    with self.assertRaises(ValueError):
                        verify(out)
            # Rewriting the audit inventory must not bless an unreviewed asset.
            extra.write_text("Unreviewed file")
            audit.write_text(json.dumps({**first, "siteFiles": static_inventory(out/"site")}))
            with self.assertRaises(ValueError):
                verify(out)
            extra.unlink()
            audit.write_text(json.dumps(first))
            approval = out / "site" / "competition-decision-v1.mjs"
            self.assertIn(approval.name, first["siteFiles"])
            self.assertEqual(approval.read_bytes(), (root/approval.name).read_bytes())
            approval.unlink()
            with self.assertRaisesRegex(ValueError, "Staged assets changed"):
                verify(out)
            shutil.copyfile(root/approval.name, approval)
            self.assertEqual(first, verify(out))
            (out/"site/index.html").write_text("wrong revision")
            with self.assertRaises(ValueError): verify(out)
            (root/"index.html").write_text("unreviewed checkout edit")
            with self.assertRaises(ValueError): make(Path(directory)/"third")


if __name__ == "__main__":
    unittest.main()
