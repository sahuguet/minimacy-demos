#!/usr/bin/env python3
"""Read a serial port at 115200 8N1 and append timestamped lines to a log file.
usage: serial-log.py DEVICE LOGFILE [SECONDS]   (default 600 s)
example: serial-log.py /dev/cu.usbserial-0001 pi-serial.log 900"""
import os, sys, termios, time, select

if len(sys.argv) < 3:
    sys.exit(__doc__.strip())
dev, logpath = sys.argv[1], sys.argv[2]
duration = float(sys.argv[3]) if len(sys.argv) > 3 else 600

fd = os.open(dev, os.O_RDONLY | os.O_NOCTTY | os.O_NONBLOCK)
attrs = termios.tcgetattr(fd)
attrs[0] = 0                                   # iflag: raw input
attrs[1] = 0                                   # oflag
attrs[2] = termios.CS8 | termios.CREAD | termios.CLOCAL   # 8 data bits, no parity, 1 stop
attrs[3] = 0                                   # lflag: no echo, non-canonical
attrs[4] = attrs[5] = termios.B115200
attrs[6][termios.VMIN] = 0
attrs[6][termios.VTIME] = 0
termios.tcsetattr(fd, termios.TCSANOW, attrs)

t0 = time.time()
buf = b""
with open(logpath, "a", buffering=1) as log:
    log.write(f"[{time.strftime('%H:%M:%S')}] listening on {dev} at 115200\n")
    while time.time() - t0 < duration:
        r, _, _ = select.select([fd], [], [], 0.5)
        if not r:
            continue
        data = os.read(fd, 4096)
        if not data:
            continue
        buf += data
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            text = line.decode("latin-1").rstrip("\r")
            log.write(f"[{time.time() - t0:7.2f}s] {text}\n")
    if buf:
        log.write(f"[{time.time() - t0:7.2f}s] {buf.decode('latin-1')}\n")
    log.write(f"[{time.strftime('%H:%M:%S')}] stopped\n")
