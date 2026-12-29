#!/bin/bash
# WSL2 only. Never execute configuration as shell code.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/lib/postgresql/17/bin:/usr/bin:/bin
[[ $(uname -r) == *WSL2* && $EUID != 0 && $HOME == /home/* ]]
[[ $(findmnt -no FSTYPE -T "$HOME") == ext4 && $(findmnt -no FSTYPE -T /dev/shm) == tmpfs ]]
cfg="$HOME/.config/sakura-backup"
lib="$HOME/.local/lib/sakura-backup"
out="$HOME/.local/share/sakura-backup"
for path in "$cfg" "$lib" "$out" "$cfg/public-keys"; do
 [[ -d $path && $(realpath "$path") == "$path" && $(stat -c %u:%a "$path") == "$EUID:700" ]]
done
for path in "$cfg/public.conf" "$cfg/ca.crt" "$cfg/pgpass"; do
 [[ -f $path && ! -L $path && $(stat -c %u:%a "$path") == "$EUID:600" ]]
done
for cmd in gpg pg_dump pg_dumpall pg_restore psql python3; do command -v "$cmd" >/dev/null; done
[[ $(pg_dump --version) == *' 17.'* ]]
python3 -I -c 'import sys;sys.exit(sys.version_info < (3,11))'
[[ -f $lib/periodic_backup_v1.py && -f $lib/backup_beta_owner_v1.py ]]
[[ $(cat "$cfg/public.conf") =~ ^RECIPIENT=([A-Fa-f0-9]{40})$ ]]
recipient=${BASH_REMATCH[1]}
case "${1:-}" in
 --check) echo "Local prerequisites OK. No database connection."; exit 0;;
 --run) ;;
 *) exit 2;;
esac
exec env -i HOME="$HOME" PATH="$PATH" /usr/bin/python3 -B "$lib/periodic_backup_v1.py" \
 --output "$out" --ca "$cfg/ca.crt" --passfile "$cfg/pgpass" \
 --keyring "$cfg/public-keys" --recipient "$recipient"
