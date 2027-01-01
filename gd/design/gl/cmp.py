import cv2,numpy as np,sys
d='C:/Users/liu98/Documents/vpu/footage/decoframes/'
a=cv2.resize(cv2.imread(d+'15-27-41.2.jpg')[234:1100,24:1566],(720,405)); b=cv2.resize(cv2.imread('fw.png'),(720,420))[:405]
c=cv2.resize(cv2.imread(d+'15-28-43.7.jpg' if len(sys.argv)<2 else d+sys.argv[1])[234:1100,24:1566],(720,405))
cv2.imwrite('cmp.jpg',np.vstack([np.hstack([a,c]),np.hstack([b,np.zeros_like(b)])]))
