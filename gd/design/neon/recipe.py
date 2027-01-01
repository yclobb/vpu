"""Glow structure from the REAL recipe measured in Prismatic Haze (pillar at x 15930, 51 objects), not guessed:
z order: coloured ADD d_gradient_01 per cell (light from one side) -> black d_gradient shadows op .75 on outer edges/corners
-> ADD lightsquare_02_05 grid texture -> translucent black square_05 over each cell + thin blockOutline lines
-> faint grey ADD d_gradient_c highlights at top edges/tips -> big black d_gradient_c_01 (x2) vignettes at the sides."""
def structure(O,cells,light,grid,hi,line=(77,78,78),tips=()):
    S=set(cells)
    for (i,j) in cells:
        x,y=i*30+15,j*30+15
        O.append(dict(s='d_gradient_01',x=x+(-6 if i%2 else 6),y=y,rot=90 if i%2 else -90,base=light,add=1,z=300000))   # light from the column's outer side
        O.append(dict(s='lightsquare_02_05_color',x=x,y=y,base=grid,add=1,z=400000))
        O.append(dict(s='square_05',x=x,y=y,base=(0,0,0),z=450000))
        O.append(dict(s='blockOutline_03',x=x,y=y,base=line if (i+j)%2 else (0,0,0),z=450001))
        if (i-1,j) not in S: O.append(dict(s='d_gradient_01',x=x-10,y=y,rot=-90,base=(0,0,0),op=.75,z=350000))        # shadow on outer left edge
        if (i+1,j) not in S: O.append(dict(s='d_gradient_01',x=x+10,y=y,rot=90,base=(0,0,0),op=.75,z=350000))
        if (i,j+1) not in S:                                                                                        # top edge: highlight
            O.append(dict(s='d_gradient_c_02',x=x,y=y,base=hi,add=1,z=700009))
            O.append(dict(s='blockOutline_02',x=x,y=y+15,rot=0,base=line,z=450002))
    xs=[i for i,j in cells]; ys=[j for i,j in cells]
    for side,xx in ((-1,min(xs)*30),(1,(max(xs)+1)*30)):                                                           # side vignettes on top
        O.append(dict(s='d_gradient_c_01',x=xx,y=(min(ys)*30+(max(ys)+1)*30)/2,rot=90*side,sx=2,sy=2,base=(0,0,0),z=750009))
    for (cx,cy,sz) in tips:                                                                                          # triangle caps
        O.append(dict(s='d_ball_08',x=cx,y=cy,sc=sz,base=light,add=1,z=300000))
        O.append(dict(s='d_ball_08',x=cx,y=cy-3*sz,sc=sz*.7,base=(0,0,0),op=.6,z=450000))
        O.append(dict(s='gdh_spike_01',x=cx,y=cy,sc=sz,base=line,z=450002))
        O.append(dict(s='d_gradient_c_05',x=cx,y=cy+6*sz,rot=135,base=hi,add=1,z=700009)); O.append(dict(s='d_gradient_c_05',x=cx,y=cy+6*sz,rot=-135,base=hi,add=1,z=700009))
