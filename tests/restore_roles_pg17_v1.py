"""Synthetic PG17 role/global and database restore regression for the owner restore tool."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import restore_production_owner_v1 as restore_tool


BIN = restore_tool.discover_supabase_pg17()
restore_tool.validate_runtime_dependencies(BIN)
restore_tool.PG_BIN = BIN
restore_tool.INITDB = str(BIN / "initdb")
restore_tool.PG_CTL = str(BIN / "pg_ctl")
PASS = "synthetic-only-passphrase"


def run(args, **kw):
    env = restore_tool.child_env()
    env["PATH"] = str(BIN) + os.pathsep + env.get("PATH", "")
    kw.setdefault("env", env)
    return subprocess.run(args, check=True, **kw)


def sql(sock, port, statement, db="postgres", user="supabase_admin"):
    return subprocess.check_output([
        "psql", "-XAtq", "-h", str(sock), "-p", str(port), "-U", user,
        "-d", db, "-v", "ON_ERROR_STOP=1", "-c", statement,
    ], text=True, env=run_env()).strip()


def run_env():
    env = restore_tool.child_env()
    env["PATH"] = str(BIN) + os.pathsep + env.get("PATH", "")
    return env


def encrypt(source, destination, home, passfd):
    os.lseek(passfd, 0, os.SEEK_SET)
    with destination.open("wb") as out:
        run(["gpg", "--no-options", "--homedir", str(home), "--batch", "--pinentry-mode",
             "loopback", "--passphrase-fd", str(passfd), "--symmetric", "--cipher-algo",
             "AES256", "--output", "-", str(source)], stdout=out, pass_fds=(passfd,),
            stderr=subprocess.DEVNULL)
    destination.chmod(0o600)


def main():
    root = Path(tempfile.mkdtemp(prefix="sakura-role-regression-", dir="/dev/shm"))
    os.chmod(root, 0o700)
    synthetic_key = __import__("secrets").token_hex(32)
    getkey = root / "synthetic-getkey"
    getkey.write_text(f"#!/bin/sh\nprintf '%s\\n' '{synthetic_key}'\n", encoding="ascii")
    os.chmod(getkey, 0o700)
    vault_fixture_secret = "synthetic-vault-secret-only"
    passfd = restore_tool.secret_fd(PASS)
    source_started = False
    try:
        source, sock = root / "source", root / "sock"
        sock.mkdir(mode=0o700)
        run([str(BIN / "initdb"), "-D", str(source), "-U", "supabase_admin", "--no-locale",
             "--encoding=UTF8", "--auth-local=trust", "--auth-host=reject"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        restore_tool.configure_supautils(source, BIN)
        preload = ", ".join(restore_tool.REQUIRED_PRELOAD)
        source_options = f"-c listen_addresses='' -p 55438 -k {sock} -c shared_preload_libraries='{preload}' " \
                         f"-c session_preload_libraries=supautils " \
                         f"-c cron.database_name=postgres -c cron.launch_active_jobs=off -c pg_net.database_name=template1 " \
                         f"-c pgsodium.getkey_script={getkey} -c vault.getkey_script={getkey}"
        run([str(BIN / "pg_ctl"), "-D", str(source), "-o", source_options,
             "-l", os.devnull, "-w", "start"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        source_started = True
        run(["psql", "-Xq", "-h", str(sock), "-p", "55438", "-U", "supabase_admin",
             "-d", "postgres", "-v", "ON_ERROR_STOP=1"], input="""
