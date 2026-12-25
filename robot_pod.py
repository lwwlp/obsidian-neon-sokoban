"""Hover animation in logical board pixels, shared by both renderers."""
import math
from functools import lru_cache

import pygame as pg

DIRECTIONS = {"right": (1, 0), "left": (-1, 0), "up": (0, -1), "down": (0, 1)}
ROBOT_SIZE = 74
CRATE_SIZE = 68


def pose(time, facing, pushing, move_progress):
    dx, dy = DIRECTIONS[facing]
    # Reach toward the crate as the push starts, and hold contact until the next move.
    effort = min(1, move_progress * 5) if pushing else 0
    bob = math.sin(time * 3.2) * 1.5
    center = (dx * effort * 14, 3 + bob * (1 - effort) + dy * effort * 14)
    pulse = 0.5 + 0.5 * math.sin(time * 7.0)
    # Two lateral thrusters, rotated with the pod.
    jets = [(center[0] + dx * 10 - dy * side * 21,
             center[1] + dy * 10 + dx * side * 21) for side in (-1, 1)]
    return center, jets, pulse


def eye_positions(facing):
    """Eye centers in the painted 256-pixel right-facing sprite."""
    points = ((60, -27), (61, 26))
    if facing == "left":
        return [(-x, y) for x, y in points]
    if facing == "up":
        return [(y, -x) for x, y in points]
    if facing == "down":
        return [(-y, x) for x, y in points]
    return points


@lru_cache(maxsize=192)
def _eye_light(radius, level):
    # Black-backed additive light, cached in a small number of brightness levels.
    r = max(2, radius)
    im = pg.Surface((2*r+1, 2*r+1))
    power = level / 12
    for y in range(2*r+1):
        for x in range(2*r+1):
            d = math.hypot(x-r, y-r) / r
            if d < 1:
                a = (1-d)**2 * power
                im.set_at((x,y), (round(32*a), round(135*a), round(160*a)))
    return im


def draw_eyes(surface, center, sprite_size, facing, time):
    # Both eyes breathe together while retaining their original painted shapes.
    pulse = .5 + .5 * math.sin(time * 2.8)
    level = round(3 + 9*pulse)
    radius = max(2, round(sprite_size * .105))
    light = _eye_light(radius, level)
    for ex, ey in eye_positions(facing):
        p = (round(center[0] + ex*sprite_size/256),
             round(center[1] + ey*sprite_size/256))
        surface.blit(light, light.get_rect(center=p), special_flags=pg.BLEND_RGB_ADD)
