"""Glow piece library from Lucas's refs (download (3)): black core, nested glowing frames fading inward, bright centre, soft bloom."""
import sys; sys.path.insert(0,'../../tools'); import gdrender as g
def bloom(O,cx,cy,k,col,op):
    h=10.5*k*.9                                             # quarters overlap a little so no dark seams
    for r,dx,dy in ((0,-1,1),(90,1,1),(180,1,-1),(270,-1,-1)):
        O.append(dict(s='d_gradient_02',x=cx+dx*h,y=cy+dy*h,rot=r,sc=k,base=col,add=1,op=op,z=0.5))
def block(O,cx,cy,sz,col,hot,z=5,centre=True,sx=1,sy=1):
    """sz in blocks; sx/sy stretch for towers. Nested frames + shaded fills darkening inward, bevel centre. Glow hugs the frames."""
    W_,H_=sz*sx,sz*sy
    O.append(dict(s='lightsquare_01_05_color',x=cx,y=cy,sx=W_,sy=H_,base=(0,0,0),z=z))
    for i,(k,fop,c,op) in enumerate(((1.0,.34,hot,1),(.84,.2,col,.95),(.68,.08,col,.7),(.52,.0,col,.4))):
        d=(1-k)*30*sz/2                                        # frames inset by the same units on every side (towers keep even borders)
        fx_=W_-2*d/30; fy_=H_-2*d/30
        if fop: O.append(dict(s='lightsquare_01_05_color',x=cx,y=cy,sx=fx_,sy=fy_,base=col,op=fop,z=z+.05+i*.01))
        O.append(dict(s='lightsquare_02_01',x=cx,y=cy,sx=fx_,sy=fy_,base=c,glow=col if i<2 else None,op=op,z=z+.1+i*.01))
    if centre: O.append(dict(s='lightsquare_03_05_color',x=cx,y=cy,sc=sz*.4,base=col,op=.8,z=z+.2))
def tri(O,cx,cy,sz,col,hot,z=5,rot=0):
    O.append(dict(s='invis_spike_01',x=cx,y=cy,sc=sz*1.08,rot=rot,base=col,op=.35,add=1,z=z-.1))       # halo
    O.append(dict(s='d_ball_08',x=cx,y=cy,sc=sz,rot=rot,base=col,op=.85,z=z))                      # lit fill
    for i,(k,c,op) in enumerate(((.74,(0,0,0),.55),(.5,col,.9),(.3,(0,0,0),.5))):                     # nested: darker, lit, darker toward the middle
        O.append(dict(s='d_ball_08',x=cx,y=cy-(1-k)*9*sz,sc=sz*k,rot=rot,base=c,op=op,z=z+.1+i*.01))
    O.append(dict(s='gdh_spike_01',x=cx,y=cy,sc=sz,rot=rot,base=hot,z=z+.2))                                 # thin hot rim
    O.append(dict(s='gdh_spike_01',x=cx,y=cy-0.26*9*sz,sc=sz*.74,rot=rot,base=col,op=.8,z=z+.2))
# ---- REAL recipe (from Flamewall's data, 12-27): black base cells, additive d_gradient_b_06 strips (16x11 u, bright long edge)
# along each edge facing INWARD (light at the edge fading in), d_gradient_b_02 corners, a line on the edge, faint outward halo.
def edge_strips(O,x0,y0,x1,y1,col,op,z,inset=0,out=False):
    """rectangle x0..x1, y0..y1 (units). inward strips touch the edge from inside (out=True: from outside = halo)."""
    s=-1 if out else 1; d=5.5+inset
    n_=max(1,round((x1-x0)/14)); st=(x1-x0)/n_
    for x in [x0+st*(i+.5) for i in range(n_)]:
        O.append(dict(s='d_gradient_b_06',sx=st/14.5,x=x,y=y1-s*d,rot=180 if not out else 0,base=col,add=1,op=op,z=z))   # top edge
        O.append(dict(s='d_gradient_b_06',sx=st/14.5,x=x,y=y0+s*d,rot=0 if not out else 180,base=col,add=1,op=op,z=z))   # bottom edge
    n_=max(1,round((y1-y0)/14)); st=(y1-y0)/n_
    for y in [y0+st*(i+.5) for i in range(n_)]:
        O.append(dict(s='d_gradient_b_06',sx=st/14.5,x=x0+s*d,y=y,rot=90 if not out else -90,base=col,add=1,op=op,z=z))  # left
        O.append(dict(s='d_gradient_b_06',sx=st/14.5,x=x1-s*d,y=y,rot=-90 if not out else 90,base=col,add=1,op=op,z=z))  # right
def gblock(O,x0,y0,x1,y1,col,hot,z=5,rings=3,line=True,halo=True):
    O.append(dict(s='lightsquare_01_05_color',x=(x0+x1)/2,y=(y0+y1)/2,sx=(x1-x0)/30,sy=(y1-y0)/30,base=(0,0,0),z=z))
    for r in range(rings):                                     # nested light: each ring inset 9 u, dimmer
        i=9*r; edge_strips(O,x0+i,y0+i,x1-i,y1-i,col,(1,.6,.35)[r],z+.1)
        if line and r: O.append(dict(s='lightsquare_02_01',x=(x0+x1)/2,y=(y0+y1)/2,sx=(x1-x0-2*i)/30,sy=(y1-y0-2*i)/30,base=col,op=.6/r,z=z+.2))
    if halo: edge_strips(O,x0,y0,x1,y1,col,.35,z-.1,out=True)
    if line: O.append(dict(s='lightsquare_02_01',x=(x0+x1)/2,y=(y0+y1)/2,sx=(x1-x0)/30,sy=(y1-y0)/30,base=hot,z=z+.3))
def fade(O,x0,x1,y0,y1,z=60):
    """black gradient opaque at y0 fading to clear at y1 (d_gradient_06 is 16x21 u, opaque at its bottom)."""
    O.append(dict(s='d_gradient_06',x=(x0+x1)/2,y=(y0+y1)/2,sx=(x1-x0)/16*1.05,sy=(y1-y0)/21,base=(0,0,0),z=z))
