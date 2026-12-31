"""Restore a verified encrypted production dump into a disposable PG17 tmpfs cluster."""
import getpass
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


TOOLS = ("gpg", "gpgconf", "pg_config", "pg_restore", "psql", "swapon", "findmnt")
INITDB = "initdb"
PG_CTL = "pg_ctl"


def run(args, **kwargs):
    kwargs.setdefault("env", child_env())
    return subprocess.run(args, check=True, **kwargs)


def child_env():
    return {k: v for k, v in os.environ.items() if not k.startswith("PG")}


def secret_fd(secret):
    if not hasattr(os, "memfd_create"):
        raise RuntimeError("Linux memfd support is required")
    fd = os.memfd_create("sakura-restore-passphrase")
    os.fchmod(fd, 0o600)
    os.write(fd, secret.encode("utf-8") + b"\n")
    os.lseek(fd, 0, os.SEEK_SET)
    return fd


def safe_pg_error(error):
    match = re.search(rb"(?:^|\n)(?:pg_restore:\s+error:.*?:\s*)?ERROR:\s*(?:[0-9A-Z]{5}:\s*)?([^\r\n]+)",
                      error, re.IGNORECASE)
    if not match:
        match = re.search(rb"pg_restore:\s+error:\s*([^\r\n]+)", error, re.IGNORECASE)
    if not match:
        return ""
    message = match.group(1).decode("utf-8", "replace")
    message = re.sub(r'"[^"\r\n]*"', '"[redacted]"', message)
    message = re.sub(r"'[^'\r\n]*'", "'[redacted]'", message)
    message = re.sub(r"\s+", " ", message).strip()
    return message[:160]


def safe_restore_command_kind(error):
    match = re.search(rb"(?:^|\n)Command was:\s*([A-Za-z]+)(?:\s+([A-Za-z]+))?", error)
    if not match:
        return ""
    first = match.group(1).decode("ascii", "ignore").upper()
    second = (match.group(2) or b"").decode("ascii", "ignore").upper()
    if first in {"ALTER", "CREATE", "DROP", "GRANT", "REVOKE"} and second in {
            "ROLE", "TABLE", "DATABASE", "SCHEMA", "FUNCTION", "POLICY", "DEFAULT"}:
        return f" pg_restore_command={first} {second}"
    if first in {"ALTER", "CREATE", "DROP", "GRANT", "REVOKE"}:
        return f" pg_restore_command={first}"
    return ""


def safe_gpg_failure_kind(error):
    lowered = error.lower()
    if any(token in lowered for token in (b"broken pipe", b"write error", b"errno=32")):
        return "downstream pipe closed (secondary to consumer failure)"
    if any(token in lowered for token in (b"bad session key", b"decryption failed", b"no valid openpgp data")):
        return "decryption/authentication failure"
    if any(token in lowered for token in (b"bad mdc", b"integrity check failed", b"invalid packet")):
        return "archive integrity/format failure"
    return "unclassified GPG failure"


def safe_role_statement_hint(trace, bootstrap_role):
    """Describe the last echoed role DDL without returning role names or settings."""
    if trace is None:
        return ""
    trace.flush()
    trace.seek(0)
    last = ""
    for raw in trace:
        line = raw.decode("utf-8", "replace").strip()
        if re.match(r"^(?:CREATE|ALTER|GRANT|REVOKE)\s+ROLE\b", line, re.IGNORECASE):
            last = line
    match = re.match(r"^ALTER\s+ROLE\s+(\"(?:\"\"|[^\"])*\"|[^\s;]+)", last, re.IGNORECASE)
    if match:
        role = match.group(1)
        if role.startswith('"') and role.endswith('"'):
            role = role[1:-1].replace('""', '"')
        target = "bootstrap" if role.casefold() == bootstrap_role.casefold() else "non-bootstrap"
        return f" last_role_statement=ALTER ROLE target={target}"
    if last:
        command = re.match(r"^(CREATE|GRANT|REVOKE)\s+ROLE", last, re.IGNORECASE)
        if command:
            return f" last_role_statement={command.group(1).upper()} ROLE"
    return ""


def verify_manifest(archive, manifest):
    if not archive.is_file() or archive.is_symlink() or not manifest.is_file() or manifest.is_symlink():
        raise RuntimeError("Archive or checksum manifest is missing or unsafe")
    if archive.stat().st_mode & 0o077 or manifest.stat().st_mode & 0o077:
        raise RuntimeError("Archive and manifest must be owner-only")
    if archive.parent != manifest.parent or archive.parent.stat().st_mode & 0o077:
        raise RuntimeError("Archive and manifest must share an owner-only directory")
    if any((p / ".git").exists() for p in (archive.parent, *archive.parent.parents)):
        raise RuntimeError("Backup files must remain outside Git")
    rows = [line for line in manifest.read_text(encoding="ascii").splitlines() if line]
    if len(rows) != 2:
        raise RuntimeError("Database backup manifest must contain exactly two entries")
    expected = None
    for line in rows:
        match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        if not match:
            raise RuntimeError("Checksum manifest format is invalid")
        if match.group(2) == archive.name:
            expected = match.group(1)
    if expected is None:
        raise RuntimeError("Archive is not listed in its checksum manifest")
    digest = hashlib.sha256()
    with archive.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise RuntimeError("Encrypted archive checksum mismatch")


