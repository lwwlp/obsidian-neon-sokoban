"""Cell-bounded animated lighting for energy crates."""
import math
import pygame as pg


def draw_crate_effect(surface, center, scale, time, on_goal, phase=0):
    # All effects stay inside the 76 × 76 floor cell.
    side = max(4, round(72 * scale))
    layer = pg.Surface((side, side), pg.SRCALPHA)
    k = side / 72

    def rect(inset):
        n = round(inset * k)
        return pg.Rect(n, n, max(1, side - 2*n), max(1, side - 2*n))

    def point(x, y):
        return round(x*k), round(y*k)

    t = time + phase * .13
    if on_goal:
        # A slow green breathing socket and two expanding square waves.
        pulse = .5 + .5*math.sin(t*3)
        pg.draw.rect(layer, (45, 255, 135, round(35+50*pulse)),
                     rect(2), max(1, round(2*k)), border_radius=round(7*k))
        for offset in (0, .5):
            progress = (t*.65 + offset) % 1
            inset = 12 - 10*progress
            alpha = round(105*(1-progress))
            pg.draw.rect(layer, (75, 255, 155, alpha), rect(inset),
                         max(1, round(2*k)), border_radius=round(6*k))
        for i in range(4):
            progress = (t*.8+i*.25) % 1
            x = 9 + i*18 + math.sin(t*2+i)*2
            y = 61 - 48*progress
            pg.draw.circle(layer, (110, 255, 173, round(150*math.sin(math.pi*progress))),
                           point(x, y), max(1, round(1.5*k)))
    else:
        # A short amber highlight travels clockwise around the casing.
        corners = ((8, 8), (64, 8), (64, 64), (8, 64))
        def perimeter(u):
            v = (u % 1)*4
            i = int(v)
            f = v-i
            a, b = corners[i], corners[(i+1) % 4]
            return point(a[0]+(b[0]-a[0])*f, a[1]+(b[1]-a[1])*f)
        u = t*.22
        for j in range(10):
            pg.draw.line(layer, (255, 185, 65, round(125*(1-j/10))),
                         perimeter(u-j*.006), perimeter(u-(j+1)*.006),
                         max(1, round(2*k)))
        pg.draw.circle(layer, (255, 236, 165, 190), perimeter(u), max(1, round(2*k)))
    surface.blit(layer, layer.get_rect(center=(round(center[0]), round(center[1]))))
