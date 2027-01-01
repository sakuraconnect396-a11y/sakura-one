"""Restore a verified encrypted production or beta dump into a disposable PG17 tmpfs cluster."""
import getpass
import hashlib
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import tempfile


TOOLS = ("gpg", "gpgconf", "swapon", "findmnt")
INITDB = "initdb"
PG_CTL = "pg_ctl"
PG_BIN = None
EXPECTED_EXTENSIONS = {
    "pg_cron": "1.6.4",
    "pg_stat_statements": "1.11",
    "pgcrypto": "1.3",
    "plpgsql": "1.0",
    "supabase_vault": "0.3.2",
    "uuid-ossp": "1.1",
}
REQUIRED_PRELOAD = (
    "pg_stat_statements", "pgaudit", "plpgsql", "plpgsql_check", "pg_cron", "pg_net",
    "pgsodium", "auto_explain", "pg_tle", "plan_filter", "supabase_vault",
)
REQUIRED_SESSION_PRELOAD = ("supautils",)


def run(args, **kwargs):
    kwargs.setdefault("env", child_env())
    return subprocess.run(args, check=True, **kwargs)


def child_env():
    return {k: v for k, v in os.environ.items() if not k.startswith("PG")}


def discover_supabase_pg17():
    root = Path.home() / ".supabase/cache/stack/slim-services/postgres/17.12.0.012-r0/linux-amd64"
    candidates = sorted(root.glob("*/bin/pg_config"))
    expected = ", ".join(f"{name}={version}" for name, version in EXPECTED_EXTENSIONS.items())
    for config in candidates:
        bindir = config.parent
        try:
            version = subprocess.check_output([str(config), "--version"], text=True).strip()
            sharedir = Path(subprocess.check_output([str(config), "--sharedir"], text=True).strip())
            pkglibdir = Path(subprocess.check_output([str(config), "--pkglibdir"], text=True).strip())
        except (OSError, subprocess.CalledProcessError):
            continue
        if "PostgreSQL 17.12" not in version:
            continue
        valid = True
        for name, required_version in EXPECTED_EXTENSIONS.items():
            control = sharedir / "extension" / f"{name}.control"
            library = pkglibdir / f"{name}.so"
            if not control.is_file():
                valid = False
                break
            match = re.search(r"(?m)^\s*default_version\s*=\s*'([^']+)'", control.read_text())
            if not match or match.group(1) != required_version:
                valid = False
                break
            module = re.search(r"(?m)^\s*module_pathname\s*=\s*'\$libdir/([^']+)'", control.read_text())
            if module and not (pkglibdir / f"{module.group(1)}.so").is_file():
                valid = False
                break
        if valid and all((pkglibdir / f"{name}.so").is_file() for name in REQUIRED_PRELOAD):
            return bindir
    raise RuntimeError("Matching Supabase PostgreSQL 17.12 extension runtime is missing or incomplete; "
                       f"required extensions: {expected}; restore refused")


def validate_runtime_dependencies(bindir):
    config = bindir / "pg_config"
    sharedir = Path(subprocess.check_output([str(config), "--sharedir"], text=True).strip())
    pkglibdir = Path(subprocess.check_output([str(config), "--pkglibdir"], text=True).strip())
    missing = [name for name in REQUIRED_PRELOAD if not (pkglibdir / f"{name}.so").is_file()]
    if missing:
        raise RuntimeError("Supabase preload dependency bundle is incomplete; restore refused")
    if any(not (pkglibdir / f"{name}.so").is_file() for name in REQUIRED_SESSION_PRELOAD):
        raise RuntimeError("Supabase session preload dependency bundle is incomplete; restore refused")
    dependencies = {}
    for name, version in EXPECTED_EXTENSIONS.items():
        control = (sharedir / "extension" / f"{name}.control").read_text(encoding="utf-8")
        requires = re.search(r"(?m)^\s*requires\s*=\s*'([^']*)'", control)
        dependencies[name] = [item.strip() for item in requires.group(1).split(",") if item.strip()] if requires else []
        if dependencies[name]:
            unavailable = [item for item in dependencies[name] if item not in EXPECTED_EXTENSIONS]
            if unavailable:
                raise RuntimeError("Supabase extension dependency is not part of the verified bundle; restore refused")
    return dependencies


