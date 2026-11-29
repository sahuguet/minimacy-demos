// Minimacy in the browser: the platform layer of the ON_WEB target (WebAssembly, Emscripten).
//
// The VM runs on the page's main thread, like on bare metal: one thread, no workers, and a
// select loop that polls. When the scheduler has nothing to do, select waits in JavaScript
// (Asyncify suspends the C stack and returns to the browser), so the page stays responsive.
// Everything JavaScript does arrives as data the C side polls: keys and clicks are queued, socket
// data is buffered per connection, and audio asks for slices. JavaScript never calls into the VM.
//
//   screen   uiStart/uiUpdate draw the 32-bit ARGB back buffer into a <canvas>
//   input    keyboard and mouse events become the usual EVENT_KEYDOWN, EVENT_CLICK...
//   network  each TCP connection is a WebSocket to a relay (serve.py) that opens the real TCP
//            connection; TLS stays end to end, done by Minimacy itself
//   sound    web_audio.inc
//   files    the Emscripten in-memory file system, preloaded with rom/ and the demos
#include "minimacy.h"
#include "system_ui_keydef.h"
#include <emscripten.h>

int webAudioActive(void);
void webAudioPump(void);

//------------------------------------------------------------------ waiting and events
EM_ASYNC_JS(void, js_wait, (int ms), { await Module.mcyWait(ms); });

EM_JS(int, js_event_pop, (int* out), {
	const q = Module.mcyEvents;
	if (!q.length) return 0;
	const e = q.shift();
	const i = Number(out) / 4;
	HEAP32[i] = e[0]; HEAP32[i + 1] = e[1]; HEAP32[i + 2] = e[2]; HEAP32[i + 3] = e[3];
	return 1;
});
EM_JS(int, js_mods, (void), { return Module.mcyMods; });

static const int EventKinds[] = { EVENT_KEYDOWN, EVENT_KEYUP, EVENT_CLICK, EVENT_UNCLICK,
	EVENT_MOUSEMOVE, EVENT_VWHEEL, EVENT_CLOSE, EVENT_PAINT };

// move pending browser events into the VM's internal event pipe, and feed the audio queue
static void webPump(void)
{
	int e[4];
	int n = 0;
	while (n++ < 32 && js_event_pop(e)) {
		if (e[0] >= 0 && e[0] < (int)(sizeof(EventKinds) / sizeof(int))) eventNotify(EventKinds[e[0]], e[1], e[2], e[3]);
	}
	webAudioPump();
}

//------------------------------------------------------------------ screen
static int UiOn = 0;
static LINT UiW = 0, UiH = 0;

EM_JS(void, js_ui_start, (int w, int h, const char* title), { Module.mcyUiStart(w, h, UTF8ToString(Number(title))); });
EM_JS(void, js_ui_stop, (void), { Module.mcyUiStop(); });
EM_JS(void, js_ui_title, (const char* title), { document.title = UTF8ToString(Number(title)); });
EM_JS(void, js_ui_blit, (const int* src, int stride, int x, int y, int w, int h), {
	Module.mcyBlit(HEAPU32, Number(src) / 4, stride, x, y, w, h);
});
EM_JS(int, js_screen_w, (void), { return Module.mcyScreenW(); });
EM_JS(int, js_screen_h, (void), { return Module.mcyScreenH(); });

// _uiStart(x, y, w, h, flags, title, workerId)
int fun_uiStart(Thread* th)
{
	LB* name = STACK_PNT(th, 1);
	LINT height = STACK_INT(th, 3);
	LINT width = STACK_INT(th, 4);
	if (width <= 0 || height <= 0) FUN_RETURN_NIL;
	UiW = width; UiH = height; UiOn = 1;
	js_ui_start((int)width, (int)height, name ? STR_START(name) : "Minimacy");
	FUN_RETURN_TRUE;
}
int fun_uiStop(Thread* th)
{
	if (!UiOn) FUN_RETURN_FALSE;
	UiOn = 0;
	js_ui_stop();
	FUN_RETURN_TRUE;
}
int fun_uiResize(Thread* th)
{
	LINT h = STACK_INT(th, 0);
	LINT w = STACK_INT(th, 1);
	if (!UiOn) FUN_RETURN_NIL;
	UiW = w; UiH = h;
	js_ui_start((int)w, (int)h, "");
	eventNotify(EVENT_SIZE, (int)w, (int)h, 0);
	FUN_RETURN_INT(0);
}
int fun_uiW(Thread* th) { if (!UiOn) FUN_RETURN_NIL; FUN_RETURN_INT(UiW); }
int fun_uiH(Thread* th) { if (!UiOn) FUN_RETURN_NIL; FUN_RETURN_INT(UiH); }

