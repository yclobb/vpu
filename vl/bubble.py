"""Small thought bubble on top of the screen: shows footage/live/thought.txt, updates itself, fades when the thought is old.
Never takes focus, clicks go through it, and screen capture (so live.py) does not see it.   python bubble.py SECONDS"""
import sys, time, os, ctypes, tkinter as tk
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'footage', 'live', 'thought.txt'); END = time.time() + float(sys.argv[1])
u = ctypes.windll.user32; u.SetProcessDPIAware(); was = u.GetForegroundWindow(); r = tk.Tk(); r.withdraw(); r.overrideredirect(True); r.configure(bg='#15151c')
l = tk.Label(r, text='', fg='#f2f2f5', bg='#15151c', font=('Segoe UI', 13), wraplength=460, justify='left', padx=18, pady=12); l.pack(); r.attributes('-topmost', True); r.attributes('-alpha', .85)
r.update_idletasks(); h = u.GetParent(r.winfo_id()) or r.winfo_id()
u.SetWindowLongW(h, -20, u.GetWindowLongW(h, -20) | 0x08000000 | 0x20 | 0x80 | 0x80000)      # no focus, click-through, not in the taskbar
hid = u.SetWindowDisplayAffinity(h, 0x11); old = [None]
def tick():
    if time.time() > END: r.destroy(); return
    try: s = open(P, encoding='utf-8').read().strip(); age = time.time() - os.path.getmtime(P)
    except OSError: s, age = '', 0
    if s != old[0]: old[0] = s; l.config(text=s); r.update_idletasks(); r.geometry(f'+{r.winfo_screenwidth() - r.winfo_reqwidth() - 40}+40'); u.ShowWindow(h, 8 if s else 0); u.SetWindowPos(h, -1, 0, 0, 0, 0, 0x13)
    if s: u.SetWindowPos(h, -1, 0, 0, 0, 0, 0x13)       # re-assert topmost every tick: a focused topmost fullscreen game (GD) covers it otherwise
    r.attributes('-alpha', .85 if age < 25 else .4); r.after(300, tick)
tick(); r.update(); time.sleep(.2)
if u.GetForegroundWindow() in (h, r.winfo_id()): u.SetForegroundWindow(was)            # Windows hands a new window the focus: give it straight back
time.sleep(.2); print('hidden from capture:', bool(hid), 'shown:', bool(u.IsWindowVisible(h)), 'front:', u.GetForegroundWindow() != h, flush=True); r.mainloop()
