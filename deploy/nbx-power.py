"""systemd Accept=yes; the player's main process only. No shell, arguments or file input."""
import os
import pwd
import socket
import struct
import subprocess
import sys

SYSTEMCTL = '/usr/bin/systemctl'


def serve(conn, pid, uid, player_uid, main_pid):
    if not (pid > 1 and pid == main_pid and uid == player_uid and uid != 0):
        print(f'power denied uid={uid} pid={pid}', flush=True)
        return False
    conn.settimeout(1)
    packet = bytearray()
    while len(packet) < 7:
        chunk = conn.recv(7 - len(packet))
        if not chunk:
            break
        packet.extend(chunk)
    if packet == b'OFF\n':
        print(f'poweroff from nostalgiabox.service uid={uid} pid={pid}', flush=True)
        result = subprocess.run([SYSTEMCTL, '--no-ask-password', '--no-block', 'poweroff'],
                                stdin=subprocess.DEVNULL, timeout=3, check=False)
        if result.returncode:
            return False
    elif packet != b'CHECK\n':
        return False
    else:
        print(f'power check only uid={uid} pid={pid}', flush=True)
    conn.sendall(b'OK\n')
    return True


def main():
    if len(sys.argv) != 1 or os.geteuid() != 0:
        return 1
    with socket.socket(fileno=0) as conn:
        pid, uid, _ = struct.unpack('3i', conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
        expected = pwd.getpwnam('nostalgiabox').pw_uid
        main_pid = int(subprocess.check_output([SYSTEMCTL, 'show', 'nostalgiabox.service',
                                                '--property=MainPID', '--value'],
                                               stdin=subprocess.DEVNULL, timeout=2))
        # Rejections are safe, not a reason to restart this per-connection unit.
        serve(conn, pid, uid, expected, main_pid)
    return 0


if __name__ == '__main__':
    sys.exit(main())
