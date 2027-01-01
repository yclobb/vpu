import cv2,sys,numpy as np
mine=cv2.imread(sys.argv[1]); ref=cv2.imread(r'C:/Users/liu98/Documents/vpu/footage/decoframes/'+sys.argv[2]+'.jpg')[234:1100,24:1566]
w=900; f=lambda a: cv2.resize(a,(w,int(w*a.shape[0]/a.shape[1])),interpolation=cv2.INTER_AREA)
a,b=f(ref),f(mine); h=max(a.shape[0],b.shape[0]); pad=lambda x: cv2.copyMakeBorder(x,0,h-x.shape[0],0,0,0)
cv2.imwrite(sys.argv[3],np.hstack([pad(a),np.zeros((h,10,3),np.uint8),pad(b)]))
