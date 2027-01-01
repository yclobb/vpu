import numpy as np, cv2, scenes, when_to_look as W
S='C:/Users/liu98/AppData/Local/Temp/claude/s/465715705052/scratchpad/'
p='../footage/supertux8/st8.mp4'; T,Q,fps=W.sigs(p,0,475,10.)
c=cv2.VideoCapture(p); rows=[]
for t in (99,181,303,459):
    i=round(t*fps); d1=[scenes.dist(Q[j],Q[j-1]) for j in range(i-60,min(i+80,len(Q)))]
    d1s=[scenes.dist(Q[j],Q[j-10]) for j in range(i-60,min(i+80,len(Q)),10)]
    print(t,'max 0.1s step %.3f'%max(d1),'| change over 1 s, every 1 s from -6s:',np.round(d1s,2).tolist())
    r=[]
    for k in (-4,-2,0,2,4,6):
        c.set(1,round((t+k)*30)); f=cv2.resize(c.read()[1],(300,169)); cv2.putText(f,f'{t+k}s',(5,20),0,.6,(0,255,255),2); r.append(f)
    rows.append(np.hstack(r))
cv2.imwrite(S+'fade.png',np.vstack(rows))
a=np.array([scenes.dist(Q[j],Q[j-10]) for j in range(10,len(Q))]); print('1 s change, whole video: median %.3f 95%% %.3f 99%% %.3f'%tuple(np.percentile(a,(50,95,99))))
