"""Standalone builder guard tests: python3 tests/test_beta_build_052.py."""
import base64
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build_beta_052 import build, ROOT, canonical_site_origin, LEGACY_ROOM_MODULES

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
            self.assertIn("const rawPagesPreviewV1=false;", page)
            self.assertEqual(page.count(f'location.origin !== "{FIXTURE_SITE}"'), 3)
            self.assertIn("SAKURA ONE β版｜登録済みの方はそのままログインできます。", page)
            self.assertNotIn("本番にコピーされません", page)
            self.assertNotIn(PROD, page)
            self.assertNotIn('id="demo20"', page)
            self.assertNotIn("端末内デモを開く", page)
            self.assertNotIn("classList.add('demo20')", page)
            self.assertNotIn("$('demo20').onclick", page)
            self.assertNotIn('href="./demo-contact-v1.html"', page)
            self.assertRegex(page, r'id="registerInvite34"[^>]* required>')
            self.assertNotIn("招待コード（任意）",page)
            self.assertIn("/auth/v1/signup?'+new URLSearchParams({redirect_to:" + json.dumps(FIXTURE_SITE + '/'), page)
            self.assertIn('name="referrer" content="no-referrer"', page)
            self.assertEqual(page.count("const hasAuthReturn"), 1)
            self.assertNotIn("docs", {p.name for p in out.iterdir()})
            self.assertIn("competition-decision-v1.mjs", page)
            self.assertTrue((out / "competition-decision-v1.mjs").is_file())
            self.assertIn("確認版", json.loads((out / "manifest.webmanifest").read_text())["name"])
            for module in ("parent-fees-v1.mjs", "coach-sibling-fees-v1.mjs",
                           "coach-fee-enrollment-v1.mjs", "coach-fee-deadlines-v1.mjs", "coach-fee-receipts-v1.mjs",
                           "parent-inbox-v1.mjs"):
                self.assertIn("import('./" + module + "')", page)
                self.assertTrue((out / module).is_file(), module)
            # The live parent-access guide no longer imports the demo module.
            self.assertIn("function appendParentAccessHelpV1(", page)
            self.assertIn("招待コードの入力へ", page)
            self.assertNotIn("import('./parent-access-v1.mjs')", page)
            self.assertFalse((out / "parent-access-v1.mjs").exists())
            self.assertFalse(list(out.glob("demo-parent-*.html")))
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

    def test_scoped_chat_requires_synthetic_loopback_opt_in(self):
        with TemporaryDirectory() as d:
            parent = Path(d)
            local = "http://127.0.0.1:18881"
            build(FIXTURE_URL, fixture_key(), local, parent/"regular")
            self.assertNotIn('data-scoped-chat-rehearsal="enabled"', (parent/"regular"/"index.html").read_text())
            self.assertFalse((parent/"regular"/"chat-scoped-rehearsal-v1.mjs").exists())
            with self.assertRaises(ValueError):
                build(FIXTURE_URL, fixture_key(), FIXTURE_SITE, parent/"remote", scoped_chat_rehearsal=True)
            with self.assertRaises(ValueError):
                build("https://" + "b"*20 + ".supabase.co", fixture_key("b"*20), local, parent/"wrong", scoped_chat_rehearsal=True)
            build(FIXTURE_URL, fixture_key(), local, parent/"fixture", scoped_chat_rehearsal=True)
            self.assertIn('data-scoped-chat-rehearsal="enabled"', (parent/"fixture"/"index.html").read_text())
            self.assertTrue((parent/"fixture"/"chat-scoped-rehearsal-v1.mjs").is_file())

    def test_combined_chat_candidate_never_leaks_into_normal_build(self):
        with TemporaryDirectory() as d:
            parent = Path(d)
            local = "http://127.0.0.1:18881"
            options = dict(scoped_chat_rehearsal=True, legacy_room_rehearsal=True)
            for url, key, site, flags in (
                (FIXTURE_URL, fixture_key(), local, dict(legacy_room_rehearsal=True)),
                (FIXTURE_URL, fixture_key(), FIXTURE_SITE, options),
                ("https://" + "b"*20 + ".supabase.co", fixture_key("b"*20), local, options),
            ):
                with self.assertRaises(ValueError):
                    build(url, key, site, parent/"rejected", **flags)
                self.assertFalse((parent/"rejected").exists())
            build(FIXTURE_URL, fixture_key(), local, parent/"combined", **options)
            page = (parent/"combined"/"index.html").read_text()
            tag = page.splitlines()[1]
            self.assertIn('data-scoped-chat-rehearsal="enabled" data-legacy-room-rehearsal="enabled"', tag)
            self.assertNotIn('data-beta-chat-v1="enabled"', tag, "Combined package must not enable non-loopback beta gate")
            self.assertEqual(set(p.name for p in (parent/"combined"/"drafts").iterdir()), set(LEGACY_ROOM_MODULES))
            for folder, flags in (("regular", {}), ("scoped_only", dict(scoped_chat_rehearsal=True))):
                build(FIXTURE_URL, fixture_key(), local, parent/folder, **flags)
                self.assertFalse((parent/folder/"drafts").exists())
                self.assertFalse((parent/folder/"demo-contact-v1.html").exists())
                self.assertFalse((parent/folder/"demo-contact-v1.mjs").exists())
                self.assertFalse((parent/folder/"demo-attendance-v1.mjs").exists())
                self.assertNotIn('data-legacy-room-rehearsal="enabled"', (parent/folder/"index.html").read_text())

    def test_new_entry_point_requires_review_before_any_output(self):
        with TemporaryDirectory() as d:
            parent = Path(d)
            root = parent / "review"
            root.mkdir()
            page = (ROOT / "index.html").read_text().replace(
                "import('./competition-decision-v1.mjs')", "import('./unreviewed-workflow-v1.mjs')")
            (root / "index.html").write_text(page)
            shutil.copyfile(ROOT / "manifest.webmanifest", root / "manifest.webmanifest")
            shutil.copytree(ROOT / "scripts", root / "scripts")
            with self.assertRaisesRegex(ValueError, "Inspect new app modules.*unreviewed-workflow-v1"):
                build(FIXTURE_URL, fixture_key(), FIXTURE_SITE, parent / "out", root=root)
            self.assertFalse((parent / "out").exists())

    def test_copied_root_uses_the_exact_browser_origin(self):
        with TemporaryDirectory() as d:
            out = Path(d) / "beta"
            build(FIXTURE_URL, fixture_key(), "HTTPS://Beta.Example.Invalid:0443/", out)
            page = (out/"index.html").read_text()
            self.assertEqual(page.count(f'location.origin !== "{FIXTURE_SITE}"'), 3)
            self.assertIn(f'redirect_to:"{FIXTURE_SITE}/"', page)
            self.assertIn(f'SITE="{FIXTURE_SITE}"', (out/"sw.js").read_text())
        self.assertEqual(canonical_site_origin("http://127.0.0.1:080/", allow_local=True), "http://127.0.0.1")
        self.assertEqual(canonical_site_origin("https://beta.example.invalid:8443/"), FIXTURE_SITE + ":8443")

    def test_reject_noncanonical_or_non_separate_destinations(self):
        for value in (
            "https://sakuraconnect396-a11y.GitHub.io:443/",
            "https://sakuraconnect396-a11y.github.io./",
            "https://sakura-one.pages.dev",
            "https://beta.example.invalid:65536",
            "https://beta.example.invalid:0",
            "https://-beta.example.invalid",
            "https://beta..invalid",
            "https://beta.example.123",
            "https://beta.example.invalid/?a=b",
            "https://beta.example.invalid/#start",
            "https://other@beta.example.invalid",
            "https://127.1",
            "https://fakesakura.supabase.co/",
            "http://127.0.0.1:18766",
        ):
            with self.subTest(origin=value), self.assertRaises(ValueError):
                canonical_site_origin(value)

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
