"""Top-down 2D rail artwork for the board."""
import pygame as pg


def draw_rail(game, surface, glow, x, y):
    p = game.project
    h = game.WALL_H
    limits = (0, .28, .72, 1)
    directions = ((0,-1),(1,0),(0,1),(-1,0))
    arms = [((x+dx,y+dy) in game.walls) for dx,dy in directions]
    occupied = {(1,1)}
    for enabled, cell in zip(arms, ((1,0),(2,1),(1,2),(0,1))):
        if enabled:
            occupied.add(cell)

    def filled(i,j):
        if 0 <= i < 3 and 0 <= j < 3:
            return (i,j) in occupied
        if j == 1 and i == -1: return arms[3]
        if j == 1 and i == 3: return arms[1]
        if i == 1 and j == -1: return arms[0]
        if i == 1 and j == 3: return arms[2]
        return False

    def poly(color, points):
        pg.draw.polygon(surface,color,[(round(a),round(b)) for a,b in points])

    def stroke(color,a,b,width=1,target=surface):
        pg.draw.line(target,color,tuple(map(round,a)),tuple(map(round,b)),width)

    def rect(a,b,c,d,z):
        return [p(a,b,z),p(c,b,z),p(c,d,z),p(a,d,z)]

    cells=[]
    fronts={}
    sides=[]
    backs=[]
    for i,j in sorted(occupied):
        a,b=x+limits[i],y+limits[j]
        c,d=x+limits[i+1],y+limits[j+1]
        cells.append((a,b,c,d))
        # A small contact shadow keeps the rail grounded.
        base=rect(a,b,c,d,0)
        poly((3,8,12,95),[(u+4,v+6) for u,v in base])
        if not filled(i,j+1):
            fronts.setdefault(d,[]).append((a,c))
        if not filled(i-1,j): sides.append((p(a,b,h),p(a,d,h)))
        if not filled(i+1,j): sides.append((p(c,b,h),p(c,d,h)))
        if not filled(i,j-1): backs.append((p(a,b,h),p(c,b,h)))

    for yy, spans in fronts.items():
        merged=[]
        for a,c in sorted(spans):
            if merged and abs(merged[-1][1]-a)<.001:
                merged[-1]=(merged[-1][0],c)
            else:
                merged.append((a,c))
        for a,c in merged:
            # Upright front face, with a recessed luminous strip.
            for k in range(10):
                z0=h*(1-k/10)
                z1=h*(1-(k+1)/10)
                color=tuple(round(v+(w-v)*k/10) for v,w in zip((52,72,84),(12,22,29)))
                poly(color,[p(a,yy,z0),p(c,yy,z0),p(c,yy,z1),p(a,yy,z1)])
            stroke((10,19,25),p(a,yy,0),p(c,yy,0),2)
            if c-a > .22:
                pad=min(.10,(c-a)*.18)
                u,v=p(a+pad,yy,h*.50),p(c-pad,yy,h*.50)
                stroke((7,20,27),u,v,7)
                stroke((23,94,112),u,v,5)
                stroke((62,225,247),u,v,2)
                stroke((120,247,255),u,v,1,glow)

    # Flat top plates and their bevels.
    for a,b,c,d in cells:
        poly((54,70,81),rect(a,b,c,d,h))
    for a,b,c,d in cells:
        # Subtle brushed-metal highlight across each strip.
        for k in range(5):
            v0=b+(d-b)*k/5
            v1=b+(d-b)*(k+1)/5
            col=(67-k*2,84-k*2,96-k*2)
            poly(col,rect(a,v0,c,v1,h))
    for a,b in backs:
        stroke((104,126,139),a,b,1)
    for a,b in sides:
        stroke((26,41,50),a,b,2)
        stroke((71,102,116),a,b,1)

    # A narrow cyan inlay follows vertical rails on their top surface.
    if arms[0] or arms[2]:
        xx=x+.5
        lo=y if arms[0] else y+.34
        hi=y+1 if arms[2] else y+.66
        stroke((13,33,42),p(xx,lo,h+1),p(xx,hi,h+1),4)
        stroke((46,182,208),p(xx,lo+.04,h+2),p(xx,hi-.04,h+2),2)

    # Small corner couplers are clearly separated from the rail.
    if sum(arms) != 2 or (arms[0] and arms[1]) or (arms[1] and arms[2]) or (arms[2] and arms[3]) or (arms[3] and arms[0]):
        cap=rect(x+.30,y+.30,x+.70,y+.70,h+2)
        poly((83,102,114),cap)
        pg.draw.lines(surface,(31,46,56),True,[tuple(map(round,q)) for q in cap],1)
        stroke((126,145,156),cap[0],cap[1],1)