def configure_supautils(data, bindir):
    config_source = bindir.parent / "share/supabase-cli/config/supautils.conf"
    if not config_source.is_file():
        raise RuntimeError("Matching Supabase supautils configuration is missing; restore refused")
    shutil.copyfile(config_source, data / "supautils.conf")
    with (data / "postgresql.conf").open("a", encoding="utf-8") as config:
        config.write("\ninclude = 'supautils.conf'\n")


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
    _check_digest(archive, manifest)


def _check_digest(archive, manifest):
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


def decrypt_archive_to_tmpfs(archive, passfd, destination):
    """Decrypt only into owner-only tmpfs; caller must remove the destination."""
    os.lseek(passfd, 0, os.SEEK_SET)
    with tempfile.TemporaryDirectory(prefix="sakura-prod-toc-", dir="/dev/shm") as gh:
        os.chmod(gh, 0o700)
        gpg_error_file = tempfile.TemporaryFile(mode="w+b", dir=gh)
        with destination.open("wb") as out:
            gpg_status = subprocess.run(
                ["gpg", "--no-options", "--homedir", gh, "--batch", "--no-tty", "--pinentry-mode",
                 "loopback", "--passphrase-fd", str(passfd), "--decrypt", str(archive)],
                stdout=out, stderr=gpg_error_file, pass_fds=(passfd,), env=child_env(), check=False).returncode
        os.chmod(destination, 0o600)
        if gpg_status != 0:
            gpg_error_file.seek(0)
            destination.unlink(missing_ok=True)
            raise RuntimeError("Encrypted archive decryption/integrity failed: GPG " +
                               safe_gpg_failure_kind(gpg_error_file.read()))


def restore_database_archive(archive, passfd, sock, port):
    """Restore every TOC item, routing event triggers to their source owners."""
    root = Path(tempfile.mkdtemp(prefix="sakura-restore-toc-", dir="/dev/shm"))
    os.chmod(root, 0o700)
    try:
        plain_archive = root / "database.dump"
        decrypt_archive_to_tmpfs(archive, passfd, plain_archive)
        toc_result = subprocess.run([str(PG_BIN / "pg_restore"), "--list", str(plain_archive)],
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    env=child_env(), check=False)
        if toc_result.returncode != 0:
            detail = safe_pg_error(toc_result.stderr)
            raise RuntimeError("Decrypted archive TOC verification failed: " +
                               (detail or "pg_restore list failed"))
        lines = toc_result.stdout.decode("utf-8", "strict").splitlines()
        trigger_owners = {}
        for line in lines:
            if line.lstrip().startswith(";") or " EVENT TRIGGER - " not in line:
                continue
            owner = line.rsplit(None, 1)[-1]
            if owner not in {"postgres", "supabase_admin"}:
                raise RuntimeError("Archive contains an event trigger with an unverified owner; restore refused")
            trigger_owners.setdefault(owner, []).append(line)
        if not trigger_owners:
            raise RuntimeError("Archive contains no event trigger TOC entries; source/restore parity is unverified")
        common = [line for line in lines if not (not line.lstrip().startswith(";") and
                                                   " EVENT TRIGGER - " in line)]
        plans = [("supabase_admin", common, "database archive objects")]
        for owner, owner_lines in trigger_owners.items():
            plans.append((owner, [line for line in lines if line in owner_lines],
                          f"event trigger archive objects owned by {owner}"))
        for index, (owner, selected, label) in enumerate(plans):
            list_file = root / f"restore-{index}.list"
            list_file.write_text("\n".join(selected) + "\n", encoding="utf-8")
            os.chmod(list_file, 0o600)
            command = [str(PG_BIN / "pg_restore"), "--exit-on-error", "--use-list", str(list_file),
                       "-h", str(sock), "-p", str(port), "-U", owner, "-d", "postgres", str(plain_archive)]
            result = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                                    env=child_env(), check=False)
            if result.returncode != 0:
                detail = safe_pg_error(result.stderr)
                command_text = safe_restore_command_kind(result.stderr)
                raise RuntimeError(f"{label} PostgreSQL import failed: consumer exit={result.returncode}"
                                   f"{(' PostgreSQL detail=' + detail) if detail else ''}{command_text}")
    finally:
        shutil.rmtree(root, ignore_errors=True)


