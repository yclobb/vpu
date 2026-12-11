import cv2,numpy as np,sys,pickle;sys.path.insert(0,'../attention');import footage,subject_v2 as S
key,t0=sys.argv[1],float(sys.argv[2]);gt=pickle.load(open(f'carlos_gt_{key}.pkl','rb'))
cap=cv2.VideoCapture(footage.CLIPS[key][0]);fps=cap.get(5);fr=[]
for t in np.arange(t0,t0+22,1/30):
  cap.set(1,round(t*fps));ok,f=cap.read();fr.append(cv2.resize(f,(480,300),interpolation=cv2.INTER_AREA))
per=S.find_subject(fr);tiles=[]
for gi,gg in enumerate(gt):
  b=per[gi*3]
  if gg is None or b is None: continue
  if np.hypot(b['x']+b['w']/2-gg[0]-gg[2]/2,b['y']+b['h']/2-gg[1]-gg[3]/2)<=max(gg[2],gg[3]): continue
  v=fr[gi*3].copy();cv2.rectangle(v,(gg[0],gg[1]),(gg[0]+gg[2],gg[1]+gg[3]),(0,255,0),2);cv2.rectangle(v,(b['x'],b['y']),(b['x']+b['w'],b['y']+b['h']),(0,0,255),2)
  tiles.append(cv2.resize(v,(240,150)))
tiles=tiles[::max(1,len(tiles)//12)][:12]
while len(tiles)%4: tiles.append(np.zeros((150,240,3),np.uint8))
cv2.imwrite(f'carlos_wrong_{key}.png',np.vstack([np.hstack(tiles[i:i+4]) for i in range(0,len(tiles),4)]))
