"""Owner-run, read-only production or beta export; PostgreSQL output is GPG-encrypted as a stream."""
import argparse
from contextlib import ExitStack
import getpass
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import warnings
import re
from datetime import datetime, timezone

import backup_beta_owner_v1 as owner


def prompt_archive_passphrase():
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        secret = getpass.getpass("New backup encryption passphrase (hidden): ")
    if len(secret) < 20 or any(c in secret for c in ("\n", "\r", "\0")):
        raise ValueError("Use at least 20 characters; keep it private and store it safely")
    return secret


def secret_fd(secret):
    if not hasattr(os, "memfd_create") or not Path("/proc/self/fd").is_dir():
        raise RuntimeError("Linux memfd and procfs are required")
    fd = os.memfd_create("sakura-gpg-passphrase")
    os.fchmod(fd, 0o600)
    os.write(fd, secret.encode("utf-8") + b"\n")
    os.lseek(fd, 0, os.SEEK_SET)
    return fd


def gpg_command(fd, home, *args):
    return ["gpg", "--no-options", "--homedir", str(home), "--batch", "--no-tty",
            "--pinentry-mode", "loopback", "--passphrase-fd", str(fd), *args]


def stream_to_consumer_and_drain(source, consumer, chunk_size=1024 * 1024):
    """Feed a consumer until it closes early, then drain without saving plaintext."""
    while True:
        chunk = source.read(chunk_size)
        if not chunk:
            break
        if consumer is None:
            continue
        offset = 0
        while offset < len(chunk):
            try:
                written = consumer.write(chunk[offset:])
            except BrokenPipeError:
                try:
                    consumer.close()
                except BrokenPipeError:
                    pass
                consumer = None
                break
            if not written:
                raise RuntimeError("Restore-list consumer stopped accepting input")
            offset += written
    if consumer is not None:
        try:
            consumer.close()
        except BrokenPipeError:
            pass


def encrypted_stream(source_args, env, output, passfd, home, pass_fds=()):
    os.lseek(passfd, 0, os.SEEK_SET)
    pg = subprocess.Popen(source_args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          env=env, pass_fds=pass_fds)
    created = False
    try:
        with output.open("xb") as target:
            created = True
            gpg = subprocess.Popen(
                gpg_command(passfd, home, "--output", "-", "--symmetric", "--cipher-algo", "AES256",
                            "--s2k-digest-algo", "SHA512"),
                stdin=pg.stdout, stdout=target, stderr=subprocess.DEVNULL,
                env={"PATH": os.environ["PATH"]}, pass_fds=(passfd,))
            pg.stdout.close()
            try:
                gpg_status = gpg.wait()
            finally:
                if gpg.poll() is None:
                    gpg.kill()
                    gpg.wait()
            pg_status = pg.wait()
            target.flush()
            os.fsync(target.fileno())
        if pg_status != 0 or gpg_status != 0 or not output.stat().st_size:
            raise RuntimeError("Export or encryption failed; no archive accepted")
    except Exception:
        if pg.poll() is None:
            pg.kill()
        pg.wait()
        if created:
            output.unlink(missing_ok=True)
        raise


def verify_database_archive(path, passfd, home):
    os.lseek(passfd, 0, os.SEEK_SET)
    gpg = subprocess.Popen(gpg_command(passfd, home, "--decrypt", str(path)),
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           env={"PATH": os.environ["PATH"]}, pass_fds=(passfd,))
    restore_list = subprocess.Popen(["pg_restore", "--list"], stdin=subprocess.PIPE,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                    env={"PATH": os.environ["PATH"]}, bufsize=0)
    try:
        stream_to_consumer_and_drain(gpg.stdout, restore_list.stdin)
        gpg.stdout.close()
        restore_status = restore_list.wait()
        gpg_status = gpg.wait()
        if restore_status != 0 or gpg_status != 0:
            raise RuntimeError(f"Encrypted database archive failed restore-list verification (GPG {gpg_status}, pg_restore {restore_status})")
    finally:
        if gpg.stdout and not gpg.stdout.closed:
            gpg.stdout.close()
        for proc in (restore_list, gpg):
            if proc.poll() is None:
                proc.kill()
                proc.wait()


def verify_roles_archive(path, passfd, home):
    os.lseek(passfd, 0, os.SEEK_SET)
    with open(os.devnull, "wb") as sink:
        proc = subprocess.run(gpg_command(passfd, home, "--decrypt", str(path)),
                              stdout=sink, stderr=subprocess.DEVNULL,
                              env={"PATH": os.environ["PATH"]}, pass_fds=(passfd,))
    if proc.returncode != 0:
        raise RuntimeError("Encrypted roles archive authentication failed")


