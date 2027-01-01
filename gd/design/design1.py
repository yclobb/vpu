import sys,random,cv2; sys.path.insert(0,'../tools'); import gdrender as g; from masses import mass
from shapely.geometry import Polygon,Point
W,H=720,420; CY=(0,220,255); MG=(255,60,200); random.seed(3)
ground=[(0,0),(0,90),(150,90),(210,150),(300,150),(300,90),(390,90),(390,60),(480,60),(540,120),(600,120),(600,90),(720,90),(720,0)]
ceil=[(0,420),(0,330),(90,330),(150,270),(240,270),(240,300),(330,300),(390,360),(510,360),(510,300),(570,300),(630,360),(720,360),(720,420)]
plat=[(330,210),(450,210),(450,180),(420,150),(360,150),(330,180)]
O=[]
for x0,y0,x1,y1 in [(30,90,90,330),(240,150,300,270),(660,90,720,360)]:          # background towers, dim
    O+=mass([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],fill=(25,15,60),line=(90,60,200),glow=False,z=1,thick=False,line_op=.6)
O.append(dict(s='blade_01',x=600,y=215,sc=1.5,quad=1,base=MG,glow=MG,z=2)); O.append(dict(s='d_cartwheel_01',x=600,y=215,sc=1.2,quad=1,base=(20,10,40),z=2.1))
air=Polygon(ground).union(Polygon(ceil)).union(Polygon(plat))
n=0
while n<22:                                                                        # glow dots in open air
    x,y=random.uniform(10,710),random.uniform(10,410)
    if air.buffer(8).contains(Point(x,y)): continue
    O.append(dict(s='d_ball_02',x=x,y=y,sc=random.choice([.15,.2,.3]),base=CY,op=.7,add=1,z=1.5)); n+=1
for m in (ground,ceil): O+=mass(m,line=CY,tex='d_square_02')
O+=mass(plat,line=CY)
import gdrender as _g; ch=_g.sprite('chain_01').shape[0]/2
for cx,top in ((345,315),(435,360)):
    y=210
    while y<top: O.append(dict(s='chain_01',x=cx,y=y+ch/2,base=CY,op=.8,z=3)); y+=ch
for x in (405,435,465): O.append(dict(s='spike_01',x=x,y=75,base=CY,glow=CY,z=5))
O.append(dict(s='ring_01',x=435,y=120,base=(255,230,0),glow=(255,200,0),z=6))
img=g.render(O,W,H,((40,10,70),(5,5,25)))
cv2.imwrite(sys.argv[1] if len(sys.argv)>1 else 'design1.png',img); print('objects:',len(O))
