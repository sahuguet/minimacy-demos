#!/usr/bin/env python3
"""Add an 800x480 screen mode to the official Minimacy Pi 4 image, without recompiling.

The Pi 4 image only offers 640x480, 800x600, 1024x768, 1280x720 and 1920x1080
(GraphicModes in baremetal/raspberry-pi/raspberry-pi-system.c). This replaces the
800x600 entry of that table with 800x480, so uiStart(…, 800, 480, …) gets exactly
that framebuffer. Two bytes change; the code is the official build, untouched.

usage: patch-official-image.py minimacyRpi4.img out.img
(minimacyRpi4.img from minimacy-bin-2.1.6.tgz on https://github.com/ambermind/minimacy/releases)
"""
import hashlib, struct, sys

src, dst = sys.argv[1], sys.argv[2]
data = bytearray(open(src, "rb").read())
old = struct.pack("<15i", 640, 480, 32, 800, 600, 32, 1024, 768, 32, 1280, 720, 32, 1920, 1080, 32)
new = struct.pack("<15i", 640, 480, 32, 800, 480, 32, 1024, 768, 32, 1280, 720, 32, 1920, 1080, 32)
if data.count(old) != 1:
	sys.exit("mode table not found exactly once: not a stock 2.1.x Pi 4 image?")
i = data.find(old)
data[i:i + len(old)] = new
open(dst, "wb").write(data)
print(f"patched mode table at offset {i}; sha256 {hashlib.sha256(data).hexdigest()}")