def encrypt_database(env, output, passfd, home):
    encrypted_stream(["pg_dump", "-w", "-Fc", "--lock-wait-timeout=5s", "postgres"],
                     env, output, passfd, home, (int(env["PGPASSFILE"].rsplit("/", 1)[1]),))
    try:
        verify_database_archive(output, passfd, home)
    except Exception:
        output.unlink(missing_ok=True)
        raise


def encrypt_roles(env, output, passfd, home):
    encrypted_stream(["pg_dumpall", "-w", "--roles-only", "--no-role-passwords"],
                     env, output, passfd, home, (int(env["PGPASSFILE"].rsplit("/", 1)[1]),))
    try:
        verify_roles_archive(output, passfd, home)
    except Exception:
        output.unlink(missing_ok=True)
        raise


def checksum(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def production_session_connection(host, cert):
    return project_session_connection(host, cert, "production")


def project_session_connection(host, cert, project):
    env = owner.connection(host, cert, project)
    expected_user = "postgres." + owner.PROJECTS[project]
    if env["PGUSER"] != expected_user or env["PGPORT"] != "5432" or not re.fullmatch(
            r"aws-[0-9]+-[a-z0-9-]+\.pooler\.supabase\.com", host):
        raise ValueError("Encrypted backup requires the exact shared Session Pooler host on port 5432")
    return env


def archive_paths(root, project, stamp):
    if project not in owner.PROJECTS or not re.fullmatch(r"[0-9]{8}T[0-9]{6}Z", stamp):
        raise ValueError("Invalid archive origin or time")
    return tuple(root / f"sakura-{project}-{stamp}-{suffix}" for suffix in
                 ("database.dump.gpg", "roles.sql.gpg", "SHA256SUMS"))


class BackupHold(RuntimeError):
    """Only fixed, non-sensitive messages may be displayed to the owner."""


def validate_source_state(state):
    values = state.strip().split("|")
    if len(values) != 4:
        raise BackupHold("PREFLIGHT_FORMAT: DBの接続確認結果を判定できません。")
    major, read_only, database, backend_tls = values
    if backend_tls == "f":
        raise BackupHold("BACKEND_TLS_REQUIRED (backend_tls='f'): DB認証成功。PoolerからDBへの通信が未暗号化のため取得前に停止しました。")
    if backend_tls != "t":
        raise BackupHold("BACKEND_TLS_UNKNOWN: DB認証成功。DB側のTLSを確認できません。")
    if read_only != "on":
        raise BackupHold("READ_ONLY_REQUIRED: read_only='off' または不明。取得を停止しました。")
    if major != "17" or database != "postgres":
        raise BackupHold("SOURCE_MISMATCH: DBの種類またはバージョンが一致しません。")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", choices=tuple(owner.PROJECTS), default="production",
                        help="Explicitly select beta for a separate encrypted beta archive")
    parser.add_argument("--output", type=Path, required=True, help="owner-only directory outside Git")
    parser.add_argument("--ca", type=Path, required=True, help="Supabase root CA certificate")
    parser.add_argument("--host", required=True,
                        help="Exact shared Session Pooler hostname from the project's Connect dialog; port 5432")
    parser.add_argument("--rehearse", action="store_true",
                        help="Immediately verify in a disposable PG17 cluster without re-entering the passphrase")
    args = parser.parse_args(argv)
    os.umask(0o077)
    root = args.output.resolve(strict=True)
    if not root.is_dir() or root.is_symlink() or root.stat().st_uid != os.getuid() or root.stat().st_mode & 0o077:
        parser.error("Output directory must be canonical, owner-only, and outside Git")
    if any((p / ".git").exists() for p in (root, *root.parents)):
        parser.error("Keep backups outside Git")
    ca = args.ca.resolve(strict=True)
    if not ca.is_file() or ca.is_symlink():
        parser.error("CA certificate file not found or unsafe")
    if subprocess.check_output(["findmnt", "-n", "-o", "FSTYPE", "-T", "/dev/shm"], text=True).strip() != "tmpfs":
        parser.error("Private GPG state requires tmpfs")
    for tool in ("psql", "pg_dump", "pg_dumpall", "pg_restore", "gpg"):
        version = subprocess.check_output([tool, "--version"], text=True)
        if tool.startswith("pg_") and "PostgreSQL) 17." not in version:
            parser.error("PostgreSQL 17 client tools required")
    try:
        env = project_session_connection(args.host, str(ca), args.project)
    except ValueError as error:
        parser.error(str(error))
    env["PATH"] = os.environ["PATH"]
    env["PGOPTIONS"] = "-c default_transaction_read_only=on"
    print(f"Target ({args.project}): {env['PGHOST']}:{env['PGPORT']} as {env['PGUSER']} (TLS verify-full, read-only)", flush=True)
    run_backup(args, root, env)