CREATE ROLE postgres LOGIN CREATEROLE CREATEDB;
CREATE ROLE fixture_owner NOLOGIN;
CREATE ROLE fixture_reader NOLOGIN;
CREATE ROLE fixture_target NOLOGIN;
CREATE ROLE fixture_member NOLOGIN;
CREATE ROLE fixture_altered NOLOGIN;
CREATE ROLE supabase_privileged_role NOLOGIN;
ALTER ROLE fixture_altered LOGIN CREATEDB;
ALTER ROLE fixture_altered SET search_path TO public;
GRANT supabase_privileged_role TO postgres;
GRANT fixture_target TO postgres WITH ADMIN OPTION;
GRANT fixture_target TO fixture_member GRANTED BY postgres;
ALTER DATABASE postgres OWNER TO postgres;
CREATE SCHEMA extensions;
CREATE SCHEMA vault;
CREATE EXTENSION pg_cron WITH SCHEMA pg_catalog;
CREATE EXTENSION pg_stat_statements WITH SCHEMA extensions;
CREATE EXTENSION pgcrypto WITH SCHEMA extensions;
CREATE EXTENSION supabase_vault WITH SCHEMA vault;
CREATE EXTENSION "uuid-ossp" WITH SCHEMA extensions;
SELECT vault.create_secret('synthetic-vault-secret-only', 'synthetic-fixture-secret', 'fictional test fixture');
CREATE FUNCTION public.synthetic_event_fn() RETURNS event_trigger LANGUAGE plpgsql
AS $$ BEGIN NULL; END; $$;
ALTER FUNCTION public.synthetic_event_fn() OWNER TO postgres;
CREATE FUNCTION public.synthetic_admin_event_fn() RETURNS event_trigger LANGUAGE plpgsql
AS $$ BEGIN NULL; END; $$;
CREATE EVENT TRIGGER synthetic_admin_owned ON ddl_command_end
EXECUTE FUNCTION public.synthetic_admin_event_fn();
""", text=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=restore_tool.child_env())
        run(["psql", "-Xq", "-h", str(sock), "-p", "55438", "-U", "postgres",
             "-d", "postgres", "-v", "ON_ERROR_STOP=1"], input="""
CREATE EVENT TRIGGER synthetic_postgres_owned ON ddl_command_start
EXECUTE FUNCTION public.synthetic_event_fn();
""", text=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=restore_tool.child_env())
        assert sql(sock, 55438, "show cron.launch_active_jobs") == "off"
        assert sql(sock, 55438, "show pg_net.database_name") == "template1"
        run(["psql", "-Xq", "-h", str(sock), "-p", "55438", "-U", "supabase_admin",
             "-d", "postgres", "-v", "ON_ERROR_STOP=1"], input="""
