#!/usr/bin/env python3
"""Serve the Minimacy web demos and relay their network connections.

    python3 serve.py [--port 8080] [--dir dist]

then open http://localhost:8080

A web page can't open TCP connections, so the page opens a WebSocket to /relay?host=H&port=P,
and this server opens the TCP connection and passes bytes both ways. Minimacy does TLS itself,
so HTTPS stays encrypted end to end: the relay only sees encrypted bytes.

Only for your own machine: it listens on 127.0.0.1, accepts pages served from this server only,
and only connects to ports 80 and 443. Standard library only.
"""
import argparse, asyncio, base64, hashlib, mimetypes, os, struct, sys
from pathlib import Path
from urllib.parse import urlsplit, parse_qs, unquote

ALLOWED_PORTS = {80, 443}
GUID = b"258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
mimetypes.add_type("application/wasm", ".wasm")
mimetypes.add_type("text/javascript", ".js")


async def read_request(reader):
    head = await reader.readuntil(b"\r\n\r\n")
    lines = head.decode("latin-1").split("\r\n")
    method, target, _ = lines[0].split(" ", 2)
    headers = {}
    for line in lines[1:]:
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip().lower()] = v.strip()
    return method, target, headers


async def serve_file(writer, root, path):
    rel = unquote(path).lstrip("/") or "index.html"
    f = (root / rel).resolve()
    if root not in f.parents and f != root or not f.is_file():
        writer.write(b"HTTP/1.1 404 Not Found\r\nContent-Length: 9\r\nConnection: close\r\n\r\nnot found")
        return
    data = f.read_bytes()
    ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
    writer.write(f"HTTP/1.1 200 OK\r\nContent-Type: {ctype}\r\nContent-Length: {len(data)}\r\n"
                 "Cache-Control: no-cache\r\nConnection: close\r\n\r\n".encode() + data)


async def ws_read_frame(reader):
    b0, b1 = await reader.readexactly(2)
    opcode, masked, n = b0 & 0x0F, b1 & 0x80, b1 & 0x7F
    if n == 126: n = struct.unpack(">H", await reader.readexactly(2))[0]
    elif n == 127: n = struct.unpack(">Q", await reader.readexactly(8))[0]
    mask = await reader.readexactly(4) if masked else b"\0\0\0\0"
    data = bytearray(await reader.readexactly(n))
    for i in range(n): data[i] ^= mask[i & 3]
    return opcode, bytes(data)


def ws_frame(opcode, data):
    n = len(data)
    if n < 126: head = struct.pack(">BB", 0x80 | opcode, n)
    elif n < 65536: head = struct.pack(">BBH", 0x80 | opcode, 126, n)
    else: head = struct.pack(">BBQ", 0x80 | opcode, 127, n)
    return head + data


async def relay(reader, writer, headers, query, port_self):
    origin = headers.get("origin", "")
    if origin not in (f"http://localhost:{port_self}", f"http://127.0.0.1:{port_self}"):
        writer.write(b"HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n"); return
    host = query.get("host", [""])[0]
    try: port = int(query.get("port", ["0"])[0])
    except ValueError: port = 0
    if not host or port not in ALLOWED_PORTS:
        writer.write(b"HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n"); return
    key = headers.get("sec-websocket-key", "").encode()
    accept = base64.b64encode(hashlib.sha1(key + GUID).digest()).decode()
    try:
        r2, w2 = await asyncio.wait_for(asyncio.open_connection(host, port), 10)
    except Exception as e:
        print(f"relay  {host}:{port} failed: {e}", file=sys.stderr)
        writer.write(b"HTTP/1.1 502 Bad Gateway\r\nConnection: close\r\n\r\n"); return
    writer.write(("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                  f"Sec-WebSocket-Accept: {accept}\r\n\r\n").encode())
    await writer.drain()
    print(f"relay  {host}:{port}", file=sys.stderr)

    async def page_to_tcp():
        while True:
            op, data = await ws_read_frame(reader)
            if op == 8: break
            if op == 9: writer.write(ws_frame(10, data)); continue
            if op in (0, 1, 2) and data:
                w2.write(data); await w2.drain()
        w2.close()

    async def tcp_to_page():
        while True:
            data = await r2.read(65536)
            if not data: break
            writer.write(ws_frame(2, data)); await writer.drain()
        writer.write(ws_frame(8, b"")); await writer.drain()

    tasks = [asyncio.create_task(page_to_tcp()), asyncio.create_task(tcp_to_page())]
    await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    for t in tasks: t.cancel()
    w2.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--dir", default=str(Path(__file__).parent / "dist"))
    a = ap.parse_args()
    root = Path(a.dir).resolve()
    if not (root / "minimacy.wasm").is_file():
        sys.exit(f"{root} has no build: run  sh build.sh  first")

    async def handle(reader, writer):
        try:
            method, target, headers = await read_request(reader)
            u = urlsplit(target)
            if u.path == "/relay" and headers.get("upgrade", "").lower() == "websocket":
                await relay(reader, writer, headers, parse_qs(u.query), a.port)
            elif method == "GET":
                await serve_file(writer, root, u.path)
            await writer.drain()
        except (asyncio.IncompleteReadError, ConnectionError):
            pass
        finally:
            try: writer.close()
            except Exception: pass

    async def run():
        server = await asyncio.start_server(handle, "127.0.0.1", a.port)
        print(f"Minimacy web demos: http://localhost:{a.port}   (Ctrl-C to stop)")
        async with server: await server.serve_forever()

    try: asyncio.run(run())
    except KeyboardInterrupt: pass


if __name__ == "__main__":
    main()
