import cv2,sys,numpy as np
def m(img):
    img=cv2.resize(img,(900,int(900*img.shape[0]/img.shape[1])),interpolation=cv2.INTER_AREA); v=cv2.cvtColor(img,cv2.COLOR_BGR2HSV)[:,:,2]
    e=cv2.Canny(cv2.cvtColor(img,cv2.COLOR_BGR2GRAY),60,150)
    return dict(dark=(v<40).mean(),mid=((v>=40)&(v<170)).mean(),bright=(v>=170).mean(),edges=e.mean()/255, edge_cells=(cv2.resize(e.astype(np.float32),(18,10),interpolation=cv2.INTER_AREA)>8).mean())
ref=cv2.imread(r'C:/Users/liu98/Documents/vpu/footage/decoframes/'+sys.argv[1]+'.jpg')[234:1100,24:1566]
print('ref ',{k:round(v,3) for k,v in m(ref).items()})
for f in sys.argv[2:]: print(f[:5],{k:round(v,3) for k,v in m(cv2.imread(f)).items()})
