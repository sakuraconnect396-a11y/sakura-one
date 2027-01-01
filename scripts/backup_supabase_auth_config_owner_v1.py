"""Owner-run encrypted GET backup of Supabase Auth/SMTP configuration."""
import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener


class RejectRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


urlopen = build_opener(RejectRedirect()).open


PROJECT_REF = "svpuclllwqcyqyvfsrse"
API_URL = f"https://api.supabase.com/v1/projects/{PROJECT_REF}/config/auth"
SCOPED_PAT_PREFIX = "sbp_fc"


def validate_token(token):
    token = token.strip()
    if not token or any(char.isspace() for char in token) or "\0" in token:
        raise ValueError("A valid token is required")
    if not token.startswith(SCOPED_PAT_PREFIX):
        raise ValueError("A scoped Supabase personal access token is required; no API request was made")
    return token


def secret_fd(value, label):
    if not hasattr(os, "memfd_create"):
        raise RuntimeError("Linux memfd support is required")
    fd = os.memfd_create(label)
    os.fchmod(fd, 0o600)
    os.write(fd, value.encode("utf-8") + b"\n")
    os.lseek(fd, 0, os.SEEK_SET)
    return fd


def safe_http_diagnostic(error):
    """Return only opaque request metadata and documented permission identifiers."""
    parts = []
    headers = error.headers or {}
    request_id = headers.get("x-request-id") or headers.get("x-supabase-request-id")
    if isinstance(request_id, str) and re.fullmatch(r"[A-Za-z0-9._:-]{1,80}", request_id):
        parts.append("request_id=" + request_id)
    try:
        payload = json.loads(error.read(4096))
    except (AttributeError, OSError, ValueError, TypeError):
        payload = None
    if isinstance(payload, dict):
        code = payload.get("code") or payload.get("error")
        if isinstance(code, str) and re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", code):
            parts.append("api_code=" + code)
        missing = payload.get("missing_permissions")
        if isinstance(missing, list):
            safe = [item for item in missing if isinstance(item, str)
                    and re.fullmatch(r"[a-z0-9_]{1,80}", item)]
            if safe:
                parts.append("missing_permissions=" + ",".join(safe[:8]))
    return (" (" + "; ".join(parts) + ")") if parts else ""


def fetch_config(token, *, project=PROJECT_REF):
    if project not in {PROJECT_REF, "ueyiqauadzsghsvwchhj"}:
        raise ValueError("Unexpected Auth configuration source")
    url = API_URL if project == PROJECT_REF else f"https://api.supabase.com/v1/projects/{project}/config/auth"
    req = Request(url, headers={"Authorization": f"Bearer {token}", "Accept": "application/json"})
    try:
        with urlopen(req, timeout=30) as response:
            if response.status != 200:
                raise RuntimeError("Auth config GET did not return HTTP 200")
            raw = response.read(5 * 1024 * 1024 + 1)
    except HTTPError as error:
        status = error.code
        diagnostic = safe_http_diagnostic(error)
        error.close()
        if status == 401:
            raise RuntimeError(
                "Management API did not authenticate the bearer token (HTTP 401). "
                "The token value/account/expiry state needs checking; no config was read or changed."
                + diagnostic) from None
        if status == 403:
            raise RuntimeError(
                "Management API denied this project permission (HTTP 403). "
                "Check project scope and Auth config Read only; do not add write permissions."
                + diagnostic) from None
        raise RuntimeError(
            f"Auth config GET failed (HTTP {status}); no configuration was changed" + diagnostic) from None
    except URLError:
        raise RuntimeError("Auth config GET failed; check network and TLS") from None
    if len(raw) > 5 * 1024 * 1024:
        raise RuntimeError("Auth config response exceeded the safety limit")
    config = json.loads(raw)
    if not isinstance(config, dict) or not config:
        raise RuntimeError("Auth config response was not a non-empty object")
    return raw, config


def dashboard_field(label, *, port=False):
    while True:
        value = getpass.getpass(label + "（非表示）: ").strip()
        if not value:
            print("空欄です。前の項目は保持しています。この項目だけ入力してください。")
        elif len(value) > 4096 or any(c in value for c in ("\n", "\r", "\0")):
            print("1行、4096文字以内で入力してください。")
        elif port and not (re.fullmatch(r"[0-9]{1,5}", value) and 1 <= int(value) <= 65535):
            print("SMTPポートは1〜65535の半角数字で入力してください。")
        else:
            return value


