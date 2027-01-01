import sys,itertools; sys.path.insert(0,'../../tools'); import cubesim as c
# route: floor -> jump onto chip A -> jump, yellow orb over the gap -> chip B -> drop to floor end. Spikes in both pits.
FLOOR0=(0,0,180,60); PITL=(180,0,270,30); A=(270,0,390,90); PITM=(390,0,540,30); B=(540,0,630,150); FLOOR1=(630,0,720,90)
solids=[FLOOR0,PITL,A,PITM,B,FLOOR1]
hazards=[(x+11,30,x+19,46) for x in (195,225)]+[(x+11,30,x+19,46) for x in (405,435,465,495)]   # spike hitboxes (~0.27x0.53 block)
ORB=(465,190)
def check(clicks,tr=False): return c.run((15,75),solids,hazards,[ORB],clicks,720)
ok=[]
for j1 in range(90,180,3):
    for j2 in range(270,390,3):
        for j3 in range(400,520,3):
            r=check([j1,j2,j3])
            if r['ok'] and r['orbs_used']==1: ok.append((j1,j2,j3))
print('valid input combos:',len(ok))
if ok:
    for k in range(3): v=sorted({o[k] for o in ok}); print(f' press {k+1}: x {v[0]}..{v[-1]}  window {(v[-1]-v[0]+3)/311.58*1000:.0f} ms')
    import json; best=ok[len(ok)//2]; r=check(list(best)); json.dump(dict(clicks=best,path=r['path'],orb=ORB,solids=solids,hazards=hazards),open('route.json','w'))
    print('chosen',best)
