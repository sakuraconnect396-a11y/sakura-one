"""Owner workstation only. Read-only logical export, never restore or apply SQL."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tempfile

REF = "ueyiqauadzsghsvwchhj"
DIRECT = f"db.{REF}.supabase.co"


def connection(host, cert):
    if host == DIRECT:
        user = "postgres"
    elif re.fullmatch(r"aws-[0-9]+-[a-z0-9-]+\.pooler\.supabase\.com", host):
        user = "postgres." + REF
    else:
        raise ValueError("Use the beta direct or session pooler hostname only")
    return dict(PGHOST=host, PGPORT="5432", PGUSER=user, PGDATABASE="postgres",
                PGSSLMODE="verify-full", PGSSLROOTCERT=cert, PGCONNECT_TIMEOUT="15")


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
    lines = []
    for file in (db, roles):
        if not file.stat().st_size:
            raise RuntimeError("Incomplete export")
        with file.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        lines.append(f"{digest}  {file.name}\n")
    (out/"SHA256SUMS").write_text("".join(lines))
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private_directory", type=Path)
    parser.add_argument("--host", default=DIRECT)
    parser.add_argument("--ca", required=True)
    args = parser.parse_args()
    os.umask(0o077)
    root = args.private_directory.resolve(strict=True)
    if not root.is_dir() or any((p/".git").exists() for p in [root,*root.parents]):
        parser.error("Choose private storage outside Git")
    env = {k:os.environ[k] for k in ("PATH","HOME") if k in os.environ}
    env.update(connection(args.host,args.ca))
    env["PGOPTIONS"] = "-c default_transaction_read_only=on"
    try:
        export(root,env)
    except subprocess.CalledProcessError as error:
        raise SystemExit(f"Export stopped at {error.cmd[0]}. Keep partial files private. Do not apply SQL.")
    print("Database export only. Storage, Auth settings and isolated restore still required.")
