#!/usr/bin/env python3
"""Copy the Minimacy C sources and add a web (WebAssembly) target to the copy.

    python3 patch_src.py MINIMACY_CHECKOUT/src BUILD/src

The checkout itself is never modified. Each change is a plain text insertion, checked so that a
new Minimacy version that moved the code fails loudly instead of building something wrong.
"""
import shutil, sys
from pathlib import Path

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
if dst.exists(): shutil.rmtree(dst)
shutil.copytree(src, dst)

def patch(name, old, new, count=1):
    p = dst / name
    text = p.read_text()
    n = text.count(old)
    if n != count:
        sys.exit(f"patch_src: {name}: expected {count} occurrence(s) of {old[:60]!r}, found {n}")
    p.write_text(text.replace(old, new))

# 1. minimacy.h: the ON_WEB platform. Single-threaded like bare metal (no workers, a polling
#    select), files from the Emscripten file system, sockets and screen provided by web/platform.
patch("minimacy.h", "#ifdef GROUP_BAREMETAL\n", """#ifdef ON_WEB
#define DEVICE_MODE "Web"
#define WITH_UI
#define WITH_X11_BITMAP
#define WITH_AUDIO
#define USE_AUDIO_WEB
#define GROUP_COMMON_ANSI
#define USE_CONSOLE_OUT_ANSI
#define USE_CONSOLE_IN_STUB
#define USE_TIME_ANSI
#define USE_THREAD_STUB
#define USE_SOCKET_WEB
#define USE_INTERNAL_BUFFER
#define USE_ETH_STUB
#define USE_MINMAX_C
#define USE_RANDOM_UNIX
#define USE_FS_ANSI_UNIX
#define USE_FS_SYSTEMDIR_UNIX
#define USE_SERIAL_STUB
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <sys/time.h>
#include <sys/select.h>
#include <unistd.h>
#include <errno.h>
#endif

#ifdef GROUP_BAREMETAL
""")

# 2. system_socket.h: sockets are WebSocket connections handled in JavaScript.
patch("system_socket.h", "#ifdef USE_SOCKET_STUB\n", """#ifdef USE_SOCKET_WEB
#include<unistd.h>
#include<errno.h>
#include<sys/time.h>
#define SOCKET int
#define INVALID_SOCKET (-1)
void webSocketClose(int fd);
#define closesocket(x) webSocketClose(x)
typedef struct Thread Thread;
int fun_select(Thread* th); int fun_tcpOpen(Thread* th); int fun_tcpListen(Thread* th);
int fun_tcpAccept(Thread* th); int fun_tcpNoDelay(Thread* th); int fun_tcpRead(Thread* th);
int fun_tcpWrite(Thread* th); int fun_udpCreate(Thread* th); int fun_udpSend(Thread* th);
int fun_udpRead(Thread* th); int fun_ipByName(Thread* th); int fun_nameByIp(Thread* th);
int fun_hostName(Thread* th);
#endif

#ifdef USE_SOCKET_STUB
""")

# 3. system_socket.c: web/platform/minimacy_web.c provides TCP, DNS and select.
patch("system_socket.c", "#else\nint fun_socketRead(Thread* th) FUN_RETURN_NIL\n",
      "#else\n#ifndef USE_SOCKET_WEB\nint fun_socketRead(Thread* th) FUN_RETURN_NIL\n")
patch("system_socket.c", 'int fun_hostName(Thread* th) { FUN_RETURN_STR("localhost", -1); }\n',
      'int fun_hostName(Thread* th) { FUN_RETURN_STR("localhost", -1); }\n#endif\n')
patch("system_socket.c", "#else\nint fun_select(Thread* th)\n{\n\tLINT k=0;",
      "#elif !defined(USE_SOCKET_WEB)\nint fun_select(Thread* th)\n{\n\tLINT k=0;")

# 4. system_audio.c: a Web Audio backend.
patch("system_audio.c", "#ifdef USE_AUDIO_ENGINE\t// WINDOWS",
      '#ifdef USE_AUDIO_WEB\n#include "web_audio.inc"\n#endif\n#ifdef USE_AUDIO_ENGINE\t// WINDOWS')

print(f"patched sources in {dst}")
