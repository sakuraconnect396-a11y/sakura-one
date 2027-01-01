"""Owner-only DPAPI checks and optional scoped, read-only Auth metadata preservation."""
from pathlib import Path
import base64
import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from urllib.parse import urlsplit

import backup_supabase_auth_config_owner_v1 as auth

PROJECTS = {"production": auth.PROJECT_REF, "beta": "ueyiqauadzsghsvwchhj"}
PS = "/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"


def dpapi(data, action):
    if action not in ("Protect", "Unprotect"):
        raise ValueError("Invalid action")
    script = """$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Security
$b=[Convert]::FromBase64String([Console]::In.ReadToEnd())
$o=[Security.Cryptography.ProtectedData]::ACTION($b,$null,'CurrentUser')
[Console]::Out.Write([Convert]::ToBase64String($o))""".replace("ACTION", action)
    r = subprocess.run([PS, "-NoProfile", "-NonInteractive", "-Command", script],
                       input=base64.b64encode(data), stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, check=True, timeout=25)
    return base64.b64decode(r.stdout, validate=True)


def check_public(root, origin):
    prefix = "beta-" if origin == "beta" else ""
    files = sorted(root.glob(prefix + "auth-public-*.dpapi"))
    if not files:
        raise ValueError("No public snapshot")
    p = files[-1]
    sums = p.with_suffix(".sha256")
    for item in (p, sums):
        st = item.lstat()
        if (item.is_symlink() or not item.is_file() or st.st_uid != os.getuid()
                or st.st_mode & 0o077 or st.st_nlink != 1 or st.st_size > 2**20):
            raise ValueError("Unsafe Auth snapshot")
    data = p.read_bytes()
    if sums.read_text() != hashlib.sha256(data).hexdigest() + "  " + p.name + "\n":
        raise ValueError("Checksum mismatch")
    doc = json.loads(dpapi(data, "Unprotect"))
    ref = PROJECTS[origin]
    if (doc["project"] != ref or doc["scope"] != "public_partial"
            or doc["source"] != f"https://{ref}.supabase.co/auth/v1/settings"
            or not isinstance(doc["settings"].get("external"), dict)
            or not doc["settings"]["external"]
            or not all(type(x) is bool for x in doc["settings"]["external"].values())):
        raise ValueError("Expected public Auth metadata")


def metadata(cfg):
    # Whitelist only. Never retain passwords, keys, tokens or unreviewed provider fields.
    allowed = {"disable_signup", "mailer_autoconfirm", "mailer_otp_exp", "mailer_otp_length",
               "smtp_port", "smtp_max_frequency", "rate_limit_email_sent",
               "external_email_enabled", "mailer_secure_email_change_enabled"}
    out = {k: v for k, v in cfg.items() if k in allowed and type(v) in (bool, int)}
    for key in ("smtp_host", "smtp_admin_email", "smtp_sender_name", "site_url", "uri_allow_list"):
        val = cfg.get(key)
        if not isinstance(val, str) or not val or "*" in val:
            continue
        if key in ("site_url", "uri_allow_list") and any(
                urlsplit(u.strip()).username or "?" in u or "#" in u for u in val.split(",")):
            continue
        out[key] = val
    if not {"site_url", "disable_signup", "mailer_autoconfirm"} <= out.keys():
        raise ValueError("Incomplete management result")
    return out


def preserve(root, token):
    for origin, ref in PROJECTS.items():
        try:
            check_public(root, origin)
            print(origin, "AUTH_PUBLIC_DPAPI_OK")
        except Exception as exc:
            print(origin, "AUTH_PUBLIC_HOLD", type(exc).__name__)
    if not token:
        print("AUTH_SMTP_MANAGEMENT_PENDING")
        return
    try:
        token = auth.validate_token(token)
    except ValueError:
        print("AUTH_SMTP_SCOPED_SESSION_UNAVAILABLE")
        return
    for origin, ref in PROJECTS.items():
        try:
            _, cfg = auth.fetch_config(token, project=ref)
            filtered = metadata(cfg)
            del cfg, _
            now = datetime.now(timezone.utc)
            raw = json.dumps(dict(project=ref, captured_at=now.isoformat(),
                                  scope="management_partial_no_secrets", settings=filtered)).encode()
            blob = dpapi(raw, "Protect")
            if not blob or blob == raw or dpapi(blob, "Unprotect") != raw:
                raise ValueError("Encryption verification failed")
            name = origin + now.strftime("-management-partial-%Y%m%dT%H%M%S%fZ.dpapi")
            out = root / name
            with out.open("xb") as f:
                f.write(blob)
                f.flush()
                os.fsync(f.fileno())
            if dpapi(out.read_bytes(), "Unprotect") != raw:
                raise ValueError("Readback failure")
            print(origin, "AUTH_MANAGEMENT_PARTIAL_OK",
                  "SMTP_HOST_PRESENT" if "smtp_host" in filtered else "SMTP_HOST_UNKNOWN")
        except Exception as exc:
            print(origin, "AUTH_MANAGEMENT_HOLD", type(exc).__name__)
    print("SMTP_SECRET_RECOVERY_NOT_VERIFIED")
