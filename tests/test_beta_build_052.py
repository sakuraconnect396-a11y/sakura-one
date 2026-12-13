"""Standalone builder guard tests: python3 tests/test_beta_build_052.py."""
import base64
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build_beta_052 import build, ROOT

FIXTURE_REF = "f" * 20
FIXTURE_URL = f"https://{FIXTURE_REF}.supabase.co"
FIXTURE_SITE = "https://beta.example.invalid"
PROD = re.search(r"^const base='([^']+)';$", (ROOT / "index.html").read_text(), re.M)[1]


def fixture_key(ref=FIXTURE_REF, role="anon"):
    claim = base64.urlsafe_b64encode(json.dumps({"ref": ref, "role": role}).encode()).decode().rstrip("=")
    return f"local-fixture.{claim}.not-a-real-signature"


class BetaBuild(unittest.TestCase):
    def test_separate_csp_cache_assets_and_identity(self):
        with TemporaryDirectory() as d:
            out = Path(d) / "beta"
            build(FIXTURE_URL, fixture_key(), FIXTURE_SITE, out)
            page = (out / "index.html").read_text()
            self.assertIn(f"connect-src {FIXTURE_URL}", page)
            self.assertEqual(page.count(f'location.origin !== "{FIXTURE_SITE}"'), 3)
            self.assertIn("入力した内容は本番にコピーされません", page)
            self.assertNotIn(PROD, page)
            self.assertRegex(page, r'id="registerInvite34"[^>]* required>')
            self.assertNotIn("招待コード（任意）",page)
            self.assertIn("/auth/v1/signup?'+new URLSearchParams({redirect_to:" + json.dumps(FIXTURE_SITE + '/'), page)
            self.assertIn('name="referrer" content="no-referrer"', page)
            self.assertEqual(page.count("const hasAuthReturn"), 1)
            self.assertNotIn("docs", {p.name for p in out.iterdir()})
            self.assertIn("確認版", json.loads((out / "manifest.webmanifest").read_text())["name"])
            worker = (out / "sw.js").read_text()
            self.assertIn("sakura-beta-" + FIXTURE_REF, worker)
            offline=(out / "offline.html").read_text()
            self.assertIn("インターネットに接続できません", offline)
            self.assertNotIn("<form", offline)
            self.assertNotIn(FIXTURE_URL, offline)
            self.assertNotIn("startsWith('sakura-one-')", worker)
            for module in out.glob("*.mjs"):
                for dep in re.findall(r"['\"]\./(reflection-[a-z0-9-]+-052\.mjs)['\"]", module.read_text()):
                    self.assertTrue((out / dep).exists(), dep)
            with self.assertRaises(FileExistsError):
                build(FIXTURE_URL, fixture_key(), FIXTURE_SITE, out)

    def test_reject_misconfigured_target_and_key(self):
        cases = [(PROD, fixture_key(), FIXTURE_SITE),
                 (FIXTURE_URL, fixture_key("b" * 20), FIXTURE_SITE),
                 (FIXTURE_URL, fixture_key(role="service_role"), FIXTURE_SITE),
                 (FIXTURE_URL, "sb_secret_fixture", FIXTURE_SITE),
                 (FIXTURE_URL, "a.eHh4.b", FIXTURE_SITE),
                 (FIXTURE_URL, fixture_key(), "https://sakuraconnect396-a11y.github.io"),
                 (FIXTURE_URL, fixture_key(), FIXTURE_SITE + "/subpath"),
                 (FIXTURE_URL + "/rest/v1", fixture_key(), FIXTURE_SITE)]
        with TemporaryDirectory() as d:
            out = Path(d) / "beta"
            for params in cases:
                with self.subTest(params=params), self.assertRaises(ValueError):
                    build(*params, out)
                self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
