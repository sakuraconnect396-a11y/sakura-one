"""Opt-in Linux owner job. No scheduling, uploads, pruning or restore here."""
import argparse
import fcntl
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
from datetime import datetime, timezone

import backup_beta_owner_v1 as owner


def private(path, directory=False):
    if not path.is_absolute() or path.is_symlink() or path.resolve(strict=True) != path:
        raise ValueError('Use canonical absolute paths')
    if not (path.is_dir() if directory else path.is_file()):
        raise ValueError('Wrong path type')
    meta = path.stat()
    if meta.st_uid != os.getuid() or meta.st_mode & 0o077:
        raise ValueError('Private owner-only path required')
    if any((parent/'.git').exists() for parent in (path,*path.parents)):
        raise ValueError('Keep backups and configuration outside Git')
    return path


def digest(path):
    if not path.is_file() or path.is_symlink() or not path.stat().st_size:
        raise RuntimeError('No encrypted output')
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def seal(folder, target, recipient, keyring):
    if not re.fullmatch('[A-Fa-f0-9]{40}',recipient):
        raise ValueError('Pin a full OpenPGP public key fingerprint')
    if (folder/'SHA256SUMS').read_text()!=owner.checksums(folder):
        raise RuntimeError('Source checksum mismatch')
    # Read only an explicitly supplied public keyring. No auto-discovery or network.
    cmd=['gpg','--no-options','--homedir',str(keyring),'--batch','--no-tty',
         '--no-auto-key-retrieve','--auto-key-locate','local','--trust-model','always',
         '--compress-algo','none','--recipient',recipient,'--encrypt']
    with target.open('xb') as output:
        with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=output,
                              stderr=subprocess.DEVNULL, env={'PATH':os.environ['PATH']}) as proc:
            with proc.stdin, tarfile.open(fileobj=proc.stdin,mode='w|') as tar:
                for name in ('database.dump','roles.sql','SHA256SUMS'):
                    tar.add(folder/name,arcname=name,recursive=False)
            if proc.wait()!=0:
                raise RuntimeError('Encryption failed')
        output.flush()
        os.fsync(output.fileno())


def periodic(root, env, recipient, keyring):
    private(root,True)
    private(keyring,True)
    if not re.fullmatch('[A-Fa-f0-9]{40}',recipient):
        raise ValueError('Invalid recipient fingerprint')
    if subprocess.check_output(['findmnt','-n','-o','FSTYPE','-T','/dev/shm'],text=True).strip()!='tmpfs':
        raise RuntimeError('Linux tmpfs required')
    day=datetime.now(timezone.utc).strftime('%Y%m%d')
    dest=root/('sakura-beta-'+day)
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if dest.exists() or dest.is_symlink():
            if dest.is_symlink() or not dest.is_dir():
                raise RuntimeError('Invalid previous output')
            if (dest/'SHA256SUMS').read_text()!=digest(dest/'backup.tar.gpg')+'  backup.tar.gpg\n':
                raise RuntimeError('Existing archive checksum mismatch')
            return 'already verified'
        with tempfile.TemporaryDirectory(dir='/dev/shm') as memory, tempfile.TemporaryDirectory(dir=root,prefix='.pending-') as staging:
            folder=owner.export(memory,env)
            pending=Path(staging)/'sealed'
            pending.mkdir(mode=0o700)
            encrypted=pending/'backup.tar.gpg'
            seal(folder,encrypted,recipient,keyring)
            checksum=digest(encrypted)
            with (pending/'SHA256SUMS').open('x') as sums:
                sums.write(checksum+'  backup.tar.gpg\n')
                sums.flush()
                os.fsync(sums.fileno())
            if digest(encrypted)!=checksum:
                raise RuntimeError('Archive verification failed')
            if dest.exists() or dest.is_symlink():
                raise FileExistsError('Refusing overwrite')
            pending.rename(dest)
            os.fsync(fd)
        return 'encrypted export complete'
    finally:
        os.close(fd)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('output','ca','passfile','keyring'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--recipient',required=True)
    parser.add_argument('--host',default=owner.DIRECT)
    args=parser.parse_args()
    os.umask(0o077)
    env=owner.connection(args.host,str(private(args.ca)))
    env.update(PATH=os.environ['PATH'],PGPASSFILE=str(private(args.passfile)),
               PGOPTIONS='-c default_transaction_read_only=on')
    print(periodic(args.output,env,args.recipient,args.keyring))
