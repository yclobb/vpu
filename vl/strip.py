import sys,pickle,cv2,numpy as np
from eval_trackers import Lazy
S='C:/Users/liu98/AppData/Local/Temp/claude/s/465715705052/scratchpad/'
d=pickle.load(open(S+'general.pkl','rb'))
def strip(name,ts,out,labs=(('VitTrack',(255,120,0)),('rules+bg',(255,0,255)))):
    r=d[name]; fr=Lazy(r['path'],r['t0'],r['t1'],30.0); T=[]
    b=r['marks'][0][1]; w,h=(b[2]-b[0])//2,(b[3]-b[1])//2
    for t in ts:
        i=min(len(fr)-1,round((t-r['t0'])*30)); im=fr[i].copy()
        for lab,c in labs:
            x,y=r['runs'][lab][0][i]; cv2.rectangle(im,(int(x-w),int(y-h)),(int(x+w),int(y+h)),c,2); cv2.circle(im,(int(x),int(y)),4,c,-1)
        cv2.putText(im,f'{t:.1f}s',(6,20),0,.6,(0,255,255),2); T.append(im)
    while len(T)%4: T.append(np.zeros_like(T[0]))
    cv2.imwrite(S+out,np.vstack([np.hstack(T[k:k+4]) for k in range(0,len(T),4)]))
    print(name,'relocks',[(round(r['t0']+i/30,1),k) for i,k in r['runs']['rules+bg'][1]][:20])
    print('camera px per 0.1 s:',np.abs(np.diff(r['cam'][::3],axis=0)).round(0).astype(int).tolist()[:45])
strip('GTA6',[1.5,2,2.4,2.7,3,3.3,3.6,4.5,6,9,13.5,19.5],'gta_why.png')