def expected_extensions(project):
    if project == "production":
        return EXPECTED_EXTENSIONS.copy()
    if project == "beta":
        return {k: v for k, v in EXPECTED_EXTENSIONS.items() if k != "pg_cron"}
    raise ValueError("Unrecognized archive source")


def beta_catalog_check():
    rows = ",".join(f"('{k}','{v}')" for k, v in expected_extensions("beta").items())
    return (
        f"with expected(name,version) as (values {rows}), "
        "actual as (select extname::text,extversion from pg_extension) "
        "select current_setting('server_version_num')::int = 170012 "
        "and not exists ((table expected except table actual) union all "
        "(table actual except table expected)) "
        "and (select count(*)=6 and bool_and(pg_get_userbyid(evtowner)='supabase_admin') "
        "from pg_event_trigger) "
        "and (select count(*)=63 from pg_class where relnamespace='public'::regnamespace "
        "and relkind in ('r','p'))"
    )


def archive_origin(archive, roles, manifest):
    match = re.fullmatch(r"sakura-(production|beta)-[0-9]{8}T[0-9]{6}Z-SHA256SUMS", manifest.name)
    if not match:
        raise RuntimeError("Expected a source-qualified backup manifest")
    prefix = manifest.name.removesuffix("SHA256SUMS")
    if archive.name != prefix + "database.dump.gpg" or roles.name != prefix + "roles.sql.gpg":
        raise RuntimeError("Database and roles must match the same source and time")
    return match[1]


def verify_beta_storage_auth(row):
    fields = row.split("|")
    if len(fields) != 9:
        raise RuntimeError("RESTORE_SUMMARY_FORMAT")
    buckets, public, objects, options, policies, rules, identities, sessions, rls = fields
    if identities != "0" or sessions != "0":
        raise RuntimeError("RESTORE_AUTH_REFERENCE")
    if objects != "0":
        raise RuntimeError("RESTORE_STORAGE_OBJECTS_NEED_SEPARATE_VERIFICATION")
    if (buckets, public, policies, rls) != ("2", "0", "8", "2"):
        raise RuntimeError("RESTORE_STORAGE_ACCESS")
    if options != "44f36a640afd9fd169b9dba8caecc593" or rules != "4ab1c221f49f697c0abfe929fdb17046":
        raise RuntimeError("RESTORE_STORAGE_DEFINITIONS")


def check_vault_count(project, rows):
    # A DB integrity pass never certifies recovery of a separate Vault key.
    if not re.fullmatch(r"0|[1-9][0-9]*", rows):
        raise RuntimeError("RESTORE_VAULT_COUNT_INVALID")
    if project == "beta" and rows != "0":
        raise RuntimeError("RESTORE_VAULT_KEY_VERIFICATION_REQUIRED")


