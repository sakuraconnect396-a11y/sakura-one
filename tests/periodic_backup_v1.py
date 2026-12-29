"""Only generated fixture keys and disposable Unix-socket PostgreSQL 17."""
import fcntl
import io
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import periodic_backup_v1 as job
from fee_concurrency_v1 import isolated_cluster


def db_env(socket):
    return dict(PATH=os.environ['PATH'],PGUSER='postgres',PGHOST=socket,PGPORT='5432',PGDATABASE='postgres')


class TestBackup(unittest.TestCase):
    def test_fixture(self):
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            root=Path(tmp)
            store=root/'archive'
            vault=root/'test-only'
            ring=root/'public'
            for folder in (store,vault,ring):
                folder.mkdir(mode=0o700)
            def gpg(home,*args,data=None):
                return subprocess.run(['gpg','--no-options','--homedir',str(home),'--batch',*args],
                                      check=True,input=data, capture_output=True).stdout
            try:
                gpg(vault,'--pinentry-mode','loopback','--passphrase','','--quick-generate-key',
                    'synthetic@example.invalid','rsa2048','encr','1d')
                public=gpg(vault,'--export')
                gpg(ring,'--import',data=public)
                fingerprint=next(row.split(':')[9] for row in gpg(ring,'--with-colons','--list-keys').decode().splitlines() if row.startswith('fpr:'))
                def produce(socket):
                    env=db_env(socket)
                    subprocess.run(['psql','-Xq','-c',"create table demo314 as select 'fictional' as marker"],env=env,check=True)
                    env['PGOPTIONS']='-c default_transaction_read_only=on'
                    with self.assertRaises((RuntimeError,BrokenPipeError)):
                        job.periodic(store,env,'0'*40,ring)
                    self.assertEqual(list(store.iterdir()),[])
                    self.assertEqual(job.periodic(store,env,fingerprint,ring),'encrypted export complete')
                isolated_cluster(produce)
                dest,=store.iterdir()
                self.assertEqual({p.name for p in dest.iterdir()},{'backup.tar.gpg','SHA256SUMS'})
                with patch.object(job.owner,'export',side_effect=AssertionError):
                    self.assertEqual(job.periodic(store,{},fingerprint,ring),'already verified')
                encrypted=dest/'backup.tar.gpg'
                raw=gpg(vault,'--decrypt',str(encrypted))
                with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
                    self.assertEqual(tar.getnames(),['database.dump','roles.sql','SHA256SUMS'])
                    for name in tar.getnames():
                        (root/name).write_bytes(tar.extractfile(name).read())
                self.assertEqual(job.owner.checksums(root),(root/'SHA256SUMS').read_text())
                def restore(socket):
                    env=db_env(socket)
                    subprocess.run(['pg_restore','-e','-1','-d','postgres',root/'database.dump'],env=env,check=True)
                    self.assertEqual(subprocess.check_output(['psql','-XAt','-c','table demo314'],env=env),b'fictional\n')
                isolated_cluster(restore)
                encrypted.write_bytes(b'damaged synthetic file')
                with self.assertRaises(RuntimeError):
                    job.periodic(store,{},fingerprint,ring)
            finally:
                for home in (ring,vault):
                    subprocess.run(['gpgconf','--homedir',home,'--kill','gpg-agent'],capture_output=True)

    def test_lock_and_permissions(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)
            fd=os.open(path,os.O_DIRECTORY)
            try:
                fcntl.flock(fd,fcntl.LOCK_EX)
                with self.assertRaises(BlockingIOError):
                    job.periodic(path,{},'1'*40,path)
            finally:
                os.close(fd)
            path.chmod(0o755)
            with self.assertRaises(ValueError):
                job.private(path,True)


if __name__=='__main__':
    os.umask(0o077)
    unittest.main()
