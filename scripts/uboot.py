#!/usr/bin/env python3
"""Stop the iHost at the U-Boot prompt and run commands. macOS.

Usage:
  python3 uboot.py <port> <log_file> [command_file]

- Start this script, THEN power the iHost.
- It keeps sending Ctrl+C until the "=>" prompt shows up.
- It then runs the commands in the file, one per line, waiting for the
  prompt after each one. Everything is saved in the log file.
- At the end the iHost stays at the prompt (it does not boot): unplug and
  plug the power again to boot normally.
"""
import fcntl
import os
import select
import struct
import sys
import termios
import time

if len(sys.argv) < 3:
    sys.exit(__doc__)
port, logpath = sys.argv[1], sys.argv[2]
cmds = []
if len(sys.argv) > 3:
    cmds = [l.rstrip('\n') for l in open(sys.argv[3]) if l.strip() and not l.startswith('#')]

fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
a = termios.tcgetattr(fd)
a[0] = a[1] = a[3] = 0
a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
a[4] = a[5] = termios.B9600
termios.tcsetattr(fd, termios.TCSANOW, a)
fcntl.ioctl(fd, 0x80045402, struct.pack('L', 1500000))  # IOSSIOSPEED
termios.tcflush(fd, termios.TCIOFLUSH)

log = open(logpath, 'ab', buffering=0)
buf = b''


def rd(t):
    global buf
    r, _, _ = select.select([fd], [], [], t)
    if r:
        try:
            d = os.read(fd, 65536)
        except BlockingIOError:
            return b''
        if d:
            log.write(d)
            buf += d
            sys.stdout.write(d.decode('latin-1'))
            sys.stdout.flush()
        return d
    return b''


def wait_prompt(timeout):
    end = time.time() + timeout
    while time.time() < end:
        rd(0.2)
        if buf.rstrip().endswith(b'=>'):
            return True
    return False


log.write(f'\n===== uboot.py start {time.strftime("%H:%M:%S")}\n'.encode())
print('>>> Waiting: power the iHost NOW (up to 120 s)...')
end = time.time() + 120
got = False
while time.time() < end:
    os.write(fd, b'\x03')
    rd(0.02)
    if b'=>' in buf[-200:]:
        # drain, then check that the prompt is stable
        time.sleep(0.3)
        rd(0.3)
        os.write(fd, b'\r')
        buf = b''
        if wait_prompt(2):
            got = True
            break
if not got:
    print('\n>>> "=>" prompt not reached. Unplug the power and try again.')
    sys.exit(1)

print('\n>>> PROMPT REACHED')
for c in cmds:
    buf = b''
    log.write(f'\n##### CMD: {c}\n'.encode())
    os.write(fd, c.encode() + b'\r')
    if not wait_prompt(30):
        print(f'\n>>> (no prompt after "{c}", going on)')  # normal for "ums": it runs until power off
log.write(b'\n===== uboot.py end\n')
print('\n>>> Done. Unplug and plug the power again to boot normally.')
