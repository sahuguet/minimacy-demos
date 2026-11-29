// Web Audio backend for system_audio.c (included there by patch_src.py, so AE and the audio
// constants are in scope). The browser can't call back into the VM while it waits, so instead of
// a callback, the select loop calls webAudioPump(): when the browser's queue runs low, it sends
// the slice the program has mixed (AE->playBuffer, 50 ms of 44.1 kHz stereo 16-bit) and asks the
// program for the next one (haudioAckBuffer), exactly as the macOS AudioQueue callback does.
#include <emscripten.h>

EM_JS(void, js_audio_start, (void), { Module.mcyAudioStart(); });
EM_JS(void, js_audio_stop, (void), { Module.mcyAudioStop(); });
EM_JS(void, js_audio_volume, (double v), { Module.mcyAudioVolume(v); });
EM_JS(int, js_audio_need, (void), { return Module.mcyAudioNeed(); });
EM_JS(void, js_audio_push, (const short* p, int n), { Module.mcyAudioPush(HEAP16, Number(p) / 2, n); });

int sysPlayVolume(void) { js_audio_volume(AE->masterVolume); return 0; }
int sysPlayStop(void) { js_audio_stop(); return 0; }
int sysPlayStart(void) { js_audio_start(); sysPlayVolume(); return 0; }
int sysRecStart(int nChannels) { return -1; }	// no microphone
int sysRecStop(void) { return 0; }
int sysAudioInit(void) { return 0; }
void sysAudioClose(void) {}

int webAudioActive(void) { return AE->playing; }
void webAudioPump(void)
{
	if (!AE->playing) return;
	if (!js_audio_need()) return;
	js_audio_push((short*)AE->playBuffer, AUDIO_BUFFER / 2);
	haudioAckBuffer();
}
