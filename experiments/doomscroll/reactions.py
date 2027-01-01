"""Live reaction window: reads log.tsv and feed.md (which the scroller already writes), changes nothing. Opens without taking focus (from vl/bubble.py)."""
import re, time, ctypes, tkinter as tk
BG, INK, DIM, HOT = '#15151c', '#f2f2f5', '#8d8d9b', '#ff7a1a'; PLAN = 12
u = ctypes.windll.user32; u.SetProcessDPIAware(); was = u.GetForegroundWindow()
r = tk.Tk(); r.withdraw(); r.title('Live reactions'); r.configure(bg=BG); k = r.winfo_fpixels('1i') / 96; W = int(430 * k)
def label(size, col, bold=False, top=0):
    l = tk.Label(r, bg=BG, fg=col, font=('Segoe UI', size, 'bold' if bold else 'normal'), wraplength=W - int(40 * k), justify='left', anchor='w'); l.pack(fill='x', padx=int(20 * k), pady=(int(top * k), 0)); return l
head, now, title = label(10, DIM, top=14), label(15, INK, True, 8), label(10, DIM, top=6)
bar = tk.Canvas(r, height=int(10 * k), bg='#2a2a35', highlightthickness=0); bar.pack(fill='x', padx=int(20 * k), pady=(int(16 * k), 0)); want = label(10, HOT, top=4); old = label(10, DIM, top=14)
def read(f):
    try: return [l for l in open(f, encoding='utf-8').read().splitlines() if l.strip()]
    except OSError: return []
last = [None]
def tick():
    L = [l.split('\t') for l in read('log.tsv')]; L = [l for l in L if len(l) >= 7]; key = len(L)
    if L and key != last[0]:
        last[0] = key; n, at, where, sec, did, w, why = L[-1][:7]; names = re.findall(r'\[(.+?)\]\(http', '\n'.join(l for l in read('feed.md') if f'#{n} [' in l))
        did = {'STAY': 'kept watching', 'SWIPE': 'swiped away', 'BACK': 'went back', 'REWATCH': 'watched it again', 'FEED': 'back to the feed', 'LEAVE': 'LEFT'}.get(did, did.lower())
        over = int(n) - PLAN; head.config(text=f'Video {n}   ·   planned {PLAN}' + (f'   ·   {over} PAST THE PLAN' if over > 0 else ''), fg=HOT if over > 0 else DIM)
        now.config(text=why); title.config(text=f'{at}  {did} after {float(sec):.0f} s' + (f'\n{names[-1]}' if names else ''))
        r.update_idletasks(); bar.delete('all'); bar.create_rectangle(0, 0, bar.winfo_width() * float(w) / 10, 99, fill=HOT, width=0); want.config(text=f'wants the next one: {w} / 10')
        old.config(text='\n'.join(f'#{l[0]}  {l[6][:88]}{"..." if len(l[6]) > 88 else ""}' for l in L[-4:-1][::-1]))
    r.after(500, tick)
r.geometry(f'{W}x{int(470 * k)}+{r.winfo_screenwidth() - W - int(30 * k)}+{int(40 * k)}'); r.update_idletasks(); h = u.GetParent(r.winfo_id()) or r.winfo_id()
r.attributes('-alpha', 1); r.wm_state('normal'); r.update(); tick(); r.update(); last[0] = None; tick()
if u.GetForegroundWindow() == h: u.SetForegroundWindow(was)
print('visible', bool(u.IsWindowVisible(h)), 'took focus', u.GetForegroundWindow() == h, 'hwnd', h, flush=True); r.mainloop()