def run_backup(args, root, env):
    import restore_production_owner_v1 as drill
    if args.rehearse:
        drill.prepare_runtime()
        drill.require_isolation()
    with ExitStack() as cleanup:
        with owner.prompt_credentials(env, args.project) as db_env:
            preflight(db_env, args, drill)
            print("DB認証と両区間のTLSを確認しました。", flush=True)
            fd = secret_fd(prompt_archive_passphrase())
            cleanup.callback(os.close, fd)
            paths = write_archives(args, root, db_env, fd)
        if args.rehearse:
            db, roles, manifest = paths
            drill.require_isolation()
            project = drill.archive_origin(db, roles, manifest)
            if project != args.project:
                raise RuntimeError("Source mismatch")
            drill.verify_manifest(db, manifest)
            drill.verify_manifest(roles, manifest)
            drill.restore(db, roles, fd, project=project)


def preflight(db_env, args, drill):
    for tool in ("psql", "pg_dump", "pg_dumpall", "pg_restore"):
        version = subprocess.check_output([tool, "--version"], text=True, env=db_env)
        if "PostgreSQL) 17." not in version:
            raise BackupHold("PG_CLIENT: PostgreSQL 17のクライアントが必要です。")
    result = subprocess.run(
        ["psql", "-XAtq", "-w", "-v", "ON_ERROR_STOP=1", "-c",
         "BEGIN READ ONLY; "
         "select current_setting('server_version_num')::int/10000, "
         "current_setting('transaction_read_only'), current_database(), "
         "(select ssl from pg_stat_ssl where pid=pg_backend_pid()); "
         "ROLLBACK"],
        text=True, capture_output=True, env={**db_env, "LC_ALL": "C"})
    if result.returncode:
        diagnostic = result.stderr.lower()
        if "password authentication failed" in diagnostic or "invalid password" in diagnostic:
            raise BackupHold("DB_AUTH_REJECTED: DB認証を拒否されました。接続先と認証情報の組合せを確認してください。")
        if "no password supplied" in diagnostic:
            raise BackupHold("DB_CREDENTIAL_UNAVAILABLE: DBにパスワードを渡せませんでした。")
        raise BackupHold("DB_CONNECT_FAILED: DB接続または接続確認SQLが失敗しました。パスワードの誤りとは断定できません。")
    validate_source_state(result.stdout)
    if args.rehearse and args.project == "beta":
        match = subprocess.check_output(
            ["psql", "-XAtq", "-w", "-v", "ON_ERROR_STOP=1", "-c", drill.beta_catalog_check()],
            text=True, env=db_env)
        if match.strip() != "t":
            raise BackupHold("BETA_CATALOG: β版のDB構成が想定と一致しません。")


def write_archives(args, root, db_env, fd):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    db_file, roles_file, manifest = archive_paths(root, args.project, stamp)
    created = set()
    with tempfile.TemporaryDirectory(prefix="sakura-gpg-", dir="/dev/shm") as home_name:
        home = Path(home_name)
        os.chmod(home, 0o700)
        try:
            encrypt_database(db_env, db_file, fd, home)
            created.add(db_file)
            encrypt_roles(db_env, roles_file, fd, home)
            created.add(roles_file)
            lines = f"{checksum(db_file)}  {db_file.name}\n{checksum(roles_file)}  {roles_file.name}\n"
            with manifest.open("x", encoding="ascii") as stream:
                created.add(manifest)
                stream.write(lines)
                stream.flush()
                os.fsync(stream.fileno())
        except Exception:
            for path in created:
                path.unlink(missing_ok=True)
            raise
        finally:
            subprocess.run(["gpgconf", "--homedir", str(home), "--kill", "gpg-agent"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    print("Encrypted database and password-free role archives verified.")
    print(f"Files: {db_file.name}, {roles_file.name}, {manifest.name}")
    print("Storage object bodies and Auth/SMTP settings remain separate backup items.")
    return db_file, roles_file, manifest


if __name__ == "__main__":
    main()