def dashboard_snapshot():
    """Offline recovery notes. Never request a PAT, SMTP password or actual user data."""
    config = {"source": "dashboard_partial", "project_ref": PROJECT_REF}
    config["site_url"] = dashboard_field("Site URL")
    redirects = dashboard_field("Redirect URLs（0件なら半角 0、複数は空白区切り）")
    config["redirects"] = [] if redirects == "0" else redirects.split()
    for name, label in (
        ("email_policy", "Email signup / confirmation / secure email change（各ON/OFF）"),
        ("otp", "Email OTP length and expiry"),
        ("rate_limits", "Email rate limits（既定なら DEFAULT）"),
        ("templates", "Email template versions or private backup location（既定なら DEFAULT）"),
    ):
        config[name] = dashboard_field(label)

    host = dashboard_field("SMTP host（カスタムSMTPが無効の場合のみ OFF）")
    config["custom_smtp_enabled"] = host.upper() != "OFF"
    if config["custom_smtp_enabled"]:
        config["smtp_host"] = host
        config["smtp_port"] = dashboard_field("SMTP port", port=True)
        config["smtp_user"] = dashboard_field("SMTP user")
        config["smtp_sender"] = dashboard_field("Sender address and name（名前なしならアドレスのみ）")
        config["smtp_interval"] = dashboard_field("Minimum send interval（既定なら DEFAULT）")
        config["credential_location"] = dashboard_field(
            "SMTPの保管庫の項目名のみ。パスワードは入力禁止")
    return json.dumps(config).encode(), config


def main(dashboard=False):
    outdir = Path.home() / ".local/share/sakura-one-private"
    outdir.mkdir(mode=0o700, parents=True, exist_ok=True)
    if outdir.is_symlink() or outdir.stat().st_mode & 0o077:
        raise RuntimeError("Private backup directory must be owner-only and not a symlink")
    if any((p / ".git").exists() for p in (outdir, *outdir.parents)):
        raise RuntimeError("Backups must remain outside Git")
    if subprocess.check_output(["findmnt", "-n", "-o", "FSTYPE", "-T", "/dev/shm"], text=True).strip() != "tmpfs":
        raise RuntimeError("Temporary GPG state requires tmpfs")

    if Path("/proc/swaps").read_text().splitlines()[1:]:
        raise RuntimeError("Active swap detected. Stop before entering credentials.")
    if dashboard:
        raw, config = dashboard_snapshot()
    else:
        raw, config = fetch_config(validate_token(getpass.getpass(
            "Scoped Supabase Management API token (hidden): ")))
    while True:
        passphrase = getpass.getpass("Archive passphrase（20文字以上・非表示）: ")
        if len(passphrase.strip()) >= 20 and not any(c in passphrase for c in ("\n", "\r", "\0")):
            break
        if not dashboard:
            raise ValueError("Use a private passphrase of at least 20 characters")
        print("設定は保持しています。保管用パスフレーズは20文字以上で入力してください。")
    fd = secret_fd(passphrase, "sakura-auth-passphrase")

    created = []
    try:
        passphrase = None
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        if dashboard:
            stamp += "-dashboard-partial"
        archive = outdir / f"sakura-production-{stamp}-auth-config.json.gpg"
        sums = outdir / f"sakura-production-{stamp}-auth-config-SHA256SUMS"
        with tempfile.TemporaryDirectory(prefix="sakura-auth-gpg-", dir="/dev/shm") as home:
            os.chmod(home, 0o700)
            try:
                with archive.open("xb") as target:
                    created.append(archive)
                    os.fchmod(target.fileno(), 0o600)
                    result = subprocess.run(
                        ["gpg", "--no-options", "--homedir", home, "--batch", "--no-tty",
                         "--pinentry-mode", "loopback", "--passphrase-fd", str(fd), "--symmetric",
                         "--cipher-algo", "AES256", "--s2k-digest-algo", "SHA512"],
                        input=raw, stdout=target, stderr=subprocess.DEVNULL, pass_fds=(fd,), check=False)
                    target.flush()
                    os.fsync(target.fileno())
                if result.returncode != 0 or not archive.stat().st_size:
                    raise RuntimeError("Auth config encryption failed")
                os.lseek(fd, 0, os.SEEK_SET)
                checked = subprocess.run(
                    ["gpg", "--no-options", "--homedir", home, "--batch", "--no-tty",
                     "--pinentry-mode", "loopback", "--passphrase-fd", str(fd), "--decrypt", str(archive)],
                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, pass_fds=(fd,), check=False)
                if checked.returncode != 0 or checked.stdout != raw:
                    raise RuntimeError("Encrypted Auth config archive failed integrity verification")
            finally:
                subprocess.run(["gpgconf", "--homedir", home, "--kill", "gpg-agent"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        with sums.open("x", encoding="ascii") as stream:
            created.append(sums)
            os.fchmod(stream.fileno(), 0o600)
            stream.write(f"{digest}  {archive.name}\n")
            stream.flush()
            os.fsync(stream.fileno())
    except Exception:
        for path in created:
            path.unlink(missing_ok=True)
        raise
    finally:
        os.close(fd)
        if "raw" in locals():
            raw = b""
    print("Encrypted partial Dashboard notes verified." if dashboard else
          "Encrypted Auth API response verified.")
    if not dashboard or config["custom_smtp_enabled"]:
        print("SMTP credential recovery requires separate verification in the existing password manager.")
    print(f"SHA256SUMS: {sums.name}")


if __name__ == "__main__":
    import argparse
    import warnings
    warnings.simplefilter("error", getpass.GetPassWarning)
    parser = argparse.ArgumentParser()
    parser.add_argument("--dashboard", action="store_true", help="Offline partial notes only")
    main(parser.parse_args().dashboard)