CREATE SCHEMA auth;
CREATE SCHEMA storage;
CREATE TABLE auth.users(id integer primary key, note text);
CREATE TABLE storage.objects(id integer primary key, name text);
CREATE TABLE public.fixture_data(id integer primary key, note text);
CREATE TABLE public.synthetic_payload(id integer primary key, payload bytea);
ALTER TABLE public.fixture_data OWNER TO fixture_owner;
GRANT SELECT ON public.fixture_data TO fixture_reader;
INSERT INTO auth.users VALUES (1, 'fictional auth fixture');
INSERT INTO storage.objects VALUES (1, 'fictional/object.txt');
INSERT INTO public.fixture_data VALUES (1, 'fictional record');
INSERT INTO public.synthetic_payload
SELECT 1, decode(string_agg(encode(extensions.gen_random_bytes(1024), 'hex'), ''), 'hex')
FROM generate_series(1, 8192);
""", text=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=restore_tool.child_env())

        dump, roles_sql = root / "fixture.dump", root / "roles.sql"
        run([str(BIN / "pg_dump"), "-Fc", "-h", str(sock), "-p", "55438", "-U",
             "supabase_admin", "-d", "postgres", "-f", str(dump)])
        with roles_sql.open("wb") as f:
            run([str(BIN / "pg_dumpall"), "-h", str(sock), "-p", "55438", "-U",
                 "supabase_admin", "--roles-only", "--no-role-passwords"], stdout=f)
        roles_text = roles_sql.read_text()
        assert "GRANTED BY postgres" in roles_text
        assert "WITH ADMIN OPTION" in roles_text
        assert "CREATE ROLE supabase_admin;" in roles_text
        assert "ALTER ROLE fixture_altered" in roles_text
        bootstrap_alter = next((line for line in roles_text.splitlines()
                                if line.startswith("ALTER ROLE supabase_admin ")), "")
        assert bootstrap_alter

        gpg_home = root / "gpg"
        gpg_home.mkdir(mode=0o700)
        enc_dump, enc_roles = root / "fixture.dump.gpg", root / "roles.sql.gpg"
        encrypt(dump, enc_dump, gpg_home, passfd)
        encrypt(roles_sql, enc_roles, gpg_home, passfd)
        sql(sock, 55438, "delete from vault.secrets")
        for table in ("vault.secrets", "pg_catalog.pg_class"):
            subset = root / "subset.dump"
            run([str(BIN / "pg_dump"), "-Fc", "-h", str(sock), "-p", "55438",
                 "-U", "supabase_admin", "-d", "postgres", "-t", table, "-f", str(subset)])
            encrypted = root / "subset.gpg"
            encrypt(subset, encrypted, gpg_home, passfd)
            if table == "vault.secrets":
                assert restore_tool.vault_archive_count(encrypted, passfd) == 0
            else:
                try:
                    restore_tool.vault_archive_count(encrypted, passfd)
                except RuntimeError as exc:
                    assert "Vault COPY missing" in str(exc)
                else:
                    raise AssertionError("Missing Vault table treated as empty")
            encrypted.unlink()

        target, target_sock = root / "target", root / "target-sock"
        target_sock.mkdir(mode=0o700)
        run([str(BIN / "initdb"), "-D", str(target), "-U", "supabase_admin", "--no-locale",
             "--encoding=UTF8", "--auth-local=trust", "--auth-host=reject"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        restore_tool.configure_supautils(target, BIN)
        target_options = f"-c listen_addresses='' -p 55439 -k {target_sock} -c shared_preload_libraries='{preload}' " \
                         f"-c session_preload_libraries=supautils " \
                         f"-c cron.database_name=postgres -c cron.launch_active_jobs=off -c pg_net.database_name=template1 " \
                         f"-c pgsodium.getkey_script={getkey} -c vault.getkey_script={getkey}"
        run([str(BIN / "pg_ctl"), "-D", str(target), "-o", target_options,
             "-l", os.devnull, "-w", "start"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            restore_tool.restore_stream(enc_roles, passfd,
                [str(BIN / "psql"), "-Xq", "-h", str(target_sock), "-p", "55439", "-U", "supabase_admin",
                 "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-v", "VERBOSITY=verbose"],
                "synthetic role archive", bootstrap_role="supabase_admin")
            run([str(BIN / "psql"), "-Xq", "-h", str(target_sock), "-p", "55439",
                 "-U", "supabase_admin", "-d", "postgres", "-v", "ON_ERROR_STOP=1",
                 "-c", "ALTER DATABASE postgres OWNER TO postgres"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            restore_tool.restore_database_archive(enc_dump, passfd, target_sock, 55439)
            assert sql(target_sock, 55439, "select count(*) from pg_extension") == "6"
            assert sql(target_sock, 55439,
                "select pg_get_userbyid(datdba) from pg_database where datname='postgres'") == "postgres"
            assert sql(target_sock, 55439,
                "select string_agg(extname||':'||extversion,',' order by extname) from pg_extension") == \
                "pg_cron:1.6.4,pg_stat_statements:1.11,pgcrypto:1.3,plpgsql:1.0,supabase_vault:0.3.2,uuid-ossp:1.1"
            assert sql(target_sock, 55439,
                "select string_agg(evtname||':'||rolname,',' order by evtname) from pg_event_trigger e "
                "join pg_roles r on r.oid=e.evtowner where evtname like 'synthetic_%'") == \
                "synthetic_admin_owned:supabase_admin,synthetic_postgres_owned:postgres"
            assert sql(target_sock, 55439,
                "select string_agg(e.evtname||':'||tr.rolname||':'||fn.rolname||':'||e.evtenabled::text,',' "
                "order by e.evtname) from pg_event_trigger e "
                "join pg_roles tr on tr.oid=e.evtowner join pg_proc p on p.oid=e.evtfoid "
                "join pg_roles fn on fn.oid=p.proowner where e.evtname like 'synthetic_%'") == \
                "synthetic_admin_owned:supabase_admin:supabase_admin:O,synthetic_postgres_owned:postgres:postgres:O"
            assert sql(target_sock, 55439,
                "select rolsuper||':'||rolcreaterole||':'||rolcreatedb||':'||rolcanlogin "
                "from pg_roles where rolname='postgres'") == "false:true:true:true"
            assert sql(target_sock, 55439,
                "select rolcreatedb||':'||rolcanlogin from pg_roles where rolname='fixture_altered'") == "true:true"
            assert sql(target_sock, 55439,
                "select unnest(setconfig) from pg_db_role_setting s join pg_roles r on r.oid=s.setrole "
                "where r.rolname='fixture_altered' and s.setdatabase=0") == "search_path=public"
            assert sql(target_sock, 55439,
                "select m.admin_option||':'||g.rolname from pg_auth_members m "
                "join pg_roles r on r.oid=m.roleid join pg_roles u on u.oid=m.member "
                "join pg_roles g on g.oid=m.grantor where r.rolname='fixture_target' "
                "and u.rolname='postgres'") == "true:supabase_admin"
            assert sql(target_sock, 55439,
                "select m.admin_option||':'||g.rolname from pg_auth_members m "
                "join pg_roles r on r.oid=m.roleid join pg_roles u on u.oid=m.member "
                "join pg_roles g on g.oid=m.grantor where r.rolname='fixture_target' "
                "and u.rolname='fixture_member'") == "false:postgres"
            assert sql(target_sock, 55439,
                "select m.admin_option||':'||m.set_option||':'||m.inherit_option||':'||g.rolname "
                "from pg_auth_members m join pg_roles r on r.oid=m.roleid "
                "join pg_roles u on u.oid=m.member join pg_roles g on g.oid=m.grantor "
                "where r.rolname='supabase_privileged_role' and u.rolname='postgres'") == \
                "false:true:true:supabase_admin"
            assert sql(target_sock, 55439,
                "select pg_get_userbyid(datdba)||':'||has_database_privilege('postgres','postgres','CONNECT')||':'||"
                "has_database_privilege('postgres','postgres','CREATE') from pg_database where datname='postgres'") == \
                "postgres:true:true"
            assert sql(target_sock, 55439,
                "select r.rolname||':'||has_table_privilege('fixture_reader', 'public.fixture_data', 'SELECT') "
                "from pg_class c join pg_roles r on r.oid=c.relowner "
                "where c.oid='public.fixture_data'::regclass") == "fixture_owner:true"
            assert sql(target_sock, 55439, "select count(*) from auth.users") == "1"
            assert sql(target_sock, 55439, "select count(*) from storage.objects") == "1"
            assert sql(target_sock, 55439,
                "select count(*) from vault.decrypted_secrets "
                "where decrypted_secret='synthetic-vault-secret-only'") == "1"
            sql(target_sock, 55439, "CREATE ROLE fixture_runner CREATEROLE LOGIN")
            failing_sql = root / "synthetic-failing-roles.sql"
            failing_sql.write_text("CREATE ROLE fixture_new;\nALTER ROLE fixture_altered CREATEDB;\n")
            failing_archive = root / "synthetic-failing-roles.sql.gpg"
            encrypt(failing_sql, failing_archive, gpg_home, passfd)
            try:
                restore_tool.restore_stream(failing_archive, passfd,
                    [str(BIN / "psql"), "-Xq", "-h", str(target_sock), "-p", "55439", "-U", "fixture_runner",
                     "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-v", "VERBOSITY=verbose", "-e"],
                    "synthetic failing role archive", bootstrap_role="supabase_admin")
                raise AssertionError("synthetic permission denial was not detected")
            except RuntimeError as exc:
                message = str(exc)
                assert "SQLSTATE=42501" in message
                assert "last_role_statement=ALTER ROLE target=non-bootstrap" in message
        finally:
            run([str(BIN / "pg_ctl"), "-D", str(target), "-m", "immediate", "-w", "stop"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        restore_tool.INITDB, restore_tool.PG_CTL = str(BIN / "initdb"), str(BIN / "pg_ctl")
        assert restore_tool.vault_archive_count(enc_dump, passfd) == 1
        print("PASS Vault-only archive count")
        restore_tool.restore(enc_dump, enc_roles, passfd,
                             synthetic_root_key=synthetic_key,
                             expected_synthetic_vault_secret=vault_fixture_secret)
        bad_plain = root / "synthetic-invalid-pg-archive"
        bad_plain.write_bytes(os.urandom(8 * 1024 * 1024))
        bad_encrypted = root / "synthetic-invalid-pg-archive.gpg"
        encrypt(bad_plain, bad_encrypted, gpg_home, passfd)
        try:
            restore_tool.restore_stream(bad_encrypted, passfd, [str(BIN / "pg_restore"), "--list", "-"],
                                        "synthetic invalid archive")
            raise AssertionError("invalid synthetic pg_restore archive was accepted")
        except RuntimeError as exc:
            message = str(exc)
            assert "consumer exit=1" in message
            assert "GPG exit=2: downstream pipe closed (secondary to consumer failure)" in message
        system_bin = Path(subprocess.check_output(["pg_config", "--bindir"], text=True).strip())
        legacy_data, legacy_sock = root / "legacy-target", root / "legacy-sock"
        legacy_sock.mkdir(mode=0o700)
        run([str(system_bin / "initdb"), "-D", str(legacy_data), "-U", "supabase_admin", "--no-locale",
             "--encoding=UTF8", "--auth-local=trust", "--auth-host=reject"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        run([str(system_bin / "pg_ctl"), "-D", str(legacy_data), "-o",
             f"-c listen_addresses='' -p 55440 -k {legacy_sock}", "-l", os.devnull, "-w", "start"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            try:
                restore_tool.restore_stream(enc_dump, passfd,
                    [str(system_bin / "pg_restore"), "--exit-on-error", "-h", str(legacy_sock),
                     "-p", "55440", "-U", "supabase_admin", "-d", "postgres"],
                    "synthetic archive on incomplete local PG17")
                raise AssertionError("incomplete local PG17 runtime unexpectedly accepted Supabase extensions")
            except RuntimeError as exc:
                message = str(exc)
                assert "extension" in message and "not available" in message
                assert "pg_restore_command=CREATE" in message
                if "GPG exit=2" in message:
                    assert "downstream pipe closed (secondary to consumer failure)" in message
        finally:
            run([str(system_bin / "pg_ctl"), "-D", str(legacy_data), "-m", "immediate", "-w", "stop"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("PASS PG17 synthetic role create/alter/grant order, explicit GRANTED BY, ownership, ACL, auth/storage fixtures")
        print("PASS pg_restore consumer failure is reported first; GPG broken-pipe exit is classified as secondary")
        print("PASS Supabase 17.12 extension archive restores; generic PG17 reproduces extension-unavailable CREATE failure")
    finally:
        os.close(passfd)
        if source_started:
            subprocess.run([str(BIN / "pg_ctl"), "-D", str(root / "source"), "-m", "immediate",
                            "-w", "stop"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           check=False, env=restore_tool.child_env())
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    main()
