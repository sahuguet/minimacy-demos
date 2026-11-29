// JavaScript half of the Minimacy web platform (see minimacy_web.c). Included with --pre-js.
// The page sets Module.canvas, and optionally Module.mcyRelay (the WebSocket relay URL),
// Module.mcyOnUiStart(w, h) and Module.print / Module.printErr.

Module.mcyEvents = [];
Module.mcyMods = 0;
Module.mcyRelay = Module.mcyRelay || null;

//---------------------------------------------------------------- waiting
// The VM waits here when it has nothing to do. Any browser event (key, socket data) wakes it.
(function () {
	const channel = new MessageChannel();
	let yieldResolve = null;
	channel.port1.onmessage = () => { const r = yieldResolve; yieldResolve = null; if (r) r(); };
	Module.mcyWake = null;
	Module.mcyWait = (ms) => new Promise((resolve) => {
		if (ms <= 0) { yieldResolve = resolve; channel.port2.postMessage(0); return; }
		let done = false;
		const finish = () => { if (done) return; done = true; Module.mcyWake = null; clearTimeout(timer); resolve(); };
		const timer = setTimeout(finish, ms);
		Module.mcyWake = finish;
	});
})();
Module.mcyPost = (e) => { Module.mcyEvents.push(e); if (Module.mcyWake) Module.mcyWake(); };

//---------------------------------------------------------------- screen
(function () {
	let ctx = null, img = null, d32 = null;
	Module.mcyUiStart = (w, h, title) => {
		const c = Module.canvas;
		c.width = w; c.height = h;
		ctx = c.getContext("2d", { alpha: false });
		img = ctx.createImageData(w, h);
		d32 = new Uint32Array(img.data.buffer);
		if (title) document.title = title;
		if (Module.mcyOnUiStart) Module.mcyOnUiStart(w, h);
	};
	Module.mcyUiStop = () => { if (Module.mcyOnUiStop) Module.mcyOnUiStop(); };
	// copy a region of a Minimacy bitmap (0xAARRGGBB words) to the canvas (RGBA bytes)
	Module.mcyBlit = (heap32, src, stride, x, y, w, h) => {
		if (!img) return;
		const W = img.width;
		for (let j = 0; j < h; j++) {
			let s = src + (y + j) * stride + x;
			let o = (y + j) * W + x;
			for (let i = 0; i < w; i++) {
				const v = heap32[s++];
				d32[o++] = 0xff000000 | ((v & 0xff) << 16) | (v & 0xff00) | ((v >>> 16) & 0xff);
			}
		}
		ctx.putImageData(img, 0, 0, x, y, w, h);
	};
	Module.mcyScreenW = () => window.screen.width;
	Module.mcyScreenH = () => window.screen.height;
})();

