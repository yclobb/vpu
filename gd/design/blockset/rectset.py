"""Rect block set (Lucas 12-27 "last time that was literally a grid"): blocks are free whole-unit rectangles, NOT cell masks.
Proportions + spacing measured from download (3): insets scale with block size (hall 8 u, gate 5 u, small block 4 u ~ 6.5% of
width), frames open at the bottom, one object per edge per line, 45-deg top-corner connectors, one light gradient per edge,
a front block (gate) hides what is behind it (the back block's fill is cut, no lines drawn around it), caps = nested triangles."""
import sys,math; sys.path.insert(0,'../../tools'); import gdrender as g
EDGE=(255,225,255); L=[(255,225,255),(220,130,255),(165,75,245),(120,45,220)]; FILL=(10,2,20); GL=(150,40,255)
def W(v): return int(round(v))
def block(O,x0,y0,x1,y1,n=3,z=0,cut=None,column=False,centre=False):
    w,h=x1-x0,y1-y0; s=max(3,W(w*0.068))                       # line spacing scales with block width (measured ~6.5%)
    def ob(**k): k['x'],k['y']=W(k['x']),W(k['y']); k['z']=k.get('z',0)+z; O.append(k)
    if cut: # fill in up to 3 pieces around the front block (no overlap)
        cx0,cy1,cx1=cut
        for a,b,c,d in ((x0,y0,cx0,y1),(cx1,y0,x1,y1),(cx0,cy1,cx1,y1)):
            if c>a and d>b: ob(s='lightsquare_01_05_color',x=(a+c)/2,y=(b+d)/2,sx=(c-a)/30,sy=(d-b)/30,base=FILL,z=1)
    else: ob(s='lightsquare_01_05_color',x=(x0+x1)/2,y=(y0+y1)/2,sx=w/30,sy=h/30,base=FILL,z=1)
    ob(s='d_gradient_01',x=(x0+x1)/2,y=y1-22,rot=180,sx=w/31,sy=44/21,base=GL,add=1,op=.6,z=2)
    for side in (-1,1):
        xe=x0 if side<0 else x1; ob(s='d_gradient_01',x=xe-side*22,y=(y0+y1)/2,rot=90 if side<0 else -90,sx=h/31,sy=44/21,base=GL,add=1,op=.4,z=2)
    for k in range(n):
        d=k*s; col=L[min(k,3)]; gl=GL if k==0 else None
        ob(s='blockOutline_02',x=(x0+x1)/2,y=y1-1-d,sx=(w-2*d)/30,base=col,glow=gl,z=5-k*.01)
        for xe in (x0+1+d,x1-1-d): ob(s='blockOutline_02',x=xe,y=(y0+y1-d)/2,rot=90,sx=(h-d)/30,base=col,glow=gl,z=5-k*.01)
    D=(n-1)*s
    for sg,xc in ((1,x0),(-1,x1)): ob(s='blockOutline_02',x=xc+sg*D/2,y=y1-D/2,rot=45*sg,sx=D*1.4142/30,base=L[2],z=4.9)
    if column:
        cx=(x0+x1)/2
        for f,op,col in ((.5,.35,GL),(.25,.6,GL),(.08,.95,L[1])): ob(s='lightsquare_01_05_color',x=cx,y=(y0+y1-3*s)/2,sx=w*f/30,sy=(h-3*s)/30,base=col,add=1,op=op,z=3)
        ob(s='lightsquare_01_05_color',x=cx,y=y1-3*s-4,sx=(w-6*s)/30,sy=8/30,base=GL,add=1,op=.8,z=3)          # bright top bar under the frames
    if centre:
        c=min(w,h)*.38; ob(s='lightsquare_03_05_color',x=(x0+x1)/2,y=(y0+y1)/2,sc=c/30,base=L[2],z=3); ob(s='lightsquare_02_01',x=(x0+x1)/2,y=(y0+y1)/2,sc=c/30,base=L[1],z=3.1)
def cap(O,cx,base,w,z=0):
    for f,col in ((1,L[0]),(.68,L[1]),(.42,L[2])):
        O.append(dict(s='colorSpike_01',x=W(cx),y=W(base+w*f/2),sc=w*f/30,base=col,glow=GL if f==1 else None,z=6+z))
    O.append(dict(s='d_ball_08',x=W(cx),y=W(base+w/2),sc=w/30,base=GL,add=1,op=.45,z=5.9+z))
    O.append(dict(s='d_ball_08',x=W(cx),y=W(base+w*.12),sc=w*.24/30,base=(255,120,230),z=6.1+z))
if __name__=='__main__':
    import cv2,numpy as np
    O=[]
    # my arrangement with the measured proportions: hall 120 x 160, gate 58 wide in front (top 30 below hall top),
    # a 60 x 52 keep on the hall's RIGHT shoulder, a big 54-wide cap on the left shoulder, a 40 x 96 annex on the left
    block(O,40,0,160,160,cut=(71,130,129))
    block(O,71,0,129,130,n=4,z=.5,column=True)
    block(O,100,160,160,212,n=3,centre=True)
    block(O,0,0,40,96,n=2)
    cap(O,67,160,54); cap(O,130,212,34); cap(O,20,96,30); cap(O,86,130,18,z=.5); cap(O,114,130,18,z=.5)
    for h in (100,50): O.append(dict(s='d_gradient_06',x=80,y=W(21*h/13/2-h/13),sx=12,sy=h/13,base=(0,0,0),z=100))
    O.append(dict(s='lightsquare_01_05_color',x=80,y=4,sx=6.5,sy=.3,base=(0,0,0),z=101))
    im=g.render(O,170,260,((0,0,0),(0,0,0))); cv2.imwrite('rs.png',im)
    ref=cv2.imread('C:/Users/liu98/Downloads/download (3).jpg'); ref=cv2.resize(ref,(int(ref.shape[1]*im.shape[0]/ref.shape[0]),im.shape[0]))
    cv2.imwrite('cmp_rs.png',np.hstack([ref,np.zeros((im.shape[0],8,3),np.uint8),im])); print(len(O),'objects', all(float(o['x']).is_integer() and float(o['y']).is_integer() for o in O))
