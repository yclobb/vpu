"""GD cube physics at 1x (OpenGD + gdclone agree: gravity 0.958199, jump/yellow orb 11.180032 per frame, step scaled 0.9,
x 5.77*60*0.9 = 311.58 units/s, fall cap 15). 60 steps/s. Cube = 30x30 box (centre). Units: GD units, y up.
solids: [(x0,y0,x1,y1)] land on top, die on side/bottom hit; hazards: [(x0,y0,x1,y1)] die on overlap;
orbs: [(x,y)] click while overlapping (36x36 box) -> vy=11.18; clicks = set of x positions where the player presses (one press each)."""
G,J,VX,CAP=0.958199,11.180032,5.77*0.9,15.0
def run(start,solids,hazards,orbs,clicks,x_end,trace=False):
    x,y=start; vy=0.; ground=True; used=set(); path=[]; clicks=sorted(clicks); ci=0
    while x<x_end:
        press=False
        while ci<len(clicks) and x>=clicks[ci]: press=True; ci+=1
        if press:
            hit=[i for i,(ox,oy) in enumerate(orbs) if i not in used and abs(ox-x)<33 and abs(oy-y)<33]
            if hit: vy=J; used.add(hit[0]); ground=False
            elif ground: vy=J; ground=False
            else: return dict(ok=False,why=f'press at {x:.0f} hit nothing',path=path,x=x)
        if not ground: vy=max(vy-G*0.9,-CAP)
        nx,ny=x+VX,y+vy*0.9
        ground=False
        for (a,b,c,d) in solids:
            if nx+15>a and nx-15<c:
                if y-15>=d-0.01 and ny-15<=d and vy<=0: ny=d+15; vy=0; ground=True       # land on top
                elif ny-15<d and ny+15>b and not (y-15>=d-0.01): return dict(ok=False,why=f'hit solid side at x {nx:.0f} y {ny:.0f}',path=path,x=nx)
        for (a,b,c,d) in hazards:
            if nx+15>a and nx-15<c and ny+15>b and ny-15<d: return dict(ok=False,why=f'hazard at x {nx:.0f}',path=path,x=nx)
        if ny<-30: return dict(ok=False,why='fell',path=path,x=nx)
        x,y=nx,ny; path.append((x,y,ground))
    return dict(ok=True,path=path,orbs_used=len(used))
