"""Animated light for the faceted crystal crates."""
import math
import pygame as pg

CRYSTAL_BLUE = (76, 155, 255)
CRYSTAL_GREEN = (52, 255, 153)


def crate_glow_color(on_goal, theme="lava"):
    if theme == "lava":
        return (52, 228, 255) if on_goal else (255, 120, 30)
    if theme == "deep":
        return (52, 255, 153) if on_goal else (25, 182, 255)
    if theme == "matrix":
        return (47, 255, 125) if on_goal else (255, 155, 44)
    if theme == "steel":
        return (89, 243, 175) if on_goal else (255, 125, 96)
    return CRYSTAL_GREEN if on_goal else CRYSTAL_BLUE


def crate_glow_strength(time, phase=0, on_goal=False, theme="lava"):
    # Quantization bounds the number of cached glow textures.
    pulse = .5 + .5*math.sin(time*(2.8 if on_goal else 2.1) + phase*.13)
    if theme == "matrix":
        return .46 + round(pulse*10)*.045
    if theme == "steel":
        return .16 + round(pulse*6)*.03
    return .24 + round(pulse*12)*.035


def draw_crate_effect(surface, center, scale, time, on_goal, phase=0, theme="lava"):
    side = max(4, round(72*scale))
    k = side/72
    layer = pg.Surface((side, side), pg.SRCALPHA)
    t = time + phase*.13
    tint = (128, 255, 190) if on_goal else (143, 216, 255)
    if theme == "lava":
        tint = (130, 240, 255) if on_goal else (255, 194, 105)
    elif theme == "deep":
        tint = (128, 255, 190) if on_goal else (110, 240, 255)
    elif theme == "matrix":
        tint = (131, 255, 168) if on_goal else (255, 202, 105)
    elif theme == "steel":
        tint = (152, 255, 211) if on_goal else (255, 173, 144)
    pulse = .5 + .5*math.sin(t*(2.8 if on_goal else 2.1))

    def p(x, y):
        return round(x*k), round(y*k)

    # A gentle moving reflection across the front pane.
    x = 18 + (math.sin(t*1.3)*.5+.5)*26
    pg.draw.polygon(layer, (*tint, round(8+20*pulse)),
                    [p(x,22), p(x+5,22), p(x+22,50), p(x+16,50)])
    # Two twinkling points on the polished edges.
    for i,(x,y) in enumerate(((13,17),(56,55))):
        shine = (.5+.5*math.sin(t*3.2+i*2.4))**3
        r = 1+3*shine
        col = (*tint, round(35+205*shine))
        pg.draw.polygon(layer, col, [p(x-r,y),p(x,y-r),p(x+r,y),p(x,y+r)])
        pg.draw.line(layer, (235,255,255,round(40+180*shine)),
                     p(x-r*1.5,y),p(x+r*1.5,y),max(1,round(k*.7)))
    surface.blit(layer, layer.get_rect(center=(round(center[0]),round(center[1]))))