def restore(archive, roles, passfd, synthetic_root_key=None, expected_synthetic_vault_secret=None, *, project="production"):
    expected = expected_extensions(project)
    prefix = tempfile.mkdtemp(prefix="sakura-prod-restore-", dir="/dev/shm")
    root = Path(prefix)
    os.chmod(root, 0o700)
    data = root / "data"
    sock = root / "sock"
    sock.mkdir(mode=0o700)
    port = 55439
    pg_started = False
    try:
        synthetic_key = synthetic_root_key or secrets.token_hex(32)
        if not re.fullmatch(r"[0-9a-f]{64}", synthetic_key):
            raise RuntimeError("Synthetic isolated Vault key is invalid")
        getkey = root / "synthetic-getkey"
        getkey.write_text(f"#!/bin/sh\nprintf '%s\\n' '{synthetic_key}'\n", encoding="ascii")
        os.chmod(getkey, 0o700)
        synthetic_key = None
        run([INITDB, "-D", str(data), "-U", "supabase_admin", "--no-locale", "--encoding=UTF8",
             "--auth-local=trust", "--auth-host=reject"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        configure_supautils(data, PG_BIN)
        preload = ", ".join(REQUIRED_PRELOAD)
        run([PG_CTL, "-D", str(data), "-o",
             f"-h '' -p {port} -k {sock} -c shared_preload_libraries='{preload}' "
             f"-c session_preload_libraries=supautils "
             f"-c cron.database_name=postgres -c cron.launch_active_jobs=off "
             f"-c pg_net.database_name=template1 "
             f"-c pgsodium.getkey_script={getkey} -c vault.getkey_script={getkey}",
             "-l", os.devnull, "-w", "start"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        pg_started = True
        is_superuser = subprocess.check_output(
            [str(PG_BIN / "psql"), "-XAtq", "-h", str(sock), "-p", str(port), "-U", "supabase_admin", "-d", "postgres",
             "-v", "ON_ERROR_STOP=1", "-c",
             "select coalesce((select rolsuper::text from pg_roles where rolname=current_user),'false')"],
            text=True, stderr=subprocess.DEVNULL, env=child_env()).strip()
        if is_superuser != "true":
            raise RuntimeError("Isolated restore session is not a PostgreSQL superuser; refusing role restore")
        restore_stream(
            roles, passfd,
            [str(PG_BIN / "psql"), "-Xq", "-h", str(sock), "-p", str(port), "-U", "supabase_admin", "-d", "postgres",
             "-v", "ON_ERROR_STOP=1", "-v", "VERBOSITY=verbose", "-e"],
            "role archive", bootstrap_role="supabase_admin")
        # Supabase production's postgres database is owned by postgres. initdb's
        # bootstrap database is owned by supabase_admin, so reproduce the
        # production database ownership before importing its schema/archive.
        subprocess.run(
            [str(PG_BIN / "psql"), "-Xq", "-h", str(sock), "-p", str(port),
             "-U", "supabase_admin", "-d", "postgres", "-v", "ON_ERROR_STOP=1",
             "-c", "ALTER DATABASE postgres OWNER TO postgres"],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=child_env())
        restore_database_archive(archive, passfd, sock, port)
        expected_extension_rows = ",".join(
            f"('{name}','{version}')" for name, version in expected.items())
        result = subprocess.check_output(
            [str(PG_BIN / "psql"), "-XAtq", "-h", str(sock), "-p", str(port), "-U", "supabase_admin", "-d", "postgres",
             "-v", "ON_ERROR_STOP=1", "-c",
             "select (select count(*) from pg_class c join pg_namespace n on n.oid=c.relnamespace "
             "where c.relkind='r' and n.nspname not in ('pg_catalog','information_schema') and n.nspname not like 'pg_toast%'),"
             " (select count(*) from pg_roles), "
             " (select count(*) from auth.users), (select count(*) from storage.objects),"
             f" (select count(*) from pg_extension where (extname,extversion) in (values {expected_extension_rows})),"
             " pg_database_size('postgres')"],
            text=True, stderr=subprocess.DEVNULL, env=child_env())
        values = result.strip().split("|")
        if len(values) != 6 or not all(v.isdigit() for v in values) or values[4] != str(len(expected)):
            raise RuntimeError("Post-restore aggregate verification returned an unexpected result")
        if project == "beta":
            cmd = [str(PG_BIN / "psql"), "-XAtq", "-h", str(sock), "-p", str(port),
                   "-U", "supabase_admin", "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-c"]
            def check(sql):
                return subprocess.check_output(cmd + [sql], text=True, stderr=subprocess.DEVNULL,
                                               env=child_env()).strip()
            if check(beta_catalog_check()) != "t":
                raise RuntimeError("Beta extension, relation or event trigger mismatch")
            integrity = Path(__file__).with_name("check_315_source_integrity_readonly.sql").read_text()
            if check(integrity) != "12|0|":
                raise RuntimeError("Restored beta contains unresolved references or billing duplicates")
            comparison = Path(__file__).with_name("check_315_restore_storage_auth.sql").read_text()
            verify_beta_storage_auth(check(comparison))
            print("PASS BETA_DB_INTEGRITY STORAGE_METADATA AUTH_REFERENCES")
        vault_rows = subprocess.check_output(
            [str(PG_BIN / "psql"), "-XAtq", "-h", str(sock), "-p", str(port), "-U", "supabase_admin",
             "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-c",
             "select count(*) from vault.secrets"],
            text=True, stderr=subprocess.DEVNULL, env=child_env()).strip()
        check_vault_count(project, vault_rows)
        print("Isolated PostgreSQL 17 restore: PASS")
        print(f"table_count={values[0]} role_count={values[1]} auth_user_count={values[2]} "
              f"storage_object_count={values[3]} extension_count={values[4]} database_bytes={values[5]}")
        print(f"vault_secret_row_count={vault_rows}")
        if expected_synthetic_vault_secret is not None:
            literal = expected_synthetic_vault_secret.replace("'", "''")
            vault_count = subprocess.check_output(
                [str(PG_BIN / "psql"), "-XAtq", "-h", str(sock), "-p", str(port), "-U", "supabase_admin",
                 "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-c",
                 "select count(*) from vault.decrypted_secrets where decrypted_secret='" + literal + "'"],
                text=True, stderr=subprocess.DEVNULL, env=child_env()).strip()
            if vault_count != "1":
                raise RuntimeError("Synthetic Vault decrypt/restore verification failed")
            print("synthetic_vault_decryption=PASS")
        elif vault_rows == "0":
            print("vault_status=EMPTY_NO_SECRET_ROWS (no root key needed for database contents)")
        else:
            print("vault_decryption=NOT_CHECKED (production root key was not loaded)")
    finally:
        if pg_started:
            subprocess.run([PG_CTL, "-D", str(data), "-m", "immediate", "-w", "stop"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        shutil.rmtree(root, ignore_errors=True)


def vault_archive_count(archive, passfd):
    """Count COPY records only. Never execute SQL or expose dump data in errors."""
    with tempfile.TemporaryDirectory(prefix="sakura-vault-", dir="/dev/shm") as home:
        dump = Path(home) / "db.dump"
        decrypt_archive_to_tmpfs(archive, passfd, dump)
        command = [str(PG_BIN / "pg_restore"), "--data-only", "--schema=vault",
                   "--table=secrets", "--file=-", str(dump)]
        count, state = 0, "before"
        with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              env=child_env()) as process:
            for line in process.stdout:
                if state == "copy":
                    if line == b"\\.\n":
                        state = "after"
                    else:
                        count += 1
                elif line.startswith(b"COPY "):
                    if state != "before" or not re.fullmatch(
                            rb"COPY vault\.secrets \([^)]+\) FROM stdin;\n", line):
                        state = "invalid"
                    else:
                        state = "copy"
                elif line.startswith(b"INSERT "):
                    state = "invalid"
            if process.wait() or state != "after":
                raise RuntimeError("Vault COPY missing, ambiguous or incomplete; count unknown")
        return count


def prepare_runtime():
    for tool in TOOLS:
        if shutil.which(tool) is None:
            raise RuntimeError(f"Required local tool is missing: {tool}")
    bindir = discover_supabase_pg17()
    validate_runtime_dependencies(bindir)
    global PG_BIN
    PG_BIN = bindir
    for tool in ("initdb", "pg_ctl"):
        if not (bindir / tool).is_file():
            raise RuntimeError(f"PostgreSQL 17 server tool is missing: {tool}")
    if "17.12" not in subprocess.check_output([str(bindir / "pg_restore"), "--version"], text=True) or \
            "17." not in subprocess.check_output([str(bindir / "postgres"), "--version"], text=True):
        raise RuntimeError("Matching Supabase PostgreSQL 17.12 pg_restore is required")
    global INITDB, PG_CTL
    INITDB, PG_CTL = str(bindir / "initdb"), str(bindir / "pg_ctl")


def main(argv=None):
    import argparse
    import warnings
    warnings.simplefilter("error", getpass.GetPassWarning)
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("roles", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--vault-only", action="store_true")
    args = parser.parse_args(argv)
    prepare_runtime()
    archive = args.archive.resolve(strict=True)
    roles = args.roles.resolve(strict=True)
    manifest = args.manifest.resolve(strict=True)
    project = archive_origin(archive, roles, manifest)
    verify_manifest(archive, manifest)
    verify_manifest(roles, manifest)
    require_isolation()
    phrase = getpass.getpass("Backup encryption passphrase (hidden): ")
    if not phrase or any(c in phrase for c in ("\n", "\r", "\0")):
        parser.error("Invalid passphrase input")
    fd = secret_fd(phrase)
    phrase = None
    try:
        if args.vault_only:
            rows = vault_archive_count(archive, fd)
            print(f"vault_secret_row_count={rows}")
            if rows:
                raise SystemExit("vault_status=NOT_CHECKED (key verification required)")
            print("vault_status=EMPTY_NO_SECRET_ROWS")
        else:
            restore(archive, roles, fd, project=project)
    finally:
        os.close(fd)


if __name__ == "__main__":
    main()
