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

    dashboard_values = [
        "https://example.invalid", "0", "ON OFF ON", "8 digits / 300s",
        "0", "DEFAULT", "smtp.example.invalid", "587", "fake-user", "sender@example.invalid",
        "0", "fixture-entry",
    ]

    def test_every_blank_retries_only_current_field(self):
        for i in range(len(self.dashboard_values)):
            with self.subTest(index=i):
                values = self.dashboard_values.copy()
                values[i:i] = ["", "  "]
                with patch.object(MODULE.getpass, "getpass", side_effect=values) as prompt, \
                        patch("builtins.print"):
                    raw, config = MODULE.dashboard_snapshot()
                self.assertEqual(prompt.call_count, len(values))
                self.assertEqual(prompt.call_args_list[i:i+3], [prompt.call_args_list[i]] * 3)
                self.assertEqual(config["redirects"], [])
                self.assertEqual(config["rate_limits"], "0")
                self.assertEqual(config["smtp_interval"], "0")
                self.assertEqual(config["credential_location"], "fixture-entry")

    def test_redirects_and_invalid_port(self):
        values = self.dashboard_values.copy()
        values[1] = " https://example.invalid/**  app://login "
        values[7:7] = ["0", "-1", "65536", "５８７", "abc", "1" * 4097]
        with patch.object(MODULE.getpass, "getpass", side_effect=values), patch("builtins.print"):
            _, config = MODULE.dashboard_snapshot()
        self.assertEqual(config["redirects"], ["https://example.invalid/**", "app://login"])
        self.assertEqual(config["smtp_port"], "587")

    def test_dashboard_archives(self):
        import hashlib
        import json
        import subprocess
        from contextlib import redirect_stdout
        from io import StringIO
        phrase = "fictional-setting-for-testing-only"
        for enabled in (True, False):
            values = self.dashboard_values.copy()
            if not enabled:
                values[6:] = ["OFF"]
                values[1] = "https://example.invalid/login"
            values.insert(1, "")
            values.extend(["", "short", phrase])
            with self.subTest(enabled=enabled), tempfile.TemporaryDirectory(dir="/dev/shm") as tmp:
                root = Path(tmp)
                output = StringIO()
                with patch.object(MODULE.Path, "home", return_value=root), \
                        patch.object(MODULE.Path, "read_text", return_value="header"), \
                        patch.object(MODULE.getpass, "getpass", side_effect=values) as prompt, \
                        patch.object(MODULE, "urlopen", side_effect=AssertionError("network")), \
                        redirect_stdout(output):
                    MODULE.main(dashboard=True)
                self.assertEqual(prompt.call_count, len(values))
                archive, = root.rglob("*dashboard-partial*.gpg")
                manifest, = root.rglob("*SHA256SUMS")
                self.assertEqual(set(archive.parent.iterdir()), {archive, manifest})
                self.assertEqual(manifest.read_text(), hashlib.sha256(archive.read_bytes()).hexdigest()
                                 + "  " + archive.name + "\n")
                for path in (archive, manifest):
                    self.assertEqual(path.stat().st_mode & 0o777, 0o600)
                for value in (phrase, "example.invalid", "fixture-entry"):
                    self.assertNotIn(value, output.getvalue())
                    self.assertNotIn(value.encode(), archive.read_bytes())
                with tempfile.TemporaryDirectory(dir="/dev/shm") as home:
                    try:
                        raw = subprocess.check_output(
                            ["gpg", "--no-options", "--homedir", home, "--batch", "--no-tty",
                             "--pinentry-mode", "loopback", "--passphrase-fd", "0",
                             "--decrypt", str(archive)], input=(phrase + "\n").encode(),
                            stderr=subprocess.DEVNULL)
                    finally:
                        subprocess.run(["gpgconf", "--homedir", home, "--kill", "gpg-agent"],
                                       stderr=subprocess.DEVNULL, check=False)
                config = json.loads(raw)
                self.assertEqual(config["redirects"], [] if enabled else ["https://example.invalid/login"])
                self.assertEqual(config["custom_smtp_enabled"], enabled)
                self.assertEqual(config["site_url"], self.dashboard_values[0])
                self.assertEqual(config["templates"], "DEFAULT")
                self.assertEqual("credential_location" in config, enabled)
                self.assertEqual("smtp_host" in config, enabled)
                self.assertNotIn("smtp_pass", config)
                if enabled:
                    self.assertEqual(config["smtp_port"], "587")
                    self.assertEqual(config["smtp_interval"], "0")

    def test_cancel_blank_redirect_does_not_save(self):
        with tempfile.TemporaryDirectory(dir="/dev/shm") as tmp:
            root = Path(tmp)
            with patch.object(MODULE.Path, "home", return_value=root), \
                    patch.object(MODULE.Path, "read_text", return_value="header"), \
                    patch.object(MODULE.getpass, "getpass", side_effect=["https://example.invalid", "", EOFError]), \
                    patch("builtins.print"), self.assertRaises(EOFError):
                MODULE.main(dashboard=True)
            self.assertFalse(any(p.is_file() for p in root.rglob("*")))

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
