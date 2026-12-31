#!/usr/bin/env python3
"""Record everything the iHost prints on its debug serial port. Read only. macOS.

Usage:
  python3 serial_log.py <port> <log_file> [baud] [seconds]
  python3 serial_log.py /dev/cu.usbserial-XXXX boot.log 1500000 300

Start it first, THEN power the iHost: the boot messages last only a few seconds.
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
dev, out = sys.argv[1], sys.argv[2]
baud = int(sys.argv[3]) if len(sys.argv) > 3 else 1500000
dur = float(sys.argv[4]) if len(sys.argv) > 4 else 300

fd = os.open(dev, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
attrs = termios.tcgetattr(fd)
attrs[0] = attrs[1] = attrs[3] = 0  # raw: no input, output or local processing
attrs[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
attrs[4] = attrs[5] = termios.B9600
termios.tcsetattr(fd, termios.TCSANOW, attrs)
IOSSIOSPEED = 0x80045402  # macOS: set an arbitrary baud rate
fcntl.ioctl(fd, IOSSIOSPEED, struct.pack('L', baud))
termios.tcflush(fd, termios.TCIOFLUSH)

print(f'Recording {dev} at {baud} baud for {dur:.0f} s. Power the iHost now. Ctrl+C to stop.')
end = time.time() + dur
n = 0
with open(out, 'ab', buffering=0) as f:
    f.write(f'\n===== start {time.strftime("%Y-%m-%d %H:%M:%S")} baud {baud}\n'.encode())
    try:
        while time.time() < end:
            r, _, _ = select.select([fd], [], [], 1)
            if r:
                try:
                    d = os.read(fd, 4096)
                except BlockingIOError:
                    continue
                if d:
                    f.write(d)
                    n += len(d)
    except KeyboardInterrupt:
        pass
    f.write(f'\n===== end, {n} bytes\n'.encode())
print('bytes', n)