//---------------------------------------------------------------- input
(function () {
	// X11 keysyms, which Minimacy uses for keys that aren't characters
	const KEYS = { ArrowLeft: 0xff51, ArrowUp: 0xff52, ArrowRight: 0xff53, ArrowDown: 0xff54,
		Home: 0xff50, End: 0xff57, PageUp: 0xff55, PageDown: 0xff56, Insert: 0xff63, Delete: 0xffff,
		Escape: 27, Enter: 13, Backspace: 8, Tab: 9 };
	for (let i = 1; i <= 12; i++) KEYS["F" + i] = 0xffbe + i - 1;
	const code = (e) => {
		if (KEYS[e.key] !== undefined) return KEYS[e.key];
		if (e.key.length === 1) { const c = e.key.charCodeAt(0); if (c < 256) return c; }
		return 0;
	};
	const mods = (e) => (e.shiftKey ? 1 : 0) | (e.altKey ? 2 : 0) | (e.ctrlKey ? 4 : 0) | (e.metaKey ? 8 : 0);
	const typing = (e) => e.target && (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA" || e.target.tagName === "SELECT");
	window.addEventListener("keydown", (e) => {
		if (typing(e) || e.metaKey) return;
		Module.mcyMods = mods(e);
		const k = code(e);
		if (!k) return;
		e.preventDefault();
		Module.mcyPost([0, k, 0, 0]);
	});
	window.addEventListener("keyup", (e) => {
		if (typing(e) || e.metaKey) return;
		Module.mcyMods = mods(e);
		const k = code(e);
		if (k) Module.mcyPost([1, k, 0, 0]);
	});
	const pos = (e) => {
		const c = Module.canvas, r = c.getBoundingClientRect();
		return [Math.floor((e.clientX - r.left) * c.width / r.width), Math.floor((e.clientY - r.top) * c.height / r.height)];
	};
	Module.mcyAttachMouse = (c) => {
		let buttons = 0;
		c.addEventListener("mousedown", (e) => { const [x, y] = pos(e); buttons = e.button + 1; Module.mcyPost([2, x, y, e.button + 1]); });
		c.addEventListener("mouseup", (e) => { const [x, y] = pos(e); buttons = 0; Module.mcyPost([3, x, y, e.button + 1]); });
		c.addEventListener("mousemove", (e) => { const [x, y] = pos(e); Module.mcyPost([4, x, y, buttons]); });
		c.addEventListener("wheel", (e) => { const [x, y] = pos(e); Module.mcyPost([5, x, y, e.deltaY < 0 ? 10 : -10]); e.preventDefault(); }, { passive: false });
	};
})();

//---------------------------------------------------------------- TCP through the relay
// A page can't open TCP connections. Each one becomes a WebSocket to the relay (serve.py), which
// opens the TCP connection and passes bytes both ways. TLS is done by Minimacy, end to end.
(function () {
	const socks = new Map();
	let nextId = 100;
	const wake = () => { if (Module.mcyWake) Module.mcyWake(); };
	Module.mcyTcpOpen = (host, port) => {
		if (!Module.mcyRelay) return -1;
		const id = nextId++;
		const s = { chunks: [], open: false, closed: false, ws: null };
		try {
			s.ws = new WebSocket(Module.mcyRelay + "?host=" + encodeURIComponent(host) + "&port=" + port);
		} catch (e) { return -1; }
		s.ws.binaryType = "arraybuffer";
		s.ws.onopen = () => { s.open = true; wake(); };
		s.ws.onmessage = (ev) => { s.chunks.push(new Uint8Array(ev.data)); wake(); };
		s.ws.onclose = s.ws.onerror = () => { s.closed = true; wake(); };
		socks.set(id, s);
		if (Module.mcyOnNet) Module.mcyOnNet(host, port);
		return id;
	};
	// bit 1: readable (data or end of stream), bit 2: writable
	Module.mcyTcpState = (id) => {
		const s = socks.get(id);
		if (!s) return 1;
		return ((s.chunks.length || s.closed) ? 1 : 0) | ((s.open && !s.closed && s.ws.bufferedAmount < 1 << 20) ? 2 : 0);
	};
	Module.mcyTcpRead = (id, heap8, dst, max) => {
		const s = socks.get(id);
		if (!s) return -1;
		if (!s.chunks.length) return s.closed ? -1 : 0;
		let n = 0;
		while (s.chunks.length && n < max) {
			const c = s.chunks[0];
			const k = Math.min(c.length, max - n);
			heap8.set(c.subarray(0, k), dst + n);
			n += k;
			if (k === c.length) s.chunks.shift(); else s.chunks[0] = c.subarray(k);
		}
		return n;
	};
	Module.mcyTcpWrite = (id, heap8, src, len) => {
		const s = socks.get(id);
		if (!s || s.closed) return -1;
		if (!s.open) return 0;
		s.ws.send(heap8.slice(src, src + len));
		return len;
	};
	Module.mcyTcpClose = (id) => {
		const s = socks.get(id);
		if (!s) return;
		socks.delete(id);
		try { s.ws.close(); } catch (e) {}
	};
})();

//---------------------------------------------------------------- audio
// Slices of 50 ms (2205 frames of 16-bit stereo at 44.1 kHz) are scheduled back to back, about
// 150 ms ahead of what is playing.
(function () {
	let ac = null, gain = null, next = 0, volume = 1;
	Module.mcyAudioContext = () => {
		if (!ac) {
			ac = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: 44100 });
			gain = ac.createGain();
			gain.connect(ac.destination);
		}
		if (ac.state === "suspended") ac.resume();
		return ac;
	};
	Module.mcyAudioStart = () => { Module.mcyAudioContext(); next = 0; };
	Module.mcyAudioStop = () => { next = 0; };
	Module.mcyAudioVolume = (v) => { volume = v; if (gain) gain.gain.value = v; };
	Module.mcyAudioNeed = () => {
		if (!ac) return 0;
		if (next < ac.currentTime) next = ac.currentTime + 0.05;
		return (next - ac.currentTime) < 0.15 ? 1 : 0;
	};
	Module.mcyAudioPush = (heap16, src, n) => {
		const frames = n >> 1;
		const buf = ac.createBuffer(2, frames, 44100);
		const l = buf.getChannelData(0), r = buf.getChannelData(1);
		for (let i = 0; i < frames; i++) { l[i] = heap16[src + 2 * i] / 32768; r[i] = heap16[src + 2 * i + 1] / 32768; }
		const node = ac.createBufferSource();
		node.buffer = buf;
		node.connect(gain);
		node.start(next);
		next += frames / 44100;
	};
})();
