"""Plays the Shorts tab's sound only while its window is in front; silent the moment it isn't. Never touches the system volume, the browser or the mic.
python ears.py [TEST_PID SECONDS]  (test: treat another program's window as the one to be in front)"""
import sys, time, subprocess, ctypes as c, ctypes.wintypes as w
class FMT(c.Structure): _pack_ = 1; _fields_ = [('tag', c.c_uint16), ('ch', c.c_uint16), ('rate', c.c_uint32), ('bps', c.c_uint32), ('align', c.c_uint16), ('bits', c.c_uint16), ('cb', c.c_uint16)]
class HDR(c.Structure): _fields_ = [('data', c.c_char_p), ('n', w.DWORD), ('rec', w.DWORD), ('user', c.c_size_t), ('flags', w.DWORD), ('loops', w.DWORD), ('next', c.c_void_p), ('res', c.c_size_t)]
u, m = c.windll.user32, c.windll.winmm; u.GetForegroundWindow.restype = w.HWND
if len(sys.argv) > 1: pid, end = int(sys.argv[1]), time.time() + float(sys.argv[2])
else:
    q = "(Get-CimInstance Win32_Process -Filter \"Name='chrome.exe'\" | ? { $_.CommandLine -match 'remote-debugging-port=9412' -and $_.CommandLine -notmatch '--type=' }).ProcessId"
    pid, end = int(subprocess.run(['powershell', '-NoProfile', '-Command', q], capture_output=True, text=True, creationflags=0x08000000).stdout.split()[0]), 9e18
def front():
    h = u.GetForegroundWindow(); p = w.DWORD(); u.GetWindowThreadProcessId(w.HWND(h), c.byref(p)); return bool(h) and p.value == pid and not u.IsIconic(w.HWND(h))
dev = c.c_void_p(); f = FMT(1, 1, 22050, 44100, 2, 16, 0); print('speaker open error', m.waveOutOpen(c.byref(dev), c.c_uint(0xFFFFFFFF), c.byref(f), None, None, 0), 'browser pid', pid, flush=True)
def say(s): print(time.strftime('%H:%M:%S'), s, flush=True)
import threading
node = subprocess.Popen(['node', 'ears.mjs'], stdout=subprocess.PIPE, creationflags=0x08000000); on = [False]; live = []; lock = threading.Lock(); sent = [0]
def gate():
    while True:
        now = front() and time.time() < end
        if now != on[0]:
            with lock:
                on[0] = now
                if not now: m.waveOutReset(dev)
            say('SOUND ON' if now else f'muted ({sent[0] / 44100:.1f} s played)')
        time.sleep(.05)
threading.Thread(target=gate, daemon=True).start()
while time.time() < end + 1:
    b = node.stdout.read1(65536)
    if not b: break
    with lock:
        while live and live[0].flags & 1: m.waveOutUnprepareHeader(dev, c.byref(live.pop(0)), c.sizeof(HDR))
        if on[0] and sum(h.n for h in live) < 66150:                       # never more than 1.5 s behind the picture
            if not live: b = bytes(22050) + b                               # half a second of cushion: the page now hands sound over in 0.37 s lumps
            h = HDR(b, len(b)); m.waveOutPrepareHeader(dev, c.byref(h), c.sizeof(HDR)); e = m.waveOutWrite(dev, c.byref(h), c.sizeof(HDR)); live.append(h); sent[0] += 0 if e else len(b)
node.kill()
