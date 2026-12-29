"""Native-pixel renderer for resizable and 1080p game windows."""
import math
import pygame as pg
from robot_pod import pose, draw_eyes, ROBOT_SIZE, CRATE_SIZE

CYAN=(72,232,255)
GREEN=(56,255,148)
AMBER=(255,168,46)
DIM=(118,154,170)
WHITE=(224,246,255)


class HDRenderer:
    def __init__(self):
        self.size=None
        self.cache={}
        self.board_key=None
        self.floor=None
        self.back=None
        self.side_key=None
        self.side_surface=None

    def setup(self,size):
        if size==self.size:
            return
        self.size=size
        w,h=size
        self.scale=min(w/1200,h/780)
        self.ox=(w-1200*self.scale)/2
        self.oy=(h-780*self.scale)/2
        self.cache.clear()
        self.board_key=None
        self.side_key=None
        self.side_surface=None

    def point(self,p):
        return round(self.ox+p[0]*self.scale),round(self.oy+p[1]*self.scale)

    def rect(self,r):
        r=pg.Rect(r)
        a=self.point(r.topleft); b=self.point(r.bottomright)
        return pg.Rect(a,(max(1,b[0]-a[0]),max(1,b[1]-a[1])))

    def image(self,src,size):
        size=(max(1,round(size[0])),max(1,round(size[1])))
        key=(id(src),size)
        if key not in self.cache:
            self.cache[key]=pg.transform.smoothscale(src,size)
        return self.cache[key]

    def side_wings(self,g,s):
        margin=round(self.ox)
        if margin<52:
            return
        key=(self.size,g.theme,g.accent,g.goal_color)
        if key!=self.side_key:
            self.side_key=key
            self.side_surface=pg.Surface(self.size,pg.SRCALPHA)
            layer=self.side_surface
            w,h=self.size
            k=self.scale
            wing_w=min(margin-10,round(88*k))
            top=max(8,round(self.oy+8*k))
            bottom=min(h-8,round(self.oy+772*k))
            wing_h=max(1,bottom-top)

            for side in ("left","right"):
                x=6 if side=="left" else w-wing_w-6
                rect=pg.Rect(x,top,wing_w,wing_h)
                cut=max(5,round(12*k))
                pts=((rect.left+cut,rect.top),(rect.right-cut,rect.top),
                     (rect.right,rect.top+cut),(rect.right,rect.bottom-cut),
                     (rect.right-cut,rect.bottom),(rect.left+cut,rect.bottom),
                     (rect.left,rect.bottom-cut),(rect.left,rect.top+cut))
                pg.draw.polygon(layer,(8,16,23,210),pts)
                pg.draw.polygon(layer,(51,78,91,230),pts,max(1,round(k*1.4)))
                inner=rect.inflate(-round(8*k),-round(8*k))
                pg.draw.rect(layer,(20,36,46,125),inner,max(1,round(k)),border_radius=max(4,round(9*k)))

                inward=rect.right-round(5*k) if side=="left" else rect.left+round(5*k)
                rail_color=(*g.accent,150)
                pg.draw.line(layer,rail_color,(inward,top+round(34*k)),
                             (inward,bottom-round(34*k)),max(1,round(2*k)))
                for yy in (top+round(26*k),bottom-round(26*k)):
                    pg.draw.line(layer,(*g.goal_color,170),(x+round(17*k),yy),
                                 (x+wing_w-round(17*k),yy),max(1,round(2*k)))

                module_w=max(12,wing_w-round(22*k))
                module_h=max(38,round(86*k))
                centers=(top+round(wing_h*.22),top+round(wing_h*.50),top+round(wing_h*.78))
                for index,cy in enumerate(centers):
                    module=pg.Rect(0,0,module_w,module_h)
                    module.center=(rect.centerx,cy)
                    pg.draw.rect(layer,(7,17,25,225),module,border_radius=max(5,round(8*k)))
                    pg.draw.rect(layer,(47,75,90,220),module,max(1,round(k)),border_radius=max(5,round(8*k)))
                    edge_x=module.left+round(8*k) if side=="left" else module.right-round(8*k)
                    for tick in range(5):
                        ty=module.top+round((16+tick*11)*k)
                        pg.draw.rect(layer,(*AMBER,205),(edge_x,ty,max(2,round(4*k)),max(2,round(5*k))),
                                     border_radius=max(1,round(k)))
                    cx=module.centerx+round((8 if side=="left" else -8)*k)
                    if index==1:
                        size=min(module_h-round(10*k),module_w-round(20*k),round(46*k))
                        crate=g.crate_sprites.get("blue")
                        if crate and size>0:
                            icon=self.image(crate,(size,size))
                            layer.blit(icon,icon.get_rect(center=(cx,cy)))
                    else:
                        r=max(5,round(13*k))
                        diamond=((cx,cy-r),(cx+r,cy),(cx,cy+r),(cx-r,cy))
                        pg.draw.polygon(layer,(*g.accent,45),diamond)
                        pg.draw.polygon(layer,(*g.accent,205),diamond,max(1,round(2*k)))
                        dot=pg.Rect(0,0,max(3,round(7*k)),max(3,round(7*k)))
                        dot.center=(cx,cy)
                        pg.draw.rect(layer,(*g.goal_color,220),dot,border_radius=max(1,round(k)))

                for n in range(3):
                    yy=top+round((wing_h*(n+1)/4))
                    pg.draw.line(layer,(68,100,115,150),(x+round(17*k),yy),
                                 (x+wing_w-round(17*k),yy),max(1,round(k)))

        s.blit(self.side_surface,(0,0))

    def blit(self,s,src,rect):
        r=self.rect(rect)
        s.blit(self.image(src,r.size),r.topleft)

    def label(self,g,s,text,pos,size,color,center=False,right=False):
        font=g.font(max(8,round(size*self.scale)))
        im=font.render(str(text),True,color)
        shadow=font.render(str(text),True,(4,9,13))
        p=self.point(pos)
        r=im.get_rect(center=p) if center else im.get_rect(topright=p) if right else im.get_rect(topleft=p)
        s.blit(shadow,r.move(0,max(1,round(2*self.scale))))
        s.blit(im,r)

    def line(self,s,color,a,b,width=1):
        pg.draw.line(s,color,self.point(a),self.point(b),max(1,round(width*self.scale)))

    def glow(self,g,s,pos,color,radius,strength):
        src=g.get_glow(color,radius,strength)
        d=max(2,round(radius*2*self.scale))
        im=self.image(src,(d,d))
        r=im.get_rect(center=self.point(pos))
        s.blit(im,r,special_flags=pg.BLEND_RGBA_ADD)

    def board(self,g):
        key=(g.level,self.size,g.tile_scale,g.theme)
        if self.board_key==key:
            return
        self.board_key=key
        self.back=pg.Surface(self.size,depth=32)
        self.back.fill((6,11,16))
        frame=g.metal.get("frame_hd",g.metal.get("frame"))
        if frame:
            self.blit(self.back,frame,(0,0,1200,780))
        self.floor=self.back
        self.walls={}
        for x,y in g.floor | g.walls:
            a=g.project(x,y); b=g.project(x+1,y+1)
            p=self.point(a); q=self.point(b)
            src=g.metal.get("floor_"+str((x*7+y*3+x*y)%4))
            if src:
                self.floor.blit(self.image(src,(q[0]-p[0],q[1]-p[1])),p)
        for x,y in g.walls:
            bits=sum(1<<i for i,(dx,dy) in enumerate(((0,-1),(1,0),(0,1),(-1,0)))
                     if (x+dx,y+dy) in g.walls)
            variant=(x*7+y*11+x*y)%3
            suffix=f"_v{variant}" if variant else ""
            square=g.metal.get(f"wall_square_{bits}{suffix}")
            src=square or g.metal.get(f"wall_{bits}")
            if src:
                k=g.tile_scale*self.scale
                im=self.image(src,(76*k,(86 if square else 89)*k))
                px,py=g.project(x,y)
                self.walls[x,y]=(im,self.point((px,py if square else py-14*g.tile_scale)))

    def goal(self,g,s,x,y):
        px,py=g.project(x+.5,y+.5,1)
        k=g.tile_scale
        occupied=(x,y) in g.boxes
        self.glow(g,s,(px,py+2*k),g.goal_color,max(5,round((48 if occupied else 37)*k)),.65 if occupied else .3)
        if occupied:
            return
        src=g.metal.get("target")
        if src:
            w,h=(64,64) if occupied else (56,56)
            self.blit(s,src,(px-w*k/2,py+2*k-h*k/2,w*k,h*k))
        for sx in (-1,1):
            for sy in (-1,1):
                a=(px+sx*16*k,py+2*k+sy*13*k)
                self.line(s,g.goal_color,a,(px+sx*10*k,a[1]),2*k)
                self.line(s,g.goal_color,a,(a[0],py+2*k+sy*8*k),2*k)
        r=self.rect((px-5*k,py-3*k,10*k,10*k))
        pg.draw.rect(s,g.goal_color,r,max(1,round(self.scale*k)))

    def crate(self,g,s,x,y,on_goal):
        px,py=g.project(x+.5,y+.5)
        k=g.tile_scale
        from crate_effects import crate_glow_color, crate_glow_strength, draw_crate_effect
        self.shadow(s,(px,py+10*k),59*k,14*k)
        self.glow(g,s,(px,py),crate_glow_color(on_goal,g.theme),max(5,round(44*k)),
                  crate_glow_strength(g.anim_time,x+y,on_goal,g.theme))
        # Keep the entire sprite inside the projected floor cell.
        half=CRATE_SIZE/2
        self.blit(s,g.crate_sprites["green" if on_goal else "blue"],
                  (px-half*k,py-half*k,CRATE_SIZE*k,CRATE_SIZE*k))
        draw_crate_effect(s,self.point((px,py)),k*self.scale,g.anim_time,on_goal,x+y,g.theme)

    def robot(self,g,s,x,y):
        px,py=g.project(x+.5,y+.52)
        k=g.tile_scale
        (cx,cy),jets,pulse=pose(g.anim_time,g.facing,g.pushing,g.move_anim)
        self.shadow(s,(px,py+25*k),52*k,12*k)
        self.glow(g,s,(px,py+10*k),g.accent,max(5,round(33*k)),.18)
        strength=round((.10+.16*pulse)*20)/20
        for jx,jy in jets:
            self.glow(g,s,(px+jx*k,py+jy*k),CYAN,max(3,round(12*k)),strength)
        src=g.robot_sprites[g.facing,g.pushing]
        half=ROBOT_SIZE/2
        self.blit(s,src,(px+(cx-half)*k,py+(cy-half)*k,ROBOT_SIZE*k,ROBOT_SIZE*k))
        draw_eyes(s,self.point((px+cx*k,py+cy*k)),ROBOT_SIZE*k*self.scale,
                  g.facing,g.anim_time)

    def shadow(self,s,center,width,height):
        w=max(2,round(width*self.scale))
        h=max(2,round(height*self.scale))
        key=("shadow",w,h)
        if key not in self.cache:
            im=pg.Surface((w,h),pg.SRCALPHA)
            for i in range(8):
                f=1-i/10
                r=pg.Rect(0,0,max(1,round(w*f)),max(1,round(h*f)))
                r.center=(w//2,h//2)
                pg.draw.ellipse(im,(2,7,11,20+i*17),r)
            self.cache[key]=im
        im=self.cache[key]
        s.blit(im,im.get_rect(center=self.point(center)))

    def button(self,g,s,r,title,hint,hover=False,pressed=False):
        src=g.metal.get("button")
        if src:
            self.blit(s,src,(r.x,r.y+(3 if pressed else 0),r.width,r.height+8))
        text={"UNDO":"撤销","RESET":"重置","LEVELS":"关卡","NEXT LEVEL":"下一关",
              "THEME":"切换主题"}.get(title.strip("[]"),title)
        self.label(g,s,text,(r.centerx,r.centery-2+(3 if pressed else 0)),20,WHITE,center=True)
        self.label(g,s,hint,(r.right-16,r.y+9),10,DIM,center=True)
        if title == "THEME":
            x,y=self.point((r.x+25,r.centery-2))
            pg.draw.circle(s,g.accent,(x,y),max(2,round(7*self.scale)),max(1,round(2*self.scale)))
            pg.draw.circle(s,g.goal_color,(x,y),max(1,round(3*self.scale)))
        if title in ("UNDO","RESET","LEVELS"):
            x,y=self.point((r.x+25,r.centery-2))
            k=self.scale
            if title=="LEVELS":
                for dx in (-5,2):
                    for dy in (-5,2):
                        pg.draw.rect(s,g.accent,(x+round(dx*k),y+round(dy*k),max(1,round(5*k)),max(1,round(5*k))))
            else:
                d=max(4,round(14*k))
                pg.draw.arc(s,g.accent,(x-d//2,y-d//2,d,d),.2,5.2,max(1,round(2*k)))
        if hover:
            pg.draw.rect(s,g.accent,self.rect(r.inflate(-8,-8)),max(1,round(self.scale)),border_radius=max(1,round(6*self.scale)))

    def hud(self,g,s):
        L=lambda text,pos,size,color,**kw:self.label(g,s,text,pos,size,color,**kw)
        names=g.pack_names()
        L(f"关卡 {g.level+1:02d} · {names[g.level]}",(48,38),20,g.accent)
        L(f"{g.theme_title} · {g.pack_meta()['short_name']}",(134,66),12,DIM)
        L("步数",(422,39),20,WHITE)
        L(f"{g.moves:02d}",(504,30),34,g.accent)
        # Keep the box count on a separate lower row; three-digit move counts
        # otherwise collide with it in the center header.
        L(f"箱数 {len(g.boxes)}",(610,72),14,DIM,right=True)
        r=self.rect((622,36,152,30))
        score_col=g.accent if g.theme in ("matrix","steel") else AMBER
        score_bg=(12,27,38) if g.theme=="matrix" else ((23,32,37) if g.theme=="steel" else (38,26,12))
        pg.draw.rect(s,score_bg,r,border_radius=max(1,round(5*self.scale)))
        pg.draw.rect(s,score_col if g.theme in ("matrix","steel") else (188,102,22),r,
                     max(1,round(2*self.scale)),border_radius=max(1,round(5*self.scale)))
        best=g.best_scores.get(g.level)
        L(f"最佳步数 {best if best is not None else '--'}",(698,51),14,score_col,center=True)
        done=len(g.boxes & g.goals); total=len(g.goals)
        L("归位",(1092,38),18,DIM,right=True)
        L(f"{done}/{total}",(1152,34),24,g.goal_color if done==total else g.accent,right=True)
        n=min(total,8)
        for i in range(n):
            r=self.rect((1152-n*16+i*16,68,12,6))
            pg.draw.rect(s,g.goal_color if i<round(done/total*n) else (24,42,52),r)

    def modal(self,g,s):
        overlay=pg.Surface(self.size,pg.SRCALPHA)
        overlay.fill((3,8,13,196)); s.blit(overlay,(0,0))
        r=self.rect((250,158,700,456) if g.menu and not g.won else (356,226,488,300))
        pg.draw.rect(s,(16,28,37),r,border_radius=round(14*self.scale))
        pg.draw.rect(s,g.accent,r,max(1,round(2*self.scale)),border_radius=round(14*self.scale))
        L=lambda text,pos,size,color:self.label(g,s,text,pos,size,color,center=True)
        if g.won:
            bounds=g.pack_bounds()
            levels=g.pack_levels()
            L("核心已稳定",(600,282),30,g.goal_color)
            L(f"步数 {g.moves} / 推箱下界 {bounds[g.level]}",(600,336),17,g.accent)
            self.button(g,s,pg.Rect(476,386,248,46),"关卡列表" if g.level==len(levels)-1 else "NEXT LEVEL","回车")
            L("按 Esc 重玩本关",(600,482),14,DIM)
        else:
            from level_data import PACK_ORDER, PACKS
            mp=PACKS[g.menu_pack]
            levels=mp["levels"]
            names=mp["names"]
            scores=g.pack_scores(g.menu_pack)
            L("选择关卡",(600,192),26,g.accent)
            for pid in PACK_ORDER:
                pr=g.pack_tab_button(pid)
                active=(pid==g.menu_pack)
                self.button(g,s,pr,PACKS[pid]["name"],"",hover=active or pr.collidepoint(g.mousepos()),pressed=active)
            for slot in range(10):
                i=g.menu_page*10+slot
                if i>=len(levels): break
                r=g.level_button(slot)
                self.button(g,s,r,f"第 {i+1:02d} 关",str((slot+1)%10),hover=(g.menu_pack==g.pack and i==g.level))
                best=scores.get(i)
                L(f"最佳 {best}" if best is not None else names[i],(r.centerx,r.bottom+12),12,AMBER if best is not None else DIM)
            a,b=g.page_buttons()
            self.button(g,s,a,"上一页","←"); self.button(g,s,b,"下一页","→")
            L(f"第 {g.menu_page+1} / {(len(levels)+9)//10} 页",(600,520),18,g.accent)
            L("Tab 切换关卡包 · 方向键翻页 · 数字选关 · Esc 关闭",(600,574),13,DIM)

    def render(self,g,s):
        self.setup(s.get_size())
        self.board(g)
        s.blit(self.back,(0,0))
        self.side_wings(g,s)
        if g.theme=="deep":
            # Slow suspended motes, kept away from the HUD.
            for i in range(24):
                x=110+(i*137.51+math.sin(g.anim_time*.35+i)*9)%980
                y=125+(i*79.3-g.anim_time*(3+i%4))%540
                pg.draw.circle(s,(27,87,79),self.point((x,y)),max(1,round(self.scale*(1+i%2)*.65)))
        for x,y in g.goals:
            self.goal(g,s,x,y)
        t=1-(1-min(1,g.move_anim))**3
        p=g.player
        if g.anim_from_player and g.move_anim<1:
            p=tuple(a+(b-a)*t for a,b in zip(g.anim_from_player,g.player))
        items=[(y,0,"wall",x,y,False) for x,y in g.walls]
        for x,y in g.boxes:
            dx,dy=x,y
            if g.anim_box_move and (x,y)==g.anim_box_move[1] and g.move_anim<1:
                a,b=g.anim_box_move[0]
                dx=a+(x-a)*t; dy=b+(y-b)*t
            items.append((dy,1,"crate",dx,dy,(x,y) in g.goals))
        items.append((p[1]+.04,2,"robot",p[0],p[1],False))
        for _,_,kind,x,y,flag in sorted(items,key=lambda v:(v[0],v[1])):
            if kind=="wall":
                entry=self.walls.get((x,y))
                if entry: s.blit(*entry)
            elif kind=="crate":
                self.crate(g,s,x,y,flag)
            else:
                self.robot(g,s,x,y)
        for p in g.particles:
            pg.draw.circle(s,p["color"],self.point((p["x"],p["y"])),max(1,round(p["size"]*self.scale*p["life"]/p["max_life"])))
        self.hud(g,s)
        for r,title,hint in zip(g.buttons,("UNDO","RESET","LEVELS","THEME","主菜单"),("Z","R","ESC","T","M")):
            self.button(g,s,r,title,hint,hover=r.collidepoint(g.mousepos()),pressed=g.pressed_btn==g.buttons.index(r))
        if g.menu or g.won:
            self.modal(g,s)
