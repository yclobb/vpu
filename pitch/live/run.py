"""VPU watching mystery.mp4 in real time. Sound lines are let out only when their moment has been reached."""
import sys,time,threading,os
sys.path.insert(0,'C:/Users/liu98/Documents/vpu-public/vpu'); import live_see, live_hear
S=[(t,w) for t,w in live_hear.file_lines('mystery.mp4',60)]; began=time.time(); open('began.txt','w').write(str(began))
def due(t,w): return t+(float(w.split()[1][:-1]) if w.startswith('silence') else 2 if w.startswith('~') else 0)
def ears():
    with open('heard.txt','w') as f:
        for t,w in sorted(S,key=lambda r:due(*r)):
            time.sleep(max(0,began+due(t,w)-time.time())); f.write(f'{t:.1f} {w}\n'); f.flush()
threading.Thread(target=ears,daemon=True).start(); live_see.watch_video('mystery.mp4',60,'see'); time.sleep(1); open('over.txt','w').write('x')
