"""download (3)-style neon glow, from objects matched by eye in the zoomed reference:
nested frames (blockOutline_02 lines, open at the bottom) joined by 45-deg corner diagonals (blockOutline_14) = 3D tunnel look;
inward light strips (d_gradient_b_06); pyramid-bevel centre (lightsquare_03_05_color); nested bottom-aligned colorSpike_01
triangles with a small filled core; everything fades to black at the bottom (d_gradient_06)."""
import sys; sys.path.insert(0,'../../tools')
HOT=(245,200,255); COL=(165,55,255); DIM=(90,25,160); CORE=(255,120,220); BASE=(14,3,24)
def line(O,x0,y0,x1,y1,c,op=1,z=5,glow=True):
    import math; L=math.hypot(x1-x0,y1-y0)
    O.append(dict(s='blockOutline_02',x=(x0+x1)/2,y=(y0+y1)/2,rot=-math.degrees(math.atan2(y1-y0,x1-x0)),sx=L/30,base=c,glow=DIM if glow else None,op=op,z=z))
def strips(O,x0,y0,x1,y1,c,op,z):
    for x in [x0+(x1-x0)*(i+.5)/max(1,round((x1-x0)/14)) for i in range(max(1,round((x1-x0)/14)))]:
        O.append(dict(s='d_gradient_b_06',x=x,y=y1-5.5,rot=180,sx=((x1-x0)/max(1,round((x1-x0)/14)))/14.5,base=c,add=1,op=op,z=z))
    for y in [y0+(y1-y0)*(i+.5)/max(1,round((y1-y0)/14)) for i in range(max(1,round((y1-y0)/14)))]:
        st=((y1-y0)/max(1,round((y1-y0)/14)))/14.5
        O.append(dict(s='d_gradient_b_06',x=x0+5.5,y=y,rot=90,sx=st,base=c,add=1,op=op,z=z)); O.append(dict(s='d_gradient_b_06',x=x1-5.5,y=y,rot=-90,sx=st,base=c,add=1,op=op,z=z))
def frame_block(O,x0,y0,x1,y1,n=3,ins=7,z=5,centre=False,fade=0.45):
    O.append(dict(s='lightsquare_01_05_color',x=(x0+x1)/2,y=(y0+y1)/2,sx=(x1-x0)/30,sy=(y1-y0)/30,base=BASE,z=z))
    for k in range(n):
        d=k*ins; a,b,c_,e=x0+d,y0,x1-d,y1-d
        strips(O,a,b,c_,e,COL if k==0 else DIM,(.5,.25,.15,.1)[min(k,3)],z+.05)
        col=HOT if k==0 else (COL if k==1 else DIM); op=(1,.9,.7,.55)[min(k,3)]; gl=k<2
        line(O,a,e,c_,e,col,op,z+.2,glow=gl); line(O,a,b,a,e,col,op,z+.2,glow=gl); line(O,c_,b,c_,e,col,op,z+.2,glow=gl)
        if k+1<n:                                                    # 45-degree connectors at the top corners: the tunnel/3D look
            line(O,a,e,a+ins,e-ins,DIM,.8,z+.15,glow=False); line(O,c_,e,c_-ins,e-ins,DIM,.8,z+.15,glow=False)
    if centre:
        cx,cy=(x0+x1)/2,(y0+y1)/2; s=min(x1-x0,y1-y0)/30*.42
        O.append(dict(s='lightsquare_03_05_color',x=cx,y=cy,sc=s,base=COL,z=z+.3)); O.append(dict(s='lightsquare_02_01',x=cx,y=cy,sc=s*1.05,base=HOT,op=.7,z=z+.31))
    if fade: O.append(dict(s='d_gradient_06',x=(x0+x1)/2,y=y0+(y1-y0)*fade/2+2,sx=(x1-x0)/15.5+.3,sy=(y1-y0)*fade/13,base=(0,0,0),z=z+.9))
def gate(O,x0,y0,x1,y1,z=6):
    frame_block(O,x0,y0,x1,y1,n=3,ins=6,z=z,fade=.5)
    O.append(dict(s='lightsquare_01_05_color',x=(x0+x1)/2,y=y1-8,sx=(x1-x0-12)/30,sy=.28,base=COL,op=.9,z=z+.25))     # bright top bar
    O.append(dict(s='lightsquare_01_05_color',x=(x0+x1)/2,y=y1-8,sx=(x1-x0-12)/30,sy=.1,base=HOT,z=z+.26))
    cx=(x0+x1)/2
    for w,op in ((.5,.35),(.25,.6),(.08,1)): O.append(dict(s='lightsquare_01_05_color',x=cx,y=(y0+y1-16)/2,sx=w,sy=(y1-y0-16)/30,base=COL if w>.1 else HOT,add=1,op=op,z=z+.24))  # glowing centre column
def tri(O,cx,base,sz,z=6):
    for k,(f,c,op) in enumerate(((1,HOT,1),(.68,COL,.95),(.42,COL,.8))):
        s=sz*f; O.append(dict(s='colorSpike_01',x=cx,y=base+15*s,sc=s,base=c,glow=COL,op=op,z=z+k*.01))
    O.append(dict(s='d_ball_08',x=cx,y=base+15*sz*.2,sc=sz*.22,base=CORE,z=z+.05))
    O.append(dict(s='d_ball_08',x=cx,y=base+15*sz*.95,sc=sz*1.0,base=COL,add=1,op=.18,z=z-.1))    # faint lit fill

def ground_fade(O,x0,x1,h,z=100):
    """one black fade over every structure's base (top layer), like the refs sinking into the dark"""
    sy=h/13; O.append(dict(s='d_gradient_06',x=(x0+x1)/2,y=21*sy/2-1*sy,sx=(x1-x0)/15.5+.5,sy=sy,base=(0,0,0),z=z))   # ink = bottom 13 of 21 u; opaque end at y=0
    O.append(dict(s='lightsquare_01_05_color',x=(x0+x1)/2,y=2,sx=(x1-x0)/30+.2,sy=.2,base=(0,0,0),z=z))
