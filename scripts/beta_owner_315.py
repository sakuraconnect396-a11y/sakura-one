"""WSL owner terminal only. Encrypted beta export or isolated restore. No online writes."""
import argparse
import fcntl
import getpass
import hashlib
import os
from pathlib import Path
import re
import resource
import socket
import ssl
import struct
import sys
import subprocess
import tempfile
import warnings

sys.path.insert(0, str(Path(__file__).resolve().parent))
import backup_production_owner_v1 as backup
import restore_production_owner_v1 as restore

OWNER_PATH = "/usr/lib/postgresql/17/bin:/usr/bin:/bin:/usr/sbin"
ROOT = Path.home() / ".local/share/sakura-one-private"
CA_SHA = "807025ad50d4ed219d2c9c7d299c004f824eb00cf7f65afef607d07b72e6cafa"
HOST = re.compile(r"aws-[0-9]+-ap-northeast-1\.pooler\.supabase\.com")
STAMP = re.compile(r"sakura-beta-([0-9]{8}T[0-9]{6}Z)-(database\.dump\.gpg|roles\.sql\.gpg|SHA256SUMS)")


class Hold(Exception):
    pass


def owner_root(root):
    if (root.resolve(strict=True) != root or not root.is_dir() or root.stat().st_uid != os.getuid()
            or root.stat().st_mode & 0o077 or any((p / ".git").exists() for p in (root, *root.parents))):
        raise Hold("保管先がGit外の本人専用領域であることを確認できません。")


def latest(root):
    stamps = {m[1] for p in root.iterdir() if (m := STAMP.fullmatch(p.name))}
    if not stamps:
        return None
    files = backup.archive_paths(root, "beta", max(stamps))
    for file in files:
        if (file.is_symlink() or not file.is_file() or file.stat().st_nlink != 1 or
                file.stat().st_uid != os.getuid() or file.stat().st_mode & 0o077 or not file.stat().st_size):
            raise Hold("最新のβ版保管一式に欠落または権限の問題があります。再取得せず停止しました。")
    db, roles, sums = files
    if restore.archive_origin(*files) != "beta":
        raise Hold("対象環境の不一致です。")
    restore.verify_manifest(db, sums)
    restore.verify_manifest(roles, sums)
    return files


def cert():
    for path in Path("/mnt/c/Users").glob("*/AppData/Local/SAKURA-ONE/private/prod-ca-2021.crt"):
        try:
            if path.is_symlink() or path.stat().st_size > 16384:
                continue
            der = ssl.PEM_cert_to_DER_cert(path.read_text(encoding="ascii"))
            if hashlib.sha256(der).hexdigest() == CA_SHA:
                return path
        except (ValueError, OSError):
            continue
    raise Hold("既存のSupabaseルート証明書を照合できません。")


def tls_probe(host, ca):
    if not HOST.fullmatch(host):
        raise Hold("東京リージョンのSession poolerホスト名だけを指定してください。")
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_verify_locations(cafile=str(ca))
    with socket.create_connection((host, 5432), timeout=12) as sock:
        sock.sendall(struct.pack("!II", 8, 80877103))  # PostgreSQL SSLRequest, no login
        if sock.recv(1) != b"S":
            raise Hold("TLS接続を確認できません。")
        with context.wrap_socket(sock, server_hostname=host):
            pass


def isolation():
    try:
        restore.prepare_runtime()
        restore.require_isolation()
        with tempfile.TemporaryDirectory(dir="/dev/shm") as tmp, socket.socket(socket.AF_UNIX) as sock:
            sock.bind(str(Path(tmp) / "probe"))
    except (OSError, RuntimeError, subprocess.CalledProcessError):
        return False
    return True


def completed(files):
    # Local receipt only. Never treat this as a production cutover approval.
    return files[2].with_name(files[2].name + ".restore-ok")


def restored(files):
    receipt = completed(files)
    if receipt.is_symlink():
        raise Hold("復元記録の参照先が不正です。")
    if not receipt.exists():
        return False
    if (not receipt.is_file() or receipt.stat().st_uid != os.getuid()
            or receipt.stat().st_mode & 0o077 or receipt.stat().st_nlink != 1
            or receipt.stat().st_size != 65
            or receipt.read_text("ascii") != backup.checksum(files[2]) + "\n"):
        raise Hold("復元記録と暗号化一式が一致しません。")
    return True


def run(root, check=False):
    owner_root(root)
    lock = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        files = latest(root)
        if files and restored(files):
            return "PREVIOUSLY_RESTORED"
        ready = isolation()
        print("β版暗号化一式", "照合済み" if files else "未取得")
        print("隔離復元", "実行可能" if ready else "保留（実行環境・swap・一時領域・ソケット条件）")
        if files and not ready:
            return "ARCHIVE_ONLY"
        ca = None if files else cert()
        if check:
            return "CHECK_ONLY"
        if not sys.stdin.isatty() or not sys.stdout.isatty():
            raise Hold("本人が操作できる端末でのみ実行できます。")
        if files:
            restore.main([str(p) for p in files])
        else:
            print("β版のConnect → Session pooler のHostだけを入力してください。URIは不要です。")
            host = getpass.getpass("Host（非表示）: ").strip()
            tls_probe(host, ca)
            print("β版DBパスワードを入力してください。接続確認後に暗号化用の合言葉（20文字以上）を入力します。")
            args = ["--project", "beta", "--output", str(root), "--ca", str(ca), "--host", host]
            backup.main(args + (["--rehearse"] if ready else []))
            files = latest(root)
            if not files:
                raise Hold("暗号化一式の再照合に失敗しました。")
        if not ready:
            return "ARCHIVE_ONLY"
        with completed(files).open("x", encoding="ascii") as receipt:
            receipt.write(backup.checksum(files[2]) + "\n")
            receipt.flush()
            os.fsync(receipt.fileno())
        return "RESTORED"
    finally:
        os.close(lock)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Local checks only, no prompts or export")
    args = parser.parse_args()
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    os.environ["PATH"] = OWNER_PATH
    warnings.simplefilter("error", getpass.GetPassWarning)
    try:
        status = run(ROOT, args.check)
    except (Hold, backup.BackupHold) as exc:
        print("HOLD", exc)
        sys.exit(1)
    except ssl.SSLError:
        print("HOLD 証明書またはTLS接続の検証に失敗しました。")
        sys.exit(1)
    except (socket.gaierror, ConnectionError, TimeoutError):
        print("HOLD β版の接続先に到達できません。")
        sys.exit(1)
    except (Exception, KeyboardInterrupt) as exc:
        print("HOLD", type(exc).__name__, "処理を停止しました。取得済みの暗号化一式は保持します。")
        sys.exit(1)
    print(status)
    if status == "ARCHIVE_ONLY":
        print("暗号化一式は確認済み。隔離復元は未実施です。")
        sys.exit(2)
