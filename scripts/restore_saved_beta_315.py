"""Interactive WSL owner command. Existing beta archive only, no DB login or export."""
from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import re
import resource
import signal
import socket
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import beta_owner_315 as owner
import preserve_auth_315
import restore_production_owner_v1 as restore


def swap_rows():
    return [line.split() for line in Path("/proc/swaps").read_text().splitlines()[1:]]


def candidate(rows, available):
    if not rows:
        return None
    if len(rows) != 1 or len(rows[0]) != 5:
        raise owner.Hold("SWAP_LAYOUT")
    device, kind, size, used, priority = rows[0]
    if (kind != "partition" or not re.fullmatch(r"/dev/sd[a-z]", device)
            or not 0 < int(size) <= 2097152 or int(used) != 0 or priority != "-2"
            or available < 3 * 1024 * 1024):
        raise owner.Hold("SWAP_BUSY_OR_UNEXPECTED")
    return device


def available_kb():
    return int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines()
                    if x.startswith("MemAvailable:")))


@contextmanager
def isolated_memory():
    before = swap_rows()
    device = candidate(before, available_kb())
    if not device:
        restore.require_isolation()
        yield
        return
    if not Path(device).is_block_device() or "microsoft" not in os.uname().release.lower():
        raise owner.Hold("WSL_SWAP_UNAVAILABLE")
    print("WSL全体の未使用swapを一時停止し、終了時に元に戻します。重い作業中は中止してください。")
    if input("許可する場合だけ YES と入力してください: ").strip() != "YES":
        raise owner.Hold("CANCELLED")
    # Elevation is limited to these two system commands, never to Python, GPG or pg_restore.
    if candidate(swap_rows(), available_kb()) != device:
        raise owner.Hold("SWAP_CHANGED")
    try:
        subprocess.run(["/usr/bin/sudo", "--", "/usr/sbin/swapoff", device], check=True)
        restore.require_isolation()
        yield
    finally:
        previous = {sig: signal.signal(sig, signal.SIG_IGN)
                    for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT)}
        try:
            if not any(r[0] == device for r in swap_rows()):
                subprocess.run(["/usr/bin/sudo", "--", "/usr/sbin/swapon", device], check=True)
            after = swap_rows()
            if len(after) != 1 or after[0][:3] != before[0][:3] or after[0][4] != before[0][4]:
                raise RuntimeError("swap mismatch")
            print("SWAP_RESTORED")
        except Exception:
            raise owner.Hold("SWAP_RESTORE_HOLD: WSLのswap復帰を確認できません。") from None
        finally:
            for sig, handler in previous.items():
                signal.signal(sig, handler)


def stop(signum, frame):
    raise KeyboardInterrupt()


def main():
    if os.geteuid() == 0 or not sys.stdin.isatty() or not sys.stdout.isatty():
        raise owner.Hold("OWNER_TERMINAL_REQUIRED")
    token = os.environ.pop("SUPABASE_ACCESS_TOKEN", None)
    root = owner.ROOT
    owner.owner_root(root)
    lock = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        files = owner.latest(root)
        if not files:
            raise owner.Hold("NO_SAVED_BETA_ARCHIVE")
        done = owner.restored(files)
        if done and not token:
            print("PREVIOUSLY_RESTORED")
            return
        try:
            restore.prepare_runtime()
        except RuntimeError as exc:
            for tool in restore.TOOLS:
                if str(exc) == f"Required local tool is missing: {tool}":
                    raise owner.Hold("MISSING_TOOL_" + tool.upper()) from None
            raise owner.Hold("PG17_RUNTIME_CHECK_FAILED") from None
        with tempfile.TemporaryDirectory(dir="/dev/shm") as tmp, socket.socket(socket.AF_UNIX) as probe:
            probe.bind(str(Path(tmp) / "check"))
        for sig in (signal.SIGTERM, signal.SIGHUP):
            signal.signal(sig, stop)
        with isolated_memory():
            preserve_auth_315.preserve(root, token)
            token = None
            if done:
                print("PREVIOUSLY_RESTORED")
                return
            print("保存済みβ版を復元します。取得時の暗号化用合言葉だけを入力してください。")
            restore.main([str(path) for path in files])
            if owner.latest(root) != files:
                raise owner.Hold("SNAPSHOT_CHANGED")
            with owner.completed(files).open("x", encoding="ascii") as receipt:
                receipt.write(owner.backup.checksum(files[2]) + "\n")
                receipt.flush()
                os.fsync(receipt.fileno())
            print("RESTORED")
    finally:
        os.close(lock)


if __name__ == "__main__":
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    os.environ["PATH"] = owner.OWNER_PATH
    try:
        main()
    except owner.Hold as exc:
        print("HOLD", exc)
        sys.exit(1)
    except (Exception, KeyboardInterrupt) as exc:
        reason = str(exc) if re.fullmatch(r"RESTORE_[A-Z_]+", str(exc)) else type(exc).__name__
        print("HOLD", reason, "保存済みの暗号化ファイルはそのままです。")
        sys.exit(1)
