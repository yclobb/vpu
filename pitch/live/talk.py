"""say something (logged with the video's clock), then wait for new notes and print them"""
import sys,time,os
now=lambda:time.time()-float(open('began.txt').read())
if len(sys.argv)>1 and sys.argv[1]: open('said.txt','a',encoding='utf-8').write(f'{now():.1f}\t{sys.argv[1]}\n')
p='seen_so_far.txt'; a0,b0=map(int,open(p).read().split()) if os.path.exists(p) else (0,0); end=time.time()+9
R=lambda f:[l.strip() for l in open(f,encoding='utf-8')] if os.path.exists(f) else []
while True:
    a,b=R('see/events.txt'),R('heard.txt')
    if len(a)>a0 or time.time()>end or os.path.exists('over.txt'): break
    time.sleep(.05)
open(p,'w').write(f'{len(a)} {len(b)}'); print(f'[{now():.1f} s] SAW',a[a0:],'HEARD',b[b0:],'OVER' if os.path.exists('over.txt') else '')
