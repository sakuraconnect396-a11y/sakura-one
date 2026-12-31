"""Synthetic checks for Auth config PAT validation and prompt ordering."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from email.message import Message
from io import BytesIO
from unittest.mock import patch
from urllib.error import HTTPError


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/backup_supabase_auth_config_owner_v1.py"
SPEC = importlib.util.spec_from_file_location("auth_config_backup", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
ORIGINAL_FETCH_CONFIG = MODULE.fetch_config


class AuthConfigBackupOrderTest(unittest.TestCase):
    def run_main(self, token, fetch):
        events = []

        def prompt(label):
            if "token" in label.lower():
                events.append("token_prompt")
                return token
            events.append("passphrase_prompt")
            return "too-short"

        def fetch_wrapper(value):
            events.append("GET")
            return fetch(value)

        with tempfile.TemporaryDirectory(prefix="sakura-auth-order-", dir="/dev/shm") as tmp:
            root = Path(tmp)
            with patch.object(MODULE.Path, "read_text", return_value="header"), patch.object(MODULE.Path, "home", return_value=root), \
                    patch.object(MODULE.getpass, "getpass", side_effect=prompt), \
                    patch.object(MODULE, "fetch_config", side_effect=fetch_wrapper), \
                    patch.object(MODULE.subprocess, "check_output", return_value="tmpfs"):
                with self.assertRaises((RuntimeError, ValueError)):
                    MODULE.main()
        return events

    def test_bad_token_format_stops_before_api_or_passphrase(self):
        events = self.run_main("synthetic-not-a-pat", lambda _: self.fail("GET must not run"))
        self.assertEqual(events, ["token_prompt"])

    def test_401_stops_before_passphrase_prompt(self):
        def unauthorized(_token):
            with patch.object(MODULE, "urlopen",
                              side_effect=HTTPError(MODULE.API_URL, 401, "synthetic", None, None)):
                return ORIGINAL_FETCH_CONFIG(_token)

        events = self.run_main("sbp_fcsynthetic-only", unauthorized)
        self.assertEqual(events, ["token_prompt", "GET"])

    def test_403_permission_denial_stops_before_passphrase_prompt(self):
        def forbidden(_token):
            with patch.object(MODULE, "urlopen",
                              side_effect=HTTPError(MODULE.API_URL, 403, "synthetic", None, None)):
                return ORIGINAL_FETCH_CONFIG(_token)

        events = self.run_main("sbp_fcsynthetic-only", forbidden)
        self.assertEqual(events, ["token_prompt", "GET"])

    def test_successful_authentication_precedes_passphrase_prompt(self):
        def authorized(_token):
            return b'{"smtp_host":"synthetic.invalid"}', {"smtp_host": "synthetic.invalid"}

        events = self.run_main(" sbp_fcsynthetic-only ", authorized)
        self.assertEqual(events, ["token_prompt", "GET", "passphrase_prompt"])

    def test_http_error_diagnostic_keeps_only_safe_metadata(self):
        headers = Message()
        headers["X-Request-ID"] = "fixture-req-123"
        body = (b'{"code":"invalid_token","missing_permissions":["auth_config_read"],'
                b'"message":"PRIVATE synthetic body"}')
        error = HTTPError(MODULE.API_URL, 401, "synthetic", headers, BytesIO(body))
        diagnostic = MODULE.safe_http_diagnostic(error)
        error.close()
        self.assertIn("request_id=fixture-req-123", diagnostic)
        self.assertIn("api_code=invalid_token", diagnostic)
        self.assertIn("missing_permissions=auth_config_read", diagnostic)
        self.assertNotIn("PRIVATE", diagnostic)
        self.assertNotIn("synthetic body", diagnostic)

    def test_offline_archive(self):
        import hashlib
        with tempfile.TemporaryDirectory(dir="/dev/shm") as tmp:
            root = Path(tmp)
            def answer(label):
                if "port" in label:
                    return "587"
                return "fictional-setting-for-testing-only"
            with patch.object(MODULE.Path, "home", return_value=root), \
                    patch.object(MODULE.Path, "read_text", return_value="header"), \
                    patch.object(MODULE.getpass, "getpass", side_effect=answer), \
                    patch.object(MODULE, "urlopen", side_effect=AssertionError("network")):
                MODULE.main(dashboard=True)
            archive, = root.rglob("*dashboard-partial*.gpg")
            manifest, = root.rglob("*SHA256SUMS")
            self.assertNotIn(b"fictional-setting", archive.read_bytes())
            self.assertEqual(manifest.read_text(), hashlib.sha256(archive.read_bytes()).hexdigest()
                             + "  " + archive.name + "\n")
            for path in (archive, manifest):
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_redirect_blocked(self):
        self.assertIsNone(MODULE.RejectRedirect().redirect_request(
            None, None, 302, "", {}, "https://example.invalid/"))

    def test_target_project_and_endpoint_are_fixed(self):
        self.assertEqual(MODULE.PROJECT_REF, "svpuclllwqcyqyvfsrse")
        self.assertEqual(MODULE.API_URL,
                         "https://api.supabase.com/v1/projects/svpuclllwqcyqyvfsrse/config/auth")

    def test_get_uses_bearer_and_read_only_method(self):
        captured = {}

        class Response:
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self, _limit):
                return b'{"smtp_host":"fixture.invalid"}'

        def respond(request, timeout):
            captured["url"] = request.full_url
            captured["method"] = request.get_method()
            captured["headers"] = dict(request.header_items())
            captured["timeout"] = timeout
            return Response()

        with patch.object(MODULE, "urlopen", side_effect=respond):
            raw, config = MODULE.fetch_config("sbp_fcsynthetic-only")
        self.assertEqual(captured["url"], MODULE.API_URL)
        self.assertEqual(captured["method"], "GET")
        self.assertEqual(captured["headers"].get("Authorization"), "Bearer sbp_fcsynthetic-only")
        self.assertEqual(captured["timeout"], 30)
        self.assertEqual(config, {"smtp_host": "fixture.invalid"})
        self.assertEqual(raw, b'{"smtp_host":"fixture.invalid"}')


if __name__ == "__main__":
    unittest.main()