// _uiUpdate(bitmap, x, y, w, h): copy a region of the back buffer to the canvas
int fun_uiUpdate(Thread* th)
{
	int hIsNil = STACK_IS_NIL(th, 0);
	LINT h = STACK_INT(th, 0);
	int wIsNil = STACK_IS_NIL(th, 1);
	LINT w = STACK_INT(th, 1);
	LINT y = STACK_INT(th, 2);
	LINT x = STACK_INT(th, 3);
	LBitmap* b = (LBitmap*)STACK_PNT(th, 4);
	if (!b || !UiOn) FUN_RETURN_NIL;
	if ((b->w != UiW) || (b->h != UiH)) FUN_RETURN_NIL;
	if (wIsNil) w = b->w;
	if (hIsNil) h = b->h;
	if (_clip1D(0, b->w, &x, &w, NULL)) FUN_RETURN_PNT((LB*)b);
	if (_clip1D(0, b->h, &y, &h, NULL)) FUN_RETURN_PNT((LB*)b);
	js_ui_blit(b->start32, (int)b->next32, (int)x, (int)y, (int)w, (int)h);
	FUN_RETURN_PNT((LB*)b);
}
int fun_screenW(Thread* th) { FUN_RETURN_INT(js_screen_w()); }
int fun_screenH(Thread* th) { FUN_RETURN_INT(js_screen_h()); }
int fun_uiSetTitle(Thread* th)
{
	LB* name = STACK_PNT(th, 0);
	if (name) js_ui_title(STR_START(name));
	return 0;
}
int fun_keyboardState(Thread* th) { FUN_RETURN_INT(js_mods()); }
int fun_uiDrop(Thread* th) FUN_RETURN_NIL
int fun_clipboardCopy(Thread* th) FUN_RETURN_NIL
int fun_clipboardPaste(Thread* th) FUN_RETURN_NIL
int fun_cursorSize(Thread* th)
{
	FUN_PUSH_INT(32);
	FUN_PUSH_INT(32);
	FUN_MAKE_ARRAY(2, DBG_TUPLE);
	return 0;
}
int fun_cursorCreate(Thread* th) FUN_RETURN_NIL
int fun_cursorShow(Thread* th) FUN_RETURN_NIL
int fun_keyboardShow(Thread* th) FUN_RETURN_NIL
int fun_keyboardHide(Thread* th) FUN_RETURN_NIL
int fun_keyboardHeight(Thread* th) FUN_RETURN_NIL
int fun_orientationGet(Thread* th) FUN_RETURN_NIL
int fun_accelerometerX(Thread* th) FUN_RETURN_NIL
int fun_accelerometerY(Thread* th) FUN_RETURN_NIL
int fun_accelerometerZ(Thread* th) FUN_RETURN_NIL
int fun_accelerometerInit(Thread* th) FUN_RETURN_NIL
int systemUiHwInit(Pkg* system) { return 0; }

//------------------------------------------------------------------ TCP over the WebSocket relay
#define WEB_SOCKET_FIRST 100	// ids below are VM-internal (0 = the internal event pipe)
#define WEB_READ_MAX (1024 * 32)
static char WebReadBuffer[WEB_READ_MAX];

EM_JS(int, js_tcp_open, (const char* host, int port), { return Module.mcyTcpOpen(UTF8ToString(Number(host)), port); });
EM_JS(int, js_tcp_state, (int id), { return Module.mcyTcpState(id); });
EM_JS(int, js_tcp_read, (int id, char* dst, int max), { return Module.mcyTcpRead(id, HEAPU8, Number(dst), max); });
EM_JS(int, js_tcp_write, (int id, const char* src, int len), { return Module.mcyTcpWrite(id, HEAPU8, Number(src), len); });
EM_JS(void, js_tcp_close, (int id), { Module.mcyTcpClose(id); });

void webSocketClose(int fd) { if (fd >= WEB_SOCKET_FIRST) js_tcp_close(fd); }
static int _webCheckReadable(Socket* s) { return (js_tcp_state(s->fd) & 1) ? 1 : 0; }
static int _webCheckWritable(Socket* s) { return (js_tcp_state(s->fd) & 2) ? 1 : 0; }

