"""Render a list of GD objects with RobTop's own HD sprites (local only).  1 GD unit = 2 px (HD, 30 units = 1 block = 60 px).
obj: dict(s=sprite name w/o _001.png, x, y (unit centre, y up), rot (deg, clockwise), fx, fy, sc, base=(r,g,b), detail=(r,g,b) or None,
          op (0-1), add (additive blending), glow=(r,g,b) or None, z)."""
import cv2,numpy as np,plistlib,re,os,functools
GD=r'C:/Program Files (x86)/Steam/steamapps/common/Geometry Dash/Resources'
def _sheet(name):
    pl=plistlib.load(open(f'{GD}/{name}-hd.plist','rb')); img=cv2.imread(f'{GD}/{name}-hd.png',-1); return pl['frames'],img
SHEETS={n:_sheet(n) for n in ['GJ_GameSheet','GJ_GameSheet02','GJ_GameSheet03','GJ_GameSheetGlow']}
nums=lambda s:[float(v) for v in re.findall(r'-?\d+\.?\d*',s)]
SYNTH={}
def _synth_circle_glow(px=120):
    """object 1886 'circle glow': no sprite file exists (objframes maps it to emptyFrame); INFERRED from placement stats
    (rotation-agnostic, small scales) as a soft radial falloff, white so the colour channel tints it. Size 60 u (guess)."""
    yy,xx=np.mgrid[:px,:px]; r=np.hypot(yy-(px-1)/2,xx-(px-1)/2)/(px/2); a=np.clip(1-r,0,1)**2
    c=np.zeros((px,px,4),np.uint8); c[...,:3]=255; c[...,3]=(a*255).astype(np.uint8); return c
SYNTH['glow_circle_1886']=_synth_circle_glow
@functools.lru_cache(None)
def sprite(name):
    """-> (BGRA image in source-size canvas (untrimmed), so its centre = object centre) or None"""
    if name in SYNTH: return SYNTH[name]()
    for sh,(fr,img) in SHEETS.items():
        f=fr.get(name+'_001.png')
        if f is None: continue
        x,y,w,h=map(int,nums(f['textureRect'])); ox,oy=nums(f['spriteOffset']); sw,sh_=map(int,nums(f['spriteSourceSize']))
        if f.get('textureRotated'): t=img[y:y+w,x:x+h]; t=cv2.rotate(t,cv2.ROTATE_90_COUNTERCLOCKWISE)
        else: t=img[y:y+h,x:x+w]
        S=max(sw,w)+2,max(sh_,h)+2; c=np.zeros((S[1],S[0],4),np.uint8)
        cx=S[0]/2+ox-w/2; cy=S[1]/2-oy-h/2; cx,cy=int(round(cx)),int(round(cy)); c[cy:cy+h,cx:cx+w]=t
        return c
    return None
def _blit(canvas,spr,x,y,rot,fx,fy,sc,col,op,add,sx=1,sy=1):
    s=spr.astype(np.float32)/255.
    if fx: s=s[:,::-1]
    if fy: s=s[::-1]
    if sx!=1 or sy!=1: s=cv2.resize(s,(max(1,int(s.shape[1]*sx)),max(1,int(s.shape[0]*sy))),interpolation=cv2.INTER_LINEAR)
    h,w=s.shape[:2]; D=int(np.ceil(np.hypot(w,h)*sc))+2
    M=cv2.getRotationMatrix2D((w/2,h/2),-rot,sc); M[0,2]+=D/2-w/2; M[1,2]+=D/2-h/2
    r=cv2.warpAffine(s,M,(D,D),flags=cv2.INTER_LINEAR,borderValue=(0,0,0,0))
    H,W=canvas.shape[:2]; px,py=int(round(x*2-D/2)),int(round(H-y*2-D/2))
    x0,y0,x1,y1=max(px,0),max(py,0),min(px+D,W),min(py+D,H)
    if x0>=x1 or y0>=y1: return
    r=r[y0-py:y1-py,x0-px:x1-px]; a=r[:,:,3:4]*op; rgb=r[:,:,:3]*np.array(col[::-1],np.float32)/255.
    dst=canvas[y0:y1,x0:x1]
    canvas[y0:y1,x0:x1]=dst+rgb*a if add else dst*(1-a)+rgb*a
def render(objs,W,H,bg=((10,10,10),(10,10,10))):
    """W,H in GD units. bg = (top colour, bottom colour) RGB gradient."""
    c=np.zeros((H*2,W*2,3),np.float32); t=np.linspace(0,1,H*2)[:,None,None]
    c[:]=(np.array(bg[0][::-1])*(1-t)+np.array(bg[1][::-1])*t)/255.
    for o in sorted(objs,key=lambda o:o.get('z',0)):
        a=dict(x=o['x'],y=o['y'],rot=o.get('rot',0),fx=o.get('fx',0),fy=o.get('fy',0),sc=o.get('sc',1),op=o.get('op',1),sx=o.get('sx',1),sy=o.get('sy',1))
        flips=[(0,0),(1,0),(0,1),(1,1)] if o.get('quad') else [(0,0)]   # quarter-sprite objects: GD mirrors the quarter 4x
        for qx,qy in flips:
            b={**a,'fx':a['fx']^qx,'fy':a['fy']^qy}
            if o.get('glow') is not None:
                gs=sprite(o['s']+'_glow')
                if gs is not None and o['s'].startswith('blockOutline'):          # line pieces: centre the glow on the line (sheet offset displaces it)
                    ys,xs=np.where(gs[:,:,3]>8)
                    if len(xs):
                        t=gs[ys.min():ys.max()+1,xs.min():xs.max()+1]; base=sprite(o['s']); c2=np.zeros((max(t.shape[0],base.shape[0]),max(t.shape[1],base.shape[1]),4),np.uint8)
                        oy,ox=(c2.shape[0]-t.shape[0])//2,(c2.shape[1]-t.shape[1])//2; c2[oy:oy+t.shape[0],ox:ox+t.shape[1]]=t; gs=c2
                if gs is not None: _blit(c,gs,col=o['glow'],add=True,**{**b,'op':b['op']*o.get('glowop',1.0)})
            s=sprite(o['s'])
            if s is not None: _blit(c,s,col=o.get('base',(255,255,255)),add=o.get('add',0),**b)
            if o.get('detail') is not None:
                d=sprite(o['s']+'_color')
                if d is not None: _blit(c,d,col=o['detail'],add=o.get('add',0),**b)
    return (np.clip(c,0,1)*255).astype(np.uint8)
