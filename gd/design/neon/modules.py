"""Modules lifted from real glow data (relative object lists), recoloured; my own layouts assemble them."""
import sys,runpy,pickle; sys.path.insert(0,'../../tools')
def lift(level,x0,box,name):
    sys.argv=['render_slice.py',level,str(x0),'720','420','_m.png','auto','1010']
    ns=runpy.run_path('../../levels/render_slice.py'); O=ns['O']
    bx0,by0,bx1,by1=box
    m=[dict(o,x=o['x']-bx0,y=o['y']-by0) for o in O if bx0<=o['x']<=bx1 and by0<=o['y']<=by1]
    pickle.dump(m,open(name+'.mod','wb')); return m
def place(O,mod,x,y,recol):
    for o in mod:
        c=dict(o,x=o['x']+x,y=o['y']+y); c['base']=recol.get(o['base'],o['base'])
        if 'detail' in c: c['detail']=recol.get(c['detail'],c['detail'])
        O.append(c)
