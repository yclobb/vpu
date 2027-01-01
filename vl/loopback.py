"""What the laptop is PLAYING (Windows WASAPI loopback, plain ctypes, nothing installed). Not the microphone.
  with Loop() as L: x = L.read()   -> float32 mono at L.sr, everything played since the last read"""
import ctypes, time, numpy as np
from ctypes import POINTER, byref, c_void_p, c_uint32, c_int64, c_float, HRESULT, WINFUNCTYPE, Structure, c_ubyte, c_ushort, c_ulong
ole = ctypes.OleDLL('ole32')
class GUID(Structure):
    _fields_ = [('a', c_ulong), ('b', c_ushort), ('c', c_ushort), ('d', c_ubyte * 8)]
    def __init__(self, s):
        s = s.strip('{}').replace('-', ''); super().__init__(int(s[:8], 16), int(s[8:12], 16), int(s[12:16], 16), (c_ubyte * 8)(*bytes.fromhex(s[16:])))
CLSID_Enum, IID_Enum = GUID('BCDE0395-E52F-467C-8E3D-C4579291692E'), GUID('A95664D2-9614-4F35-A746-DE8DB63617E6')
IID_Client, IID_Capture = GUID('1CB9AD4C-DBFA-4c32-B178-C2F568A703B2'), GUID('C8ADBD64-E71E-48a0-A4DE-185C395CD317')
class WFX(Structure): _fields_ = [('tag', c_ushort), ('ch', c_ushort), ('sr', c_ulong), ('bps', c_ulong), ('align', c_ushort), ('bits', c_ushort), ('cb', c_ushort)]
def call(obj, i, *types):                               # i-th method of a COM interface
    vt = ctypes.cast(ctypes.cast(obj, POINTER(c_void_p))[0], POINTER(c_void_p)); return WINFUNCTYPE(HRESULT, c_void_p, *types)(vt[i])
class Loop:
    def __enter__(self):
        ole.CoInitializeEx(None, 0); en = c_void_p(); ole.CoCreateInstance(byref(CLSID_Enum), None, 23, byref(IID_Enum), byref(en))
        dev = c_void_p(); call(en, 4, c_int64, c_int64, POINTER(c_void_p))(en, 0, 1, byref(dev))            # GetDefaultAudioEndpoint(render, multimedia)
        self.cl = c_void_p(); call(dev, 3, POINTER(GUID), c_uint32, c_void_p, POINTER(c_void_p))(dev, byref(IID_Client), 23, None, byref(self.cl))
        pf = POINTER(WFX)(); call(self.cl, 8, POINTER(POINTER(WFX)))(self.cl, byref(pf)); w = pf.contents; self.sr, self.ch, self.bits, self.align = w.sr, w.ch, w.bits, w.align
        call(self.cl, 3, c_uint32, c_uint32, c_int64, c_int64, POINTER(WFX), c_void_p)(self.cl, 0, 0x00020000, 10_000_000, 0, pf, None)   # shared, LOOPBACK, 1 s buffer
        self.cap = c_void_p(); call(self.cl, 14, POINTER(GUID), POINTER(c_void_p))(self.cl, byref(IID_Capture), byref(self.cap)); call(self.cl, 10)(self.cl); return self
    def read(self):
        o = []; n = c_uint32()
        while True:
            call(self.cap, 5, POINTER(c_uint32))(self.cap, byref(n))                                          # GetNextPacketSize
            if n.value == 0: break
            d = POINTER(c_ubyte)(); fr = c_uint32(); fl = c_uint32(); call(self.cap, 3, POINTER(POINTER(c_ubyte)), POINTER(c_uint32), POINTER(c_uint32), c_void_p, c_void_p)(self.cap, byref(d), byref(fr), byref(fl), None, None)
            k = fr.value * self.align; b = ctypes.string_at(d, k)
            a = np.zeros(fr.value * self.ch, np.float32) if fl.value & 2 else (np.frombuffer(b, np.float32) if self.bits == 32 else np.frombuffer(b, np.int16) / 32768.)
            o.append(a.reshape(-1, self.ch).mean(1)); call(self.cap, 4, c_uint32)(self.cap, fr.value)
        return np.concatenate(o).astype(np.float32) if o else np.zeros(0, np.float32)
    def __exit__(self, *a): call(self.cl, 11)(self.cl)
if __name__ == '__main__':
    with Loop() as L:
        print('format', L.sr, 'Hz', L.ch, 'ch', L.bits, 'bit'); z = time.time(); X = []
        while time.time() - z < 3: time.sleep(.1); X.append(L.read())
        x = np.concatenate(X); print(f'{len(x) / L.sr:.2f} s captured, loudness {20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9):.0f} dBFS')
