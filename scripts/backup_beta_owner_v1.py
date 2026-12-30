"""Owner workstation only. Read-only logical export, never restore or apply SQL."""
import argparse
import hashlib
import getpass
import warnings
from contextlib import contextmanager
import os
from pathlib import Path
import re
import subprocess
import tempfile

PROJECTS = {"production": "svpuclllwqcyqyvfsrse", "beta": "ueyiqauadzsghsvwchhj"}
REF = PROJECTS["beta"]
DIRECT = f"db.{REF}.supabase.co"


def connection(host, cert, project="beta"):
    if project not in PROJECTS:
        raise ValueError("Choose the production or beta project explicitly")
    ref = PROJECTS[project]
    direct = f"db.{ref}.supabase.co"
    if host == direct:
        user = "postgres"
    elif re.fullmatch(r"aws-[0-9]+-[a-z0-9-]+\.pooler\.supabase\.com", host):
        user = "postgres." + ref
    else:
        raise ValueError("Use this project's direct or session pooler hostname only")
    return dict(PGHOST=host, PGPORT="5432", PGUSER=user, PGDATABASE="postgres",
                PGSSLMODE="verify-full", PGSSLROOTCERT=cert, PGCONNECT_TIMEOUT="15")


@contextmanager
def prompt_credentials(env, project="beta"):
    """Linux owner terminal only. Refuse echo fallback and disk passfiles."""
    if not hasattr(os, "memfd_create") or not Path("/proc/self/fd").is_dir():
        raise RuntimeError("Linux memfd and procfs required")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        secret = getpass.getpass(f"{project} DB password (hidden): ")
    if not secret or any(c in secret for c in ("\n","\r","\0")):
        raise ValueError("Invalid password input")
    escaped = secret.replace("\\","\\\\").replace(":","\\:")
    with os.fdopen(os.memfd_create("pgpass"),"wb") as handle:
        os.fchmod(handle.fileno(),0o600)
        handle.write(f"{env['PGHOST']}:5432:*:{env['PGUSER']}:{escaped}\n".encode())
        handle.flush()
        yield dict(env, PGPASSFILE=f"/proc/{os.getpid()}/fd/{handle.fileno()}")


def export(root, env):
    out = Path(tempfile.mkdtemp(prefix="sakura-private-", dir=root))
    print("Private directory:", out, flush=True)
    def run(*args, capture=False):
        return subprocess.run(args, env=env, check=True, text=True,
                              stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL).stdout
    for tool in ("psql","pg_dump","pg_dumpall","pg_restore"):
        if not re.search(r"PostgreSQL\) 17\.", run(tool, "--version", capture=True)):
            raise RuntimeError("PostgreSQL 17 tools required")
    result = run("psql","-XAtq","-w","-v","ON_ERROR_STOP=1","-c",
                 "select current_setting('server_version_num')::int/10000, "
                 "current_setting('transaction_read_only'), current_database()",
                 capture=True)
    if result.strip() != "17|on|postgres":
        raise RuntimeError("Unexpected source version, transaction mode or database")
    db, roles = out/"database.dump", out/"roles.sql"
    run("pg_dump","-w","-Fc","--lock-wait-timeout=5s","-f",db,"postgres")
    run("pg_restore","--list",db)
    run("pg_dumpall","-w","--roles-only","--no-role-passwords","-f",roles)
    (out/"SHA256SUMS").write_text(checksums(out))
    return out


def checksums(folder):
    lines = []
    for name in ("database.dump", "roles.sql"):
        file = folder/name
        if file.is_symlink() or not file.is_file() or not file.stat().st_size:
            raise RuntimeError("Incomplete or unsafe export")
        with file.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        lines.append(f"{digest}  {name}\n")
    return "".join(lines)


def rehearse(folder):
    # Only called for the archive created during this invocation.
    if (folder/"SHA256SUMS").read_text() != checksums(folder):
        raise RuntimeError("Backup checksum mismatch. Stop; no SQL application.")
    command = Path(__file__).resolve().with_name("rehearse_backup_v1.sh")
    env = {k:os.environ[k] for k in ("PATH","HOME") if k in os.environ}
    subprocess.run(["bash", command, folder/"database.dump"], check=True, env=env)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private_directory", type=Path)
    parser.add_argument("--project", choices=tuple(PROJECTS), default="beta",
                        help="Explicit source project; exports never modify it")
    parser.add_argument("--host", help="Exact direct or session-pooler host from this project Connect dialog")
    parser.add_argument("--ca", required=True)
    parser.add_argument("--prompt", action="store_true", help="Linux hidden input via anonymous memory file")
    parser.add_argument("--rehearse", action="store_true",
                        help="Verify hashes and attempt offline Docker restore after export")
    args = parser.parse_args()
    os.umask(0o077)
    root = args.private_directory.resolve(strict=True)
    if not root.is_dir() or any((p/".git").exists() for p in [root,*root.parents]):
        parser.error("Choose private storage outside Git")
    env = {k:os.environ[k] for k in ("PATH","HOME") if k in os.environ}
    env.update(connection(args.host or f"db.{PROJECTS[args.project]}.supabase.co", args.ca, args.project))
    env["PGOPTIONS"] = "-c default_transaction_read_only=on"
    try:
        if args.prompt:
            with prompt_credentials(env, args.project) as private_env:
                folder = export(root,private_env)
        else:
            folder = export(root,env)
    except subprocess.CalledProcessError as error:
        raise SystemExit(f"Export stopped at {error.cmd[0]}. Keep partial files private. Do not apply SQL.")
    if args.rehearse:
        try:
            rehearse(folder)
        except subprocess.CalledProcessError:
            raise SystemExit("Backup kept. Isolated rehearsal blocked; do not apply SQL.")
        print("Initial DB checks only. Verify accounts, rows, Storage and Auth settings separately.")
    else:
        print("Database export only. Storage, Auth settings and isolated restore still required.")
