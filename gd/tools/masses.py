"""Turn grid polygons (vertices on the 30-unit grid, edges axis-aligned or 45 deg) into GD objects like a creator places them:
solid fill blocks/slopes, edge lines on the outline, optional cheap interior texture."""
from shapely.geometry import Polygon,Point
def mass(poly,fill=(0,0,0),line=(0,220,255),glow=True,z=4,thick=True,tex=None,texop=.12,line_op=1):
    P=Polygon(poly); objs=[]; xs=[p[0] for p in poly]; ys=[p[1] for p in poly]
    for cx in range(int(min(xs)),int(max(xs)),30):
        for cy in range(int(min(ys)),int(max(ys)),30):
            q=[Point(cx+15,cy+25).within(P),Point(cx+25,cy+15).within(P),Point(cx+15,cy+5).within(P),Point(cx+5,cy+15).within(P)]  # top,right,bottom,left
            n=sum(q)
            if n==4:
                objs.append(dict(s='lightsquare_01_05_color',x=cx+15,y=cy+15,base=fill,z=z))
                if tex and P.buffer(-31).contains(Point(cx+15,cy+15)):
                    objs.append(dict(s=tex,x=cx+15,y=cy+15,base=line,op=texop,z=z+.1))
            elif n==2:
                t,r,b,l=q   # lighttriangle_01_02 fills bottom-right
                fx=1 if (l and not r) else 0; fy=1 if (t and not b) else 0
                objs.append(dict(s='lighttriangle_01_02_color',x=cx+15,y=cy+15,base=fill,fx=fx,fy=fy,z=z))
    if line is None: return objs                                  # fill only (the caller draws its own outline)
    spr='blockOutlineThick_01' if thick else 'blockOutline_02'
    for (x0,y0),(x1,y1) in zip(poly,poly[1:]+poly[:1]):
        L=max(abs(x1-x0),abs(y1-y0)); steps=int(L//30)
        for i in range(steps):
            ax=x0+(x1-x0)*(i+.5)/steps; ay=y0+(y1-y0)*(i+.5)/steps
            if x0==x1: rot,sc=90,1
            elif y0==y1: rot,sc=0,1
            else: rot=-45 if (x1-x0)*(y1-y0)>0 else 45; sc=1.414
            objs.append(dict(s=spr,x=ax,y=ay,rot=rot,sc=sc,base=line,glow=line if glow else None,op=line_op,z=z+.5))
    return objs

import math,random
def thorns(poly,col=(0,0,0),z=4.2,step=70,seed=1,min_len=60):
    """rough spiky edges: d_spikes strips along each outward edge (the ground-spike deco Lucas named)."""
    P=Polygon(poly); R=random.Random(seed); out=[]
    for (x0,y0),(x1,y1) in zip(poly,poly[1:]+poly[:1]):
        L=math.hypot(x1-x0,y1-y0)
        if L<min_len: continue
        ux,uy=(x1-x0)/L,(y1-y0)/L; nx,ny=uy,-ux
        mx,my=(x0+x1)/2,(y0+y1)/2
        if P.contains(Point(mx+nx*3,my+ny*3)): nx,ny=-nx,-ny
        if not (0<=mx+nx*20<=10000): pass
        rot=math.degrees(math.atan2(nx,ny)); k=int(L//step)+1
        for i in range(k):
            t=(i+.5)/k*L+R.uniform(-10,10); sc=R.uniform(.45,.8); v=R.choice(['d_spikes_01','d_spikes_02','d_spikes_03'])
            h={'d_spikes_01':42,'d_spikes_02':37,'d_spikes_03':30}[v]*sc
            out.append(dict(s=v,x=x0+ux*t+nx*(h/2-6),y=y0+uy*t+ny*(h/2-6),rot=rot,sc=sc,fx=R.random()<.5,base=col,z=z))
    return out

def contour(poly,inset,col,op=.6,z=4.3,spr='blockOutline_02'):
    """thin line along the polygon inset by `inset` units (cheap interior detail); one scaled line object per segment."""
    from shapely.geometry import Polygon as _P
    g=_P(poly).buffer(-inset,join_style=2); out=[]
    if g.is_empty: return out
    for part in getattr(g,'geoms',[g]):
        c=list(part.exterior.coords)
        for (x0,y0),(x1,y1) in zip(c,c[1:]):
            L=math.hypot(x1-x0,y1-y0)
            if L<4: continue
            out.append(dict(s=spr,x=(x0+x1)/2,y=(y0+y1)/2,rot=-math.degrees(math.atan2(y1-y0,x1-x0)),sx=L/30,base=col,op=op,z=z))
    return out
def debris(poly,col_line,n=14,seed=1,z=4.25):
    """chunky rocks along the inside of the edges: rotated black squares/triangles with a thin outline."""
    P=Polygon(poly); R=random.Random(seed); ring=P.exterior; out=[]
    for i in range(n):
        p=ring.interpolate(R.uniform(0,ring.length)); q=P.buffer(-8).exterior.interpolate(P.buffer(-8).exterior.project(p))
        x,y=q.x,q.y; r=R.uniform(0,90); sc=R.uniform(.35,.6); tri=R.random()<.4
        out+=[dict(s='lighttriangle_01_02_color' if tri else 'lightsquare_01_05_color',x=x,y=y,rot=r,sc=sc,base=(0,0,0),z=z),
              dict(s='blockOutline_14' if tri else 'blockOutline_01',x=x,y=y,rot=r,sc=sc,base=col_line,op=.9,z=z+.01)]
    return out
