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
from urllib.request import Request, urlopen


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


def fetch_config(token):
    req = Request(API_URL, headers={"Authorization": f"Bearer {token}", "Accept": "application/json"})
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


def main():
    outdir = Path.home() / ".local/share/sakura-one-private"
    outdir.mkdir(mode=0o700, parents=True, exist_ok=True)
    if outdir.is_symlink() or outdir.stat().st_mode & 0o077:
        raise RuntimeError("Private backup directory must be owner-only and not a symlink")
    if any((p / ".git").exists() for p in (outdir, *outdir.parents)):
        raise RuntimeError("Backups must remain outside Git")
    if subprocess.check_output(["findmnt", "-n", "-o", "FSTYPE", "-T", "/dev/shm"], text=True).strip() != "tmpfs":
        raise RuntimeError("Temporary GPG state requires tmpfs")

    token = validate_token(getpass.getpass("Scoped Supabase Management API token (hidden): "))
    # Authenticate and validate the complete read-only response before asking for
    # an encryption passphrase. Failed credentials must not trigger a password prompt.
    raw, config = fetch_config(token)
    token = None
    passphrase = getpass.getpass("Archive passphrase (hidden): ")
    if len(passphrase) < 20 or any(c in passphrase for c in ("\n", "\r", "\0")):
        raise ValueError("Use a private passphrase of at least 20 characters")
    fd = secret_fd(passphrase, "sakura-auth-passphrase")

    archive = sums = None
    try:
        passphrase = None
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        archive = outdir / f"sakura-production-{stamp}-auth-config.json.gpg"
        sums = outdir / f"sakura-production-{stamp}-auth-config-SHA256SUMS"
        with tempfile.TemporaryDirectory(prefix="sakura-auth-gpg-", dir="/dev/shm") as home:
            os.chmod(home, 0o700)
            try:
                with archive.open("xb") as target:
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
            os.fchmod(stream.fileno(), 0o600)
            stream.write(f"{digest}  {archive.name}\n")
            stream.flush()
            os.fsync(stream.fileno())
    except Exception:
        if archive is not None:
            archive.unlink(missing_ok=True)
        if sums is not None:
            sums.unlink(missing_ok=True)
        raise
    finally:
        os.close(fd)
        if "raw" in locals():
            raw = b""
    smtp_present = bool(config.get("smtp_host") and config.get("smtp_user"))
    smtp_secret_present = bool(config.get("smtp_pass"))
    print("Encrypted Auth config archive created; no settings changed.")
    print(f"SMTP configured: {'yes' if smtp_present else 'no'}; SMTP password included: {'yes' if smtp_secret_present else 'no'}")
    print(f"SHA256SUMS: {sums.name}")


if __name__ == "__main__":
    main()
