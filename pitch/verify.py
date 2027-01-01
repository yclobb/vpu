import av,numpy as np
from PIL import Image
P='vpu-film-v3.mp4'; want=[3.5,16,22,30,41,50,63.5,66,74.8,130.5,136]; g=[]; blank=worst=0
for f in av.open(P).decode(video=0):
    b=f.to_ndarray(format='gray')[::8,::8].min()>225; blank=blank+1 if b else 0; worst=max(worst,blank); last=f.time
    if want and f.time>=want[0]: g.append(f.to_image().resize((960,540))); want.pop(0)
x=np.concatenate([f.to_ndarray()[0] for f in av.open(P).decode(audio=0)]); sr=44100
print('length',round(last,1),'| sound',len(x)/sr,'peak',round(float(abs(x).max()),2),'| longest blank',round(worst/30,2),'s')
print('loudness per 10 s',[round(float(20*np.log10(np.sqrt((x[i:i+sr*10]**2).mean())+1e-9))) for i in range(0,len(x)-sr,sr*10)])
S=Image.new('RGB',(1930,6*550))
for i,im in enumerate(g): S.paste(im,(i%2*970,i//2*550))
S.save('final_check.png')