def require_isolation():
    fstype = subprocess.check_output(["findmnt", "-n", "-o", "FSTYPE", "-T", "/dev/shm"], text=True).strip()
    if fstype != "tmpfs":
        raise RuntimeError("/dev/shm is not tmpfs; refusing to decrypt")
    swap = subprocess.check_output(["swapon", "--show", "--noheadings"], text=True)
    if swap.strip():
        raise RuntimeError("Active swap can persist restored data; disable swap before isolated restore")
    if os.statvfs("/dev/shm").f_bavail * os.statvfs("/dev/shm").f_frsize < 512 * 1024 * 1024:
        raise RuntimeError("Less than 512 MiB is available in tmpfs")


def restore_stream(archive, passfd, command, stdin_target, bootstrap_role=None):
    os.lseek(passfd, 0, os.SEEK_SET)
    with tempfile.TemporaryDirectory(prefix="sakura-prod-gpg-", dir="/dev/shm") as gh:
        os.chmod(gh, 0o700)
        trace = tempfile.TemporaryFile(mode="w+b", dir=gh) if bootstrap_role else None
        try:
            gpg_error_file = tempfile.TemporaryFile(mode="w+b", dir=gh)
            gpg = subprocess.Popen(
                ["gpg", "--no-options", "--homedir", gh, "--batch", "--no-tty", "--pinentry-mode", "loopback",
                 "--passphrase-fd", str(passfd), "--decrypt", str(archive)],
                stdout=subprocess.PIPE, stderr=gpg_error_file, pass_fds=(passfd,), env=child_env())
            try:
                if bootstrap_role:
                    consumer = subprocess.Popen(command, stdin=subprocess.PIPE,
                                                stdout=trace if trace is not None else subprocess.DEVNULL,
                                                stderr=subprocess.PIPE, env=child_env())
                    create_line = re.compile(rb'^\s*CREATE\s+ROLE\s+"?' + re.escape(bootstrap_role.encode()) +
                                             rb'"?\s*;\s*$', re.IGNORECASE)
                    skipped = 0
                    for line in gpg.stdout:
                        if create_line.fullmatch(line):
                            skipped += 1
                            continue
                        if consumer.stdin is not None:
                            try:
                                consumer.stdin.write(line)
                            except BrokenPipeError:
                                try:
                                    consumer.stdin.close()
                                except BrokenPipeError:
                                    pass
                                consumer.stdin = None
                    if consumer.stdin is not None:
                        try:
                            consumer.stdin.close()
                        except BrokenPipeError:
                            pass
                    consumer_error = consumer.stderr.read()
                    consumer_status = consumer.wait()
                    gpg.stdout.close()
                    gpg_status = gpg.wait()
                else:
                    consumer = subprocess.Popen(command, stdin=gpg.stdout, stdout=subprocess.DEVNULL,
                                                stderr=subprocess.PIPE, env=child_env())
                    gpg.stdout.close()
                    _, consumer_error = consumer.communicate()
                    consumer_status = consumer.returncode
                    gpg_status = gpg.wait()
            except Exception:
                if gpg.poll() is None:
                    gpg.kill()
                gpg.wait()
                raise
            if consumer_status != 0:
                sqlstate = re.search(rb"ERROR:\s*([0-9A-Z]{5}):", consumer_error)
                state_text = f" SQLSTATE={sqlstate.group(1).decode('ascii')}" if sqlstate else ""
                detail = safe_pg_error(consumer_error)
                detail_text = f" PostgreSQL detail={detail}" if detail else ""
                command_text = safe_restore_command_kind(consumer_error)
                trace_text = safe_role_statement_hint(trace, bootstrap_role) if trace is not None else ""
                gpg_error_file.seek(0)
                gpg_error = gpg_error_file.read()
                gpg_text = (f"; GPG exit={gpg_status}: {safe_gpg_failure_kind(gpg_error)}"
                            if gpg_status else "")
                raise RuntimeError(f"{stdin_target} PostgreSQL import failed: consumer exit={consumer_status}"
                                   f"{state_text}{detail_text}{command_text}{trace_text}{gpg_text}")
            if gpg_status != 0:
                gpg_error_file.seek(0)
                gpg_error = gpg_error_file.read()
                raise RuntimeError(f"{stdin_target} GPG decryption/integrity failed: GPG exit={gpg_status} "
                                   f"({safe_gpg_failure_kind(gpg_error)}); "
                                   "PostgreSQL consumer exited successfully")
            if bootstrap_role and skipped != 1:
                raise RuntimeError("Role archive did not contain exactly one bootstrap-role CREATE statement")
        finally:
            subprocess.run(["gpgconf", "--homedir", gh, "--kill", "gpg-agent"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False, env=child_env())


def restore(archive, roles, passfd):
    prefix = tempfile.mkdtemp(prefix="sakura-prod-restore-", dir="/dev/shm")
    root = Path(prefix)
    os.chmod(root, 0o700)
    data = root / "data"
    sock = root / "sock"
    sock.mkdir(mode=0o700)
    port = 55439
    pg_started = False
    try:
        run([INITDB, "-D", str(data), "-U", "supabase_admin", "--no-locale", "--encoding=UTF8",
             "--auth-local=trust", "--auth-host=reject"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        run([PG_CTL, "-D", str(data), "-o", f"-h '' -p {port} -k {sock}", "-l", os.devnull, "-w", "start"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        pg_started = True
        is_superuser = subprocess.check_output(
            ["psql", "-XAtq", "-h", str(sock), "-p", str(port), "-U", "supabase_admin", "-d", "postgres",
             "-v", "ON_ERROR_STOP=1", "-c",
             "select coalesce((select rolsuper::text from pg_roles where rolname=current_user),'false')"],
            text=True, stderr=subprocess.DEVNULL, env=child_env()).strip()
        if is_superuser != "true":
            raise RuntimeError("Isolated restore session is not a PostgreSQL superuser; refusing role restore")
        restore_stream(
            roles, passfd,
            ["psql", "-Xq", "-h", str(sock), "-p", str(port), "-U", "supabase_admin", "-d", "postgres",
             "-v", "ON_ERROR_STOP=1", "-v", "VERBOSITY=verbose", "-e"],
            "role archive", bootstrap_role="supabase_admin")
        restore_stream(archive, passfd,
                       ["pg_restore", "--exit-on-error", "-h", str(sock),
                        "-p", str(port), "-U", "supabase_admin", "-d", "postgres"], "database archive")
        result = subprocess.check_output(
            ["psql", "-XAtq", "-h", str(sock), "-p", str(port), "-U", "supabase_admin", "-d", "postgres",
             "-v", "ON_ERROR_STOP=1", "-c",
             "select (select count(*) from pg_class c join pg_namespace n on n.oid=c.relnamespace "
             "where c.relkind='r' and n.nspname not in ('pg_catalog','information_schema') and n.nspname not like 'pg_toast%'),"
             " (select count(*) from pg_roles), "
             " (select count(*) from auth.users), (select count(*) from storage.objects),"
             " pg_database_size('postgres')"],
            text=True, stderr=subprocess.DEVNULL, env=child_env())
        values = result.strip().split("|")
        if len(values) != 5 or not all(v.isdigit() for v in values):
            raise RuntimeError("Post-restore aggregate verification returned an unexpected result")
        print("Isolated PostgreSQL 17 restore: PASS")
        print(f"table_count={values[0]} role_count={values[1]} auth_user_count={values[2]} "
              f"storage_object_count={values[3]} database_bytes={values[4]}")
    finally:
        if pg_started:
            subprocess.run([PG_CTL, "-D", str(data), "-m", "immediate", "-w", "stop"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        shutil.rmtree(root, ignore_errors=True)


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("roles", type=Path)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    for tool in TOOLS:
        if shutil.which(tool) is None:
            parser.error(f"Required local tool is missing: {tool}")
    bindir = Path(subprocess.check_output(["pg_config", "--bindir"], text=True).strip())
    for tool in ("initdb", "pg_ctl"):
        if not (bindir / tool).is_file():
            parser.error(f"PostgreSQL 17 server tool is missing: {tool}")
    if "17." not in subprocess.check_output(["pg_restore", "--version"], text=True) or \
            "17." not in subprocess.check_output([str(bindir / "postgres"), "--version"], text=True):
        parser.error("PostgreSQL 17 pg_restore is required")
    global INITDB, PG_CTL
    INITDB, PG_CTL = str(bindir / "initdb"), str(bindir / "pg_ctl")
    archive = args.archive.resolve(strict=True)
    roles = args.roles.resolve(strict=True)
    manifest = args.manifest.resolve(strict=True)
    verify_manifest(archive, manifest)
    verify_manifest(roles, manifest)
    require_isolation()
    phrase = getpass.getpass("Backup encryption passphrase (hidden): ")
    if not phrase or any(c in phrase for c in ("\n", "\r", "\0")):
        parser.error("Invalid passphrase input")
    fd = secret_fd(phrase)
    phrase = None
    try:
        restore(archive, roles, fd)
    finally:
        os.close(fd)


if __name__ == "__main__":
    main()
