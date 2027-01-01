"""Fresh socket-only PG17 instances. No external inputs or connections."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import backup_beta_owner_v1 as backup
import backup_production_owner_v1 as encrypted_backup


class Backup(unittest.TestCase):
    def test_target(self):
        self.assertEqual(backup.connection(backup.DIRECT,"ca")["PGUSER"],"postgres")
        production=backup.connection("db."+backup.PROJECTS["production"]+".supabase.co","ca","production")
        self.assertEqual(production["PGUSER"],"postgres")
        self.assertEqual(production["PGHOST"],"db."+backup.PROJECTS["production"]+".supabase.co")
        pool = backup.connection("aws-0-ap-northeast-1.pooler.supabase.com","ca")
        self.assertEqual(pool["PGUSER"],"postgres."+backup.REF)
        production_pool=backup.connection("aws-0-ap-northeast-1.pooler.supabase.com","ca","production")
        self.assertEqual(production_pool["PGUSER"],"postgres."+backup.PROJECTS["production"])
        with self.assertRaises(ValueError):
            backup.connection(backup.DIRECT,"ca","production")
        with self.assertRaises(ValueError):
            backup.connection(backup.DIRECT,"ca","unknown")
        for bad in ("localhost", "db.other.supabase.co", backup.DIRECT+".invalid", "host:6543"):
            with self.assertRaises(ValueError):
                backup.connection(bad,"ca")

    def test_fresh_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(PATH=os.environ["PATH"],PGHOST=tmp,PGUSER="postgres",PGPORT="55476")
            def run(*cmd):
                return subprocess.check_output(cmd,env=env,text=True)
            for name in ("source","target"):
                data = Path(tmp)/name
                run("initdb","-D",data,"--no-locale","-U","postgres","-A","trust")
                ctl = ("pg_ctl","-D",data,"-w")
                run(*ctl,"-l",data/"log","-o",f"-k {tmp} -h '' -p 55476","start")
                try:
                    if name=="source":
                        run("psql","-X","-c","create table example(id int primary key);insert into example values(42)")
                        with self.assertRaises(RuntimeError):
                            backup.export(tmp,env)
                        folder=backup.export(tmp,dict(env,PGOPTIONS="-c default_transaction_read_only=on"))
                        self.assertEqual(len((folder/"SHA256SUMS").read_text().splitlines()),2)
                        self.assertEqual(folder.stat().st_mode & 0o077,0)
                        with tempfile.TemporaryDirectory(dir="/dev/shm") as home_name:
                            home=Path(home_name)
                            os.chmod(home,0o700)
                            passfd=encrypted_backup.secret_fd("synthetic archive fixture passphrase")
                            sealed=Path(tmp)/"synthetic-database.dump.gpg"
                            try:
                                encrypted_backup.encrypted_stream(
                                    ["cat",folder/"database.dump"],dict(PATH=os.environ["PATH"]),
                                    sealed,passfd,home)
                                encrypted_backup.verify_database_archive(sealed,passfd,home)
                            finally:
                                subprocess.run(["gpgconf","--homedir",str(home),"--kill","gpg-agent"],
                                               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=False)
                                os.close(passfd)
                    else:
                        run("pg_restore","-e","-1","-d","postgres",folder/"database.dump")
                        self.assertEqual(run("psql","-XAt","-c","select id from example").strip(),"42")
                finally:
                    run(*ctl,"-m","fast","stop")


if __name__ == "__main__":
    unittest.main()