// _tcpOpen(addr, port): addr is the host name itself (see fun_ipByName); the relay resolves it
int fun_tcpOpen(Thread* th)
{
	Socket* s;
	int id;
	LINT port = STACK_INT(th, 0);
	LB* host = STACK_PNT(th, 1);
	if ((!port) || (!host)) FUN_RETURN_NIL;
	id = js_tcp_open(STR_START(host), (int)port);
	if (id < 0) FUN_RETURN_NIL;
	s = _socketCreate(id); if (!s) return EXEC_OM;
	s->checkReadable = _webCheckReadable;
	s->checkWritable = _webCheckWritable;
	FUN_RETURN_PNT((LB*)s);
}
// returns data, "" when nothing is pending, nil when the connection is closed or failed
int fun_socketRead(Thread* th)
{
	int len = -1;
	Socket* s = (Socket*)STACK_PNT(th, 0);
	if (s && (s->fd >= WEB_SOCKET_FIRST)) {
		len = js_tcp_read(s->fd, WebReadBuffer, WEB_READ_MAX);
		if (len < 0) _socketClose(s);
		s->readable = 0;
	}
	if (len < 0) FUN_RETURN_NIL;
	FUN_RETURN_STR(WebReadBuffer, len);
}
// _socketWrite(socket, data, start): returns the index of the first byte not sent yet
int fun_socketWrite(Thread* th)
{
	LINT sent, len = 0;
	LINT start = STACK_INT(th, 0);
	LB* src = STACK_PNT(th, 1);
	Socket* s = (Socket*)STACK_PNT(th, 2);
	if ((!s) || (s->fd < WEB_SOCKET_FIRST)) FUN_RETURN_NIL;
	FUN_SUBSTR(src, start, len, 1, STR_LENGTH(src));
	if (len == 0) FUN_RETURN_INT(start);
	sent = js_tcp_write(s->fd, STR_START(src) + start, (int)len);
	if (sent < 0) FUN_RETURN_NIL;
	FUN_RETURN_INT(start + sent);
}
int fun_tcpRead(Thread* th) { return fun_socketRead(th); }
int fun_tcpWrite(Thread* th) { return fun_socketWrite(th); }
int fun_tcpNoDelay(Thread* th) { STACK_PULL_PNT(th); return 0; }
int fun_tcpListen(Thread* th) FUN_RETURN_NIL
int fun_tcpAccept(Thread* th) FUN_RETURN_NIL
int fun_udpCreate(Thread* th) FUN_RETURN_NIL
int fun_udpSend(Thread* th) FUN_RETURN_NIL
int fun_udpRead(Thread* th) FUN_RETURN_NIL

// _ipByName(buffer, name, workerId): a page can't resolve names, so the "address" is the name
// itself and the relay resolves it when it opens the connection
int fun_ipByName(Thread* th)
{
	LB* name = STACK_PNT(th, 1);
	Buffer* out = (Buffer*)STACK_PNT(th, 2);
	if ((!name) || (!out)) FUN_RETURN_NIL;
	if (bufferAddBin(out, STR_START(name), STR_LENGTH(name))) return EXEC_OM;
	FUN_RETURN_INT(1);
}
int fun_nameByIp(Thread* th) FUN_RETURN_NIL
int fun_hostName(Thread* th) { FUN_RETURN_STR("browser", -1); }

//------------------------------------------------------------------ select
static LINT LastYield = 0;

// _select(sockets, timeoutMs): like the bare-metal polling select, but waiting returns to the
// browser, and a busy program still yields every 16 ms so the page can paint and handle input
int fun_select(Thread* th)
{
	LINT k = 0;
	int timeoutIsNil = STACK_IS_NIL(th, 0);
	LINT timeout = STACK_PULL_INT(th);
	LB* sockets = STACK_PNT(th, 0);
	LINT deadline = timeoutIsNil ? -1 : hwTimeMs() + timeout;

	while (1) {
		LINT now;
		LB* p = sockets;
		webPump();
		k = 0;
		while (p) {
			Socket* s = (Socket*)ARRAY_PNT(p, LIST_VAL);
			if (s && s->fd != INVALID_SOCKET) {
				s->readable = (s->checkReadable && s->checkReadable(s)) ? 1 : 0;
				if (s->selectWrite) s->writable = (s->checkWritable && s->checkWritable(s)) ? 1 : 0;
				if ((s->selectRead && s->readable) || (s->selectWrite && s->writable)) k++;
			}
			p = ARRAY_PNT(p, LIST_NXT);
		}
		now = hwTimeMs();
		if (k || (deadline >= 0 && now >= deadline)) {
			if (now - LastYield >= 16) {
				js_wait(0);
				LastYield = hwTimeMs();
			}
			break;
		}
		{
			LINT wait = (deadline < 0) ? 100 : deadline - now;
			if (wait > 100) wait = 100;
			if (webAudioActive() && wait > 10) wait = 10;
			js_wait((int)wait);
			LastYield = hwTimeMs();
		}
	}
	FUN_RETURN_INT(k);
}

//------------------------------------------------------------------ entry point
int main(int argc, const char** argv)
{
	return start(argc, argv);
}
