import json
import math
import random
import sys
from pathlib import Path

import pygame as pg
from robot_pod import pose as pod_pose, draw_eyes, ROBOT_SIZE, CRATE_SIZE
from profiles import ProfileStore
from game_menu import GameMenu
from sound_effects import SoundEffects

# ---------------------------------------------------------------------------
# 逻辑尺寸与调色板（暗黑赛博 · 曜石霓虹）
# ---------------------------------------------------------------------------
W, H = 1200, 780
DEFAULT_WINDOW_SIZE = (1728, 972)

BG_DEEP = (6, 11, 16)
BG_MID = (12, 22, 30)

CYAN = (72, 232, 255)
CYAN_SOFT = (34, 152, 188)
CYAN_CORE = (218, 252, 255)

AMBER = (255, 168, 46)
AMBER_SOFT = (188, 102, 22)
AMBER_CORE = (255, 240, 180)

GREEN = (56, 255, 148)
GREEN_SOFT = (24, 158, 86)
GREEN_CORE = (210, 255, 228)

TEXT_DIM = (118, 154, 170)
TEXT_BRIGHT = (224, 246, 255)

ASSETS = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "assets"
SAVE_ROOT = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
SAVE_FILE = SAVE_ROOT / "saves" / "best_scores_original.json"
SETTINGS_FILE = SAVE_ROOT / "saves" / "settings.json"
THEMES = ("lava", "deep", "matrix", "steel")
DEFAULT_THEME = "lava"

# ---------------------------------------------------------------------------
# Original collection, sorted by estimated difficulty.
from level_data import LEVELS, GOALS, LEVEL_NAMES, PUSH_BOUNDS, PACK_ORDER, PACKS, get_pack
from level_data import decode

# ---------------------------------------------------------------------------
# 通用绘图工具
# ---------------------------------------------------------------------------
def clamp(v, lo=0, hi=255):
    return max(lo, min(hi, int(v)))


def shade(c, f):
    return tuple(clamp(v * f) for v in c[:3])


def mix_col(a, b, t):
    return tuple(clamp(x + (y - x) * t) for x, y in zip(a[:3], b[:3]))


def mix_pt(p, q, t):
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


def rpt(p):
    return (round(p[0]), round(p[1]))


def polygon(surf, color, pts, width=0):
    pg.draw.polygon(surf, color, [rpt(p) for p in pts], width)


def line(surf, color, a, b, width=1):
    pg.draw.line(surf, color, rpt(a), rpt(b), width)


def chamfer_rect_pts(rect, cut):
    x, y, w, h = rect
    c = min(cut, w * 0.4, h * 0.4)
    return [
        (x + c, y),
        (x + w - c, y),
        (x + w, y + c),
        (x + w, y + h - c),
        (x + w - c, y + h),
        (x + c, y + h),
        (x, y + h - c),
        (x, y + c),
    ]


def quad_gradient(surf, pts, top_col, bot_col, steps=12):
    a, b, c, d = pts
    for i in range(steps):
        t0 = i / steps
        t1 = (i + 1) / steps
        col = mix_col(top_col, bot_col, t0)
        polygon(
            surf,
            col,
            [mix_pt(a, d, t0), mix_pt(b, c, t0), mix_pt(b, c, t1), mix_pt(a, d, t1)],
        )


def make_radial_glow(color, radius, strength=0.45):
    """生成带平滑二次衰减的径向渐变光晕贴图（用于 BLEND_RGBA_ADD）。"""
    d = max(4, int(radius * 2))
    surf = pg.Surface((d, d), pg.SRCALPHA)
    r = d / 2
    cx = cy = r
    # 同心圆从外向内叠加（用整数步长确保低开销且顺滑）
    steps = min(40, max(12, int(radius)))
    for i in range(steps, 0, -1):
        frac = i / steps
        alpha = strength * (1.0 - frac) ** 2.2
        col = (
            clamp(color[0] * alpha),
            clamp(color[1] * alpha),
            clamp(color[2] * alpha),
            255,
        )
        pg.draw.circle(surf, col, (round(cx), round(cy)), max(1, round(r * frac)))
    return surf


# ---------------------------------------------------------------------------
# 程序化高分辨率（2x 超采样）素材生成
# ---------------------------------------------------------------------------
def make_crate_sprite(is_green=False):
    """生成 2.5D 斜俯视曜石能量箱高精贴图（无外部 3D 依赖）。"""
    S = 2
    w, h = 84 * S, 96 * S
    surf = pg.Surface((w, h), pg.SRCALPHA)

    c_main = GREEN if is_green else AMBER
    c_core = GREEN_CORE if is_green else AMBER_CORE
    c_soft = GREEN_SOFT if is_green else AMBER_SOFT
    c_edge = (118, 255, 185) if is_green else (255, 206, 118)

    # 2.5D 顶点定义（轻微透视收敛，顶面 + 厚重正面）
    tx0, tx1, ty0, ty1 = 14 * S, 70 * S, 8 * S, 46 * S
    bx0, bx1, by0, by1 = 10 * S, 74 * S, 44 * S, 88 * S

    top_poly = [(tx0 + 2 * S, ty0), (tx1 - 2 * S, ty0), (bx1, ty1), (bx0, ty1)]
    front_poly = [(bx0, by0), (bx1, by0), (bx1 - 1 * S, by1), (bx0 + 1 * S, by1)]
    # 左侧与右侧极窄斜切厚度（营造真实金属壳感）
    left_lip = [(tx0 + 2 * S, ty0), (bx0, ty1), (bx0 + 1 * S, by1), (tx0 + 1 * S, ty1 + 36 * S)]
    right_lip = [(tx1 - 2 * S, ty0), (bx1, ty1), (bx1 - 1 * S, by1), (tx1 - 1 * S, ty1 + 36 * S)]

    # 底部装甲底座
    pg.draw.polygon(surf, (10, 14, 18, 255), front_poly)
    quad_gradient(surf, front_poly, (58, 66, 74), (24, 30, 36), steps=10)
    quad_gradient(surf, top_poly, (72, 82, 92), (40, 48, 56), steps=10)

    # 左右斜边微阴影
    pg.draw.polygon(surf, (22, 28, 34, 255), left_lip)
    pg.draw.polygon(surf, (18, 23, 28, 255), right_lip)

    # 外轮廓与金属倒角边框
    pg.draw.polygon(surf, (12, 16, 20), top_poly, 2 * S)
    pg.draw.polygon(surf, (12, 16, 20), front_poly, 2 * S)
    line(surf, mix_col((110, 128, 140), c_edge, 0.35), (bx0 + 1 * S, ty1), (bx1 - 1 * S, ty1), 2 * S)

    # 顶面：曜石金属凹槽 + 四角护甲 + 能量导流槽 + 核心
    def draw_energy_face(poly, is_top):
        # 中心与局部轴
        cx = sum(p[0] for p in poly) / 4
        cy = sum(p[1] for p in poly) / 4

        def shrink(f):
            return [(cx + (p[0] - cx) * f, cy + (p[1] - cy) * f) for p in poly]

        # 凹槽外框
        recess = shrink(0.80)
        pg.draw.polygon(surf, (20, 25, 30), recess)
        pg.draw.polygon(surf, shade(c_soft, 0.65), recess, 2 * S)

        # 对角线能量导流槽（参考图特征）
        for i in range(4):
            a = mix_pt(recess[i], (cx, cy), 0.12)
            b = mix_pt(recess[i], (cx, cy), 0.56)
            line(surf, shade(c_soft, 0.85), a, b, 5 * S)
            line(surf, c_main, a, b, 2 * S)
            line(surf, c_core, a, b, 1 * S)

        # 中央能量核底座
        mid = shrink(0.56)
        pg.draw.polygon(surf, shade(c_soft, 0.55), mid)
        pg.draw.polygon(surf, c_edge, mid, 2 * S)

        # 发光核心层（外柔光 -> 主色 -> 亮白芯）
        g1 = shrink(0.42)
        g2 = shrink(0.30)
        g3 = shrink(0.18)
        pg.draw.polygon(surf, c_soft, g1)
        pg.draw.polygon(surf, c_main, g2)
        pg.draw.polygon(surf, c_core, g3)

        # 四向边中点卡扣（工业金属细节）
        for i in range(4):
            p0, p1 = poly[i], poly[(i + 1) % 4]
            mp = mix_pt(p0, p1, 0.5)
            ip = mix_pt(mp, (cx, cy), 0.18)
            line(surf, shade(c_main, 0.9), mp, ip, 3 * S)

        # 四角金属铆钉
        for corner in shrink(0.88):
            pg.draw.circle(surf, (18, 22, 26), rpt(corner), 2.5 * S)
            pg.draw.circle(surf, (128, 146, 158) if not is_top else (150, 170, 182), rpt(corner), 1.3 * S)

    draw_energy_face(top_poly, True)
    draw_energy_face(front_poly, False)

    # 顶面棱边高光与金属质感强化
    pg.draw.line(surf, mix_col((135, 155, 168), c_edge, 0.45), (tx0 + 4 * S, ty0 + 1 * S), (tx1 - 4 * S, ty0 + 1 * S), 2 * S)
    # 边角装甲包边
    for p in (top_poly[0], top_poly[1], front_poly[2], front_poly[3]):
        pg.draw.circle(surf, (88, 102, 114), rpt(p), 3 * S)
        pg.draw.circle(surf, (24, 30, 36), rpt(p), 1.4 * S)

    # 缩回 1x 以获得极致抗锯齿边缘
    return pg.transform.smoothscale(surf, (84, 96))


def make_robot_sprite(direction="down", pushing=False):
    """生成 2.5D 可爱赛博小机器人贴图（4 朝向 + 推箱姿态，2x 超采样）。"""
    S = 2
    w, h = 88 * S, 96 * S
    surf = pg.Surface((w, h), pg.SRCALPHA)

    cx = 44 * S
    by = 82 * S  # 脚底基准 y

    # 配色：参考图里的银白/钛灰装甲 + 黑曜石面罩 + 亮青色双眸
    armor_hi = (210, 226, 236)
    armor_mid = (146, 166, 180)
    armor_dk = (74, 92, 106)
    metal_dk = (34, 44, 52)
    metal_mid = (58, 72, 84)
    visor = (14, 24, 32)
    eye = CYAN
    eye_core = CYAN_CORE

    def ellipse(col, rect, width=0):
        pg.draw.ellipse(surf, col, pg.Rect(*[round(v) for v in rect]), width)

    def draw_wheel(x, y, rw, rh):
        ellipse((14, 20, 26), (x - rw / 2, y - rh / 2, rw, rh))
        ellipse(metal_mid, (x - rw / 2 + 2 * S, y - rh / 2 + 2 * S, rw - 4 * S, rh - 4 * S), 2 * S)
        ellipse((92, 114, 128), (x - rw * 0.22, y - rh * 0.22, rw * 0.44, rh * 0.44))

    if direction in ("left", "right"):
        flip = direction == "left"
        dx = -1 if flip else 1

        # 后侧履带底座（深灰）
        pg.draw.rect(surf, metal_dk, (cx - 18 * S, by - 16 * S, 36 * S, 16 * S), border_radius=7 * S)
        draw_wheel(cx - 10 * S, by - 7 * S, 15 * S, 15 * S)
        draw_wheel(cx + 10 * S, by - 7 * S, 15 * S, 15 * S)
        line(surf, (96, 122, 138), (cx - 10 * S, by - 13 * S), (cx + 10 * S, by - 13 * S), 2 * S)

        # 后背小型能量背包
        pack_x = cx - dx * 16 * S
        pg.draw.rect(surf, armor_dk, (pack_x - 6 * S, by - 44 * S, 12 * S, 22 * S), border_radius=4 * S)
        pg.draw.rect(surf, CYAN_SOFT, (pack_x - 2 * S, by - 39 * S, 4 * S, 12 * S), border_radius=2 * S)

        # 躯干（圆润银白装甲）
        ellipse(armor_dk, (cx - 16 * S, by - 47 * S, 32 * S, 34 * S))
        ellipse(armor_mid, (cx - 14 * S, by - 46 * S, 28 * S, 29 * S))
        ellipse(armor_hi, (cx - 9 * S, by - 44 * S, 18 * S, 12 * S))

        # 头部天线
        ant_x = cx - dx * 4 * S
        line(surf, armor_mid, (ant_x, by - 70 * S), (ant_x - dx * 4 * S, by - 82 * S), 2 * S)
        pg.draw.circle(surf, CYAN, rpt((ant_x - dx * 4 * S, by - 83 * S)), 3.2 * S)
        pg.draw.circle(surf, eye_core, rpt((ant_x - dx * 4 * S, by - 83 * S)), 1.4 * S)

        # 头部（大号圆润头盔）
        ellipse(armor_dk, (cx - 19 * S, by - 73 * S, 38 * S, 31 * S))
        ellipse(armor_mid, (cx - 17 * S, by - 72 * S, 34 * S, 27 * S))
        ellipse(armor_hi, (cx - 11 * S, by - 70 * S, 22 * S, 13 * S))

        # 侧面黑曜石面罩 + 亮青色双眸
        vx = cx + dx * 10 * S
        ellipse(visor, (vx - 11 * S, by - 62 * S, 22 * S, 15 * S))
        ellipse((54, 88, 108), (vx - 11 * S, by - 62 * S, 22 * S, 15 * S), 2 * S)
        ellipse(eye, (vx + dx * 1 * S - 3.5 * S, by - 58 * S, 7 * S, 7 * S))
        ellipse(eye_core, (vx + dx * 1 * S - 1.5 * S, by - 56.5 * S, 3 * S, 3 * S))

        # 机械手臂（推箱时向前伸出）
        reach = 29 * S if pushing else 20 * S
        arm_y = by - 36 * S if pushing else by - 32 * S
        shoulder = (cx + dx * 4 * S, by - 35 * S)
        hand = (cx + dx * reach, arm_y)
        line(surf, metal_dk, shoulder, hand, 8 * S)
        line(surf, armor_mid, shoulder, hand, 5 * S)
        pg.draw.circle(surf, armor_dk, rpt(shoulder), 6 * S)
        pg.draw.circle(surf, armor_hi, rpt(shoulder), 3.5 * S)
        # 机械手爪
        pg.draw.circle(surf, metal_mid, rpt(hand), 4.5 * S)
        pg.draw.circle(surf, CYAN, rpt(hand), 2.2 * S)

        # 耳侧圆形指示灯
        ear = (cx - dx * 5 * S, by - 57 * S)
        pg.draw.circle(surf, armor_dk, rpt(ear), 5.5 * S)
        pg.draw.circle(surf, CYAN, rpt(ear), 2.6 * S)

    elif direction == "up":
        # 背面视角：显示双轮、背面装甲与发光能量核心条
        for off in (-13 * S, 13 * S):
            pg.draw.rect(surf, metal_dk, (cx + off - 7 * S, by - 19 * S, 14 * S, 19 * S), border_radius=5 * S)
            line(surf, (88, 114, 130), (cx + off - 4 * S, by - 11 * S), (cx + off + 4 * S, by - 11 * S), 2 * S)

        # 躯干
        ellipse(armor_dk, (cx - 19 * S, by - 48 * S, 38 * S, 35 * S))
        ellipse(armor_mid, (cx - 17 * S, by - 47 * S, 34 * S, 30 * S))
        # 背部能量背包
        pg.draw.rect(surf, metal_dk, (cx - 10 * S, by - 43 * S, 20 * S, 20 * S), border_radius=4 * S)
        pg.draw.rect(surf, CYAN_SOFT, (cx - 5 * S, by - 39 * S, 10 * S, 12 * S), border_radius=3 * S)
        pg.draw.rect(surf, eye_core, (cx - 2 * S, by - 36 * S, 4 * S, 6 * S), border_radius=2 * S)

        # 两侧手臂
        arm_dy = -5 * S if pushing else 0
        for off in (-20 * S, 20 * S):
            pg.draw.circle(surf, armor_dk, rpt((cx + off, by - 34 * S + arm_dy)), 6.5 * S)
            pg.draw.circle(surf, armor_mid, rpt((cx + off, by - 35 * S + arm_dy)), 4.5 * S)

        # 天线
        line(surf, armor_mid, (cx, by - 71 * S), (cx, by - 82 * S), 2 * S)
        pg.draw.circle(surf, CYAN, rpt((cx, by - 83 * S)), 3 * S)

        # 头盔背面
        ellipse(armor_dk, (cx - 20 * S, by - 73 * S, 40 * S, 31 * S))
        ellipse(armor_mid, (cx - 18 * S, by - 72 * S, 36 * S, 27 * S))
        ellipse(armor_hi, (cx - 12 * S, by - 70 * S, 24 * S, 12 * S))
        # 后脑青色指示细条
        line(surf, CYAN, (cx - 8 * S, by - 55 * S), (cx + 8 * S, by - 55 * S), 2 * S)

    else:  # "down" 正面视角
        for off in (-13 * S, 13 * S):
            pg.draw.rect(surf, metal_dk, (cx + off - 7 * S, by - 19 * S, 14 * S, 19 * S), border_radius=5 * S)
            line(surf, (92, 120, 136), (cx + off - 4 * S, by - 12 * S), (cx + off + 4 * S, by - 12 * S), 2 * S)
            line(surf, (58, 78, 92), (cx + off - 4 * S, by - 6 * S), (cx + off + 4 * S, by - 6 * S), 2 * S)

        # 躯干
        ellipse(armor_dk, (cx - 19 * S, by - 48 * S, 38 * S, 35 * S))
        ellipse(armor_mid, (cx - 17 * S, by - 47 * S, 34 * S, 30 * S))
        ellipse(armor_hi, (cx - 11 * S, by - 44 * S, 22 * S, 11 * S))
        # 胸口青色反应堆
        pg.draw.rect(surf, visor, (cx - 7 * S, by - 32 * S, 14 * S, 9 * S), border_radius=3 * S)
        pg.draw.rect(surf, CYAN, (cx - 5 * S, by - 30 * S, 10 * S, 5 * S), border_radius=2 * S)

        # 两侧机械臂
        arm_dy = 5 * S if pushing else 0
        for off in (-20 * S, 20 * S):
            pg.draw.circle(surf, armor_dk, rpt((cx + off, by - 34 * S + arm_dy)), 7 * S)
            pg.draw.circle(surf, armor_mid, rpt((cx + off, by - 35 * S + arm_dy)), 5 * S)
            pg.draw.circle(surf, CYAN, rpt((cx + off, by - 33 * S + arm_dy)), 2.2 * S)

        # 天线
        line(surf, armor_mid, (cx + 12 * S, by - 69 * S), (cx + 16 * S, by - 80 * S), 2 * S)
        pg.draw.circle(surf, CYAN, rpt((cx + 16 * S, by - 81 * S)), 3 * S)

        # 头盔
        ellipse(armor_dk, (cx - 21 * S, by - 73 * S, 42 * S, 32 * S))
        ellipse(armor_mid, (cx - 19 * S, by - 72 * S, 38 * S, 28 * S))
        ellipse(armor_hi, (cx - 12 * S, by - 70 * S, 24 * S, 12 * S))

        # 黑色曜石面罩 + 亮青色双眸
        ellipse(visor, (cx - 15 * S, by - 62 * S, 30 * S, 16 * S))
        ellipse((56, 92, 114), (cx - 15 * S, by - 62 * S, 30 * S, 16 * S), 2 * S)
        for ex in (-7 * S, 7 * S):
            ellipse(eye, (cx + ex - 4.2 * S, by - 58 * S, 8.4 * S, 8 * S))
            ellipse(eye_core, (cx + ex - 2 * S, by - 56.5 * S, 4 * S, 3.6 * S))

        # 耳侧指示灯
        for ex in (-21 * S, 21 * S):
            pg.draw.circle(surf, armor_dk, rpt((cx + ex, by - 57 * S)), 5 * S)
            pg.draw.circle(surf, CYAN, rpt((cx + ex, by - 57 * S)), 2.3 * S)

    return pg.transform.smoothscale(surf, (88, 96))


# ---------------------------------------------------------------------------
# 主游戏类
# ---------------------------------------------------------------------------
class Game:
    WALL_H = 10  # 近俯视墙梁的可见正面高度

    def __init__(self, headless=False):
        self.headless = headless
        if not headless:
            if sys.platform == "win32":
                try:
                    import ctypes
                    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                        "ObsidianNeon.Sokoban"
                    )
                except (AttributeError, OSError):
                    pass
            if sys.platform == "win32":
                try:
                    import ctypes
                    ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
                except (AttributeError, OSError):
                    pass
            pg.init()
            desktop=pg.display.get_desktop_sizes()[0]
            self.fullscreen=False
            width,height=DEFAULT_WINDOW_SIZE
            ratio=min(1.0,desktop[0]*.9/width,desktop[1]*.9/height)
            self.windowed_size=(round(width*ratio),round(height*ratio))
            self.screen=pg.display.set_mode(self.windowed_size,pg.RESIZABLE)
            icon_path = ASSETS / "ui" / "rainbow_goal_gate.png"
            if icon_path.exists():
                pg.display.set_icon(pg.image.load(str(icon_path)))
            pg.display.set_caption("曜石霓虹 · 推箱子")
            from hd_renderer import HDRenderer
            self.hd=HDRenderer()
        else:
            pg.font.init()
            self.screen = pg.Surface((W, H))
            self.fullscreen=False

        self.sound_enabled = self._load_saved_sound_enabled()
        self.sfx = SoundEffects(enabled=not headless and self.sound_enabled)
        self.canvas = pg.Surface((W, H))
        self.glow_layer = pg.Surface((W, H), pg.SRCALPHA)
        self.clock = pg.time.Clock()

        self.fonts = {}
        self.glow_cache = {}
        self.metal = {}
        for path in (ASSETS / "metal").glob("*.png"):
            self.metal[path.stem] = pg.image.load(str(path))
        self.crate_sprites = {
            "amber": make_crate_sprite(False),
            "green": make_crate_sprite(True),
        }
        self.robot_sprites = {
            (d, p): make_robot_sprite(d, p)
            for d in ("up", "down", "left", "right")
            for p in (False, True)
        }
        # 二维插画使用统一透明画布，保留各方向的脚底锚点。
        def load_art(filename):
            path = ASSETS / "illustrated" / (filename + ".png")
            if not path.exists():
                return None
            return pg.image.load(str(path))

        for key, filename in (("amber", "crate"), ("green", "crate_green")):
            im = load_art(filename)
            if im:
                self.crate_sprites[key] = im
        for direction in ("up", "down", "left", "right"):
            im = load_art("robot_" + direction)
            if im:
                self.robot_sprites[(direction, False)] = im
                angle = {"left": 5, "right": -5}.get(direction, 0)
                self.robot_sprites[(direction, True)] = pg.transform.rotate(im, angle) if angle else im
        if "crate" in self.metal:
            self.crate_sprites["amber"] = self.metal["crate"]
        self.crate_sprites["blue"] = self.crate_sprites["amber"]
        for color in ("blue", "green"):
            path = ASSETS / "crystal" / f"crystal_{color}.png"
            if path.exists():
                self.crate_sprites[color] = pg.image.load(str(path))
        for direction in ("up", "down", "left", "right"):
            im = self.metal.get("robot_" + direction)
            if im:
                self.robot_sprites[(direction, False)] = im
                angle = {"left": 5, "right": -5}.get(direction, 0)
                self.robot_sprites[(direction, True)] = pg.transform.rotate(im, angle) if angle else im
        for direction in ("up", "down", "left", "right"):
            path = ASSETS / "robot_pod" / (direction + ".png")
            if path.exists():
                im = pg.image.load(str(path))
                self.robot_sprites[(direction, False)] = im
                self.robot_sprites[(direction, True)] = im
        self.scaled_cache = {}
        self.base_metal = self.metal.copy()
        self.base_crystals = self.crate_sprites.copy()
        self.theme_art = {}
        self.theme = DEFAULT_THEME
        self.accent = (255, 129, 47)
        self.goal_color = (52, 228, 255)
        self.theme_title = "熔岩核心"

        self.profiles = ProfileStore(SAVE_ROOT / "saves" / "profiles.json", SAVE_FILE)
        self.pack = "original"
        self.menu_pack = "original"
        self.best_scores = self._profile_scores()

        self.level = 0
        self.menu = False
        self.menu_page = 0
        self.facing = "right"
        self.pushing = False
        self.particles = []
        self.anim_time = 0.0
        self.move_anim = 1.0  # 0..1 平滑插值进度
        self.anim_from_player = None
        self.anim_box_move = None  # (from_pos, to_pos)

        # 3D 物理按钮按压状态
        self.pressed_btn = None  # 鼠标按住的按钮索引
        self.key_flash = [0.0] * 5

        self.bg_cache = self._build_bg_cache()
        self.board_floor_cache = None

        self.buttons = [
            pg.Rect(222, 703, 180, 44),
            pg.Rect(414, 703, 180, 44),
            pg.Rect(606, 703, 180, 44),
            pg.Rect(798, 703, 180, 44),
            pg.Rect(42, 703, 160, 44),
        ]

        self.load()
        self._apply_theme(self._load_saved_theme())
        if not headless:
            self._save_theme()
        self._restore_game()
        self.game_menu = GameMenu(self)
        self.in_main_menu = not headless

    def _load_saved_theme(self):
        try:
            if SETTINGS_FILE.exists():
                theme = json.loads(SETTINGS_FILE.read_text(encoding="utf-8")).get("theme")
                if theme in THEMES:
                    return theme
        except (OSError, ValueError, TypeError):
            pass
        return DEFAULT_THEME

    def _save_theme(self):
        try:
            SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
            temp = SETTINGS_FILE.with_suffix(".tmp")
            temp.write_text(json.dumps({
                "theme": self.theme,
                "sound_enabled": self.sound_enabled,
            }, ensure_ascii=False, indent=2),
                            encoding="utf-8")
            temp.replace(SETTINGS_FILE)
        except OSError:
            pass

    def _load_saved_sound_enabled(self):
        try:
            if SETTINGS_FILE.exists():
                enabled = json.loads(SETTINGS_FILE.read_text(encoding="utf-8")).get(
                    "sound_enabled", True
                )
                return enabled if isinstance(enabled, bool) else True
        except (OSError, ValueError, TypeError):
            pass
        return True

    def toggle_sound(self):
        self.sound_enabled = not self.sound_enabled
        self.sfx.set_enabled(self.sound_enabled and not self.headless)
        self._save_theme()

    def _apply_theme(self, theme):
        self.theme = theme if theme in THEMES else DEFAULT_THEME
        self.metal = self.base_metal.copy()
        self.crate_sprites = self.base_crystals.copy()
        if self.theme not in self.theme_art:
            self.theme_art[self.theme] = {p.stem: pg.image.load(str(p))
                                         for p in (ASSETS / self.theme).glob("*.png")}
        art = self.theme_art[self.theme]
        self.metal.update({k:v for k,v in art.items() if not k.startswith("crystal_")})
        for color in ("blue", "green"):
            self.crate_sprites[color] = art[f"crystal_{color}"]
        if self.theme == "lava":
            self.accent = (255, 129, 47)
            self.goal_color = (52, 228, 255)
            self.theme_title = "熔岩核心"
        elif self.theme == "deep":
            self.accent = (43, 224, 198)
            self.goal_color = GREEN
            self.theme_title = "深海遗迹"
        elif self.theme == "matrix":
            self.accent = (76, 220, 242)
            self.goal_color = (54, 255, 133)
            self.theme_title = "深空矩阵"
        else:
            self.accent = (111, 226, 194)
            self.goal_color = (96, 242, 177)
            self.theme_title = "钢铁工坊"
        self.scaled_cache.clear()
        self.bg_cache = self._build_bg_cache()
        self.board_floor_cache = self._build_board_floor_cache()
        self._build_wall_rows()
        if not self.headless:
            self.hd.cache.clear()
            self.hd.board_key = None
            pg.display.set_caption(f"{self.theme_title} · 推箱子")
        self.key_flash[3] = .14

    def toggle_theme(self):
        next_theme = THEMES[(THEMES.index(self.theme) + 1) % len(THEMES)]
        self._apply_theme(next_theme)
        self._save_theme()
        self.sfx.play("click")

    def pack_meta(self, pack_id=None):
        return get_pack(self.pack if pack_id is None else pack_id)

    def pack_levels(self, pack_id=None):
        return self.pack_meta(pack_id)["levels"]

    def pack_names(self, pack_id=None):
        return self.pack_meta(pack_id)["names"]

    def pack_bounds(self, pack_id=None):
        return self.pack_meta(pack_id)["push_bounds"]

    def pack_scores(self, pack_id=None):
        pid = self.pack if pack_id is None else pack_id
        profile = self.profiles.active
        if not profile:
            return {}
        if pid == "original":
            raw = profile.get("scores") or {}
        else:
            raw = (profile.get("pack_scores") or {}).get(pid) or {}
        return {int(k): int(v) for k, v in raw.items()}

    def _profile_scores(self):
        return self.pack_scores(self.pack)

    def _save_best_scores(self):
        if self.profiles.active:
            data = {str(k): v for k, v in self.best_scores.items()}
            if self.pack == "original":
                self.profiles.active["scores"] = data
            else:
                self.profiles.active.setdefault("pack_scores", {})[self.pack] = data
            self.profiles.save()

    def _save_game(self):
        if self.profiles.active:
            self.profiles.active["game"] = {
                "pack": self.pack,
                "level": self.level, "player": list(self.player),
                "boxes": [list(p) for p in sorted(self.boxes)], "moves": self.moves,
            }
            self.profiles.save()

    def _restore_game(self):
        profile = self.profiles.active
        state = profile.get("game") if profile else None
        if not state:
            return
        try:
            pack_id = state.get("pack", "original")
            if pack_id not in PACKS:
                pack_id = "original"
            levels = self.pack_levels(pack_id)
            level = int(state["level"])
            if not 0 <= level < len(levels):
                return
            self.pack = pack_id
            self.menu_pack = pack_id
            self.best_scores = self._profile_scores()
            self.level = level
            self.load()
            player = tuple(state["player"])
            boxes = {tuple(p) for p in state["boxes"]}
            moves = int(state["moves"])
            if (player not in self.floor or player in boxes or not boxes <= self.floor
                    or len(boxes) != len(self.boxes) or moves < 0):
                return
            self.player, self.boxes, self.moves = player, boxes, moves
            self.anim_from_player = player
            self.won = boxes == self.goals
        except (KeyError, TypeError, ValueError):
            return

    def use_profile(self, key):
        if key is not None:
            self.profiles.select(key)
        self.pack = "original"
        self.menu_pack = "original"
        self.best_scores = self._profile_scores()
        self.level = 0
        self.load()
        self._restore_game()
        self.menu = False

    def open_main_menu(self):
        self._save_game()
        self.menu = False
        self.in_main_menu = True
        self.game_menu.show("main")
        self.key_flash[4] = .14
        self.sfx.play("click")

    def reset_level(self):
        self.load()
        self._save_game()
        self.key_flash[1] = .14
        self.sfx.play("click")

    def font(self, size, bold=True):
        key = (size, bold)
        if key not in self.fonts:
            candidates = [
                Path("C:/Windows/Fonts") / ("msyhbd.ttc" if bold else "msyh.ttc"),
                Path("C:/Windows/Fonts/simhei.ttf"),
                Path("/System/Library/Fonts/PingFang.ttc"),
                Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
            ]
            path = next((p for p in candidates if p.exists()), None)
            self.fonts[key] = pg.font.Font(str(path), size) if path else pg.font.SysFont(
                "Microsoft YaHei,SimHei,Noto Sans CJK SC,Arial", size, bold=bold
            )
        return self.fonts[key]

    def label(self, surf, text, pos, size, color, center=False, right=False, shadow=True):
        f = self.font(size, True)
        if shadow:
            sh = f.render(text, True, (4, 9, 13))
            if center:
                r = sh.get_rect(center=(pos[0], pos[1] + 2))
            elif right:
                r = sh.get_rect(topright=(pos[0], pos[1] + 2))
            else:
                r = sh.get_rect(topleft=(pos[0], pos[1] + 2))
            surf.blit(sh, r)
        im = f.render(text, True, color)
        if center:
            r = im.get_rect(center=pos)
        elif right:
            r = im.get_rect(topright=pos)
        else:
            r = im.get_rect(topleft=pos)
        surf.blit(im, r)

    def get_glow(self, color, radius, strength=0.42):
        key = (color, radius, round(strength, 2))
        if key not in self.glow_cache:
            self.glow_cache[key] = make_radial_glow(color, radius, strength)
        return self.glow_cache[key]

    def blit_glow(self, surf, pos, color, radius, strength=0.42):
        g = self.get_glow(color, radius, strength)
        surf.blit(g, (round(pos[0] - g.get_width() / 2), round(pos[1] - g.get_height() / 2)), special_flags=pg.BLEND_RGBA_ADD)

    # ------------------------------------------------------------------
    # 关卡与逻辑
    # ------------------------------------------------------------------
    def load(self):
        rows = self.pack_levels()[self.level]
        self.walls,self.floor,self.boxes,self.goals,self.player = decode(rows)
        self.cols = max(map(len,rows))
        self.rows = len(rows)
        self.tile_scale = min(1.0, 990/(76*self.cols), 514/(76*self.rows))
        self.history = []
        self.moves = 0
        self.won = False
        self.facing = "right"
        self.pushing = False
        self.particles = []
        self.move_anim = 1.0
        self.anim_from_player = self.player
        self.anim_box_move = None
        self.board_floor_cache = self._build_board_floor_cache()
        self._build_wall_rows()

    def _build_wall_rows(self):
        self.wall_rows = {}
        for y in range(self.rows):
            wall_layer=pg.Surface((W,H),pg.SRCALPHA)
            light_layer=pg.Surface((W,H),pg.SRCALPHA)
            for x in range(self.cols):
                if (x,y) in self.walls:
                    self.draw_wall(wall_layer,light_layer,x,y)
            top=max(0,int(self.project(0,y)[1]-self.WALL_H-4))
            bottom=min(H,int(self.project(0,y+1)[1]+12*self.tile_scale+4))
            area=pg.Rect(0,top,W,bottom-top)
            self.wall_rows[y]=(wall_layer.subsurface(area).copy(),light_layer.subsurface(area).copy(),top)

    def move(self, dx, dy):
        if self.won or self.menu:
            return
        self.facing = {(0, -1): "up", (0, 1): "down", (-1, 0): "left", (1, 0): "right"}[(dx, dy)]
        x, y = self.player
        p = (x + dx, y + dy)
        if p not in self.floor:
            self.pushing = False
            return
        pushed = False
        box_dest = None
        if p in self.boxes:
            q = (p[0] + dx, p[1] + dy)
            if q not in self.floor or q in self.boxes:
                self.pushing = False
                return
            pushed = True
            box_dest = q

        self.history.append((self.player, self.boxes.copy(), self.facing))
        self.anim_from_player = self.player
        self.anim_box_move = (p, box_dest) if pushed else None
        self.pushing = pushed
        self.move_anim = 0.0
        self.sfx.play("push" if pushed else "step")

        if pushed:
            self.boxes.remove(p)
            self.boxes.add(box_dest)
            # 箱子归位时释放翠绿能量粒子
            if box_dest in self.goals:
                self.sfx.play("goal")
                px, py = self.project(box_dest[0] + 0.5, box_dest[1] + 0.5, 18)
                self._spawn_particles(px, py, GREEN, count=18, speed=72)
            else:
                px, py = self.project(box_dest[0] + 0.5, box_dest[1] + 0.5, 8)
                self._spawn_particles(px, py, AMBER, count=6, speed=36)
        else:
            px, py = self.project(self.player[0] + 0.5, self.player[1] + 0.6, 2)
            self._spawn_particles(px, py, CYAN, count=4, speed=22)

        self.player = p
        self.moves += 1
        if self.boxes == self.goals:
            self.won = True
            self.sfx.play("confirm")
            prev = self.best_scores.get(self.level)
            if prev is None or self.moves < prev:
                self.best_scores[self.level] = self.moves
                self._save_best_scores()
            for gx, gy in self.goals:
                px, py = self.project(gx + 0.5, gy + 0.5, 18)
                self._spawn_particles(px, py, GREEN, count=16, speed=90)
        self._save_game()

    def undo(self):
        if self.history and not self.menu:
            self.sfx.play("back")
            self.player, self.boxes, self.facing = self.history.pop()
            self.moves -= 1
            self.won = False
            self.pushing = False
            self.move_anim = 1.0
            self.anim_from_player = self.player
            self.anim_box_move = None
            self.key_flash[0] = 0.14
            self._save_game()

    def _spawn_particles(self, x, y, color, count=10, speed=50):
        for _ in range(count):
            ang = random.uniform(-math.pi, 0)
            spd = random.uniform(speed * 0.35, speed)
            self.particles.append(
                {
                    "x": x + random.uniform(-12, 12),
                    "y": y + random.uniform(-8, 8),
                    "vx": math.cos(ang) * spd * 0.7,
                    "vy": math.sin(ang) * spd - 12,
                    "life": random.uniform(0.35, 0.85),
                    "max_life": 0.85,
                    "size": random.uniform(1.8, 3.8),
                    "color": color,
                }
            )

    # ------------------------------------------------------------------
    # 2.5D 透视投影（正交网格 + 轻微斜俯视纵深，方向键完全直觉）
    # ------------------------------------------------------------------
    def project(self, x, y, z=0):
        scale=self.tile_scale
        px = 600 + (x - self.cols / 2) * 76 * scale
        py = 401 - self.rows*38*scale + (y*76-z)*scale
        return (px, py)

    def face(self, x, y, hx, hy, z=0):
        return [
            self.project(x - hx, y - hy, z),
            self.project(x + hx, y - hy, z),
            self.project(x + hx, y + hy, z),
            self.project(x - hx, y + hy, z),
        ]

    # ------------------------------------------------------------------
    # 预渲染静态背景（HUD 外框、暗角、PCB 装饰电路、底部控制台槽）
    # ------------------------------------------------------------------
    def _build_bg_cache(self):
        if "frame" in self.metal:
            return self.metal["frame"].copy()
        surf = pg.Surface((W, H))
        surf.fill(BG_DEEP)

        # 中央微弱冷色径向氛围光
        rad = make_radial_glow((20, 44, 58), 640, strength=0.72)
        surf.blit(rad, (W // 2 - rad.get_width() // 2, H // 2 - rad.get_height() // 2 + 20), special_flags=pg.BLEND_RGBA_ADD)

        # 背景透视微网格
        grid_col = (13, 25, 34)
        for x in range(-200, W + 240, 48):
            line(surf, grid_col, (x, 0), (x - 95, H), 1)
        for y in range(0, H, 42):
            line(surf, grid_col, (0, y), (W, y), 1)

        # 外围装饰 PCB 电路走线
        pcb_col = (24, 50, 62)
        pcb_hi = (42, 108, 128)
        traces = [
            [(48, 140), (92, 140), (112, 160), (112, 230)],
            [(48, 185), (76, 185), (96, 205), (96, 280)],
            [(48, 610), (90, 610), (114, 586), (114, 520)],
            [(1152, 140), (1108, 140), (1088, 160), (1088, 230)],
            [(1152, 185), (1124, 185), (1104, 205), (1104, 280)],
            [(1152, 610), (1110, 610), (1086, 586), (1086, 520)],
        ]
        for t in traces:
            pg.draw.lines(surf, pcb_col, False, t, 2)
            pg.draw.circle(surf, pcb_hi, t[0], 3)
            pg.draw.circle(surf, pcb_hi, t[-1], 3)

        # 八角斜切外装甲框
        outer = chamfer_rect_pts((18, 16, W - 36, H - 32), 26)
        inner = chamfer_rect_pts((28, 26, W - 56, H - 52), 22)
        pg.draw.lines(surf, (44, 68, 82), True, outer, 3)
        pg.draw.lines(surf, (24, 42, 54), True, inner, 2)

        # 顶/底工业通风斜刻度
        for x in range(110, 355, 16):
            line(surf, (40, 64, 78), (x, 22), (x + 6, 30), 2)
            line(surf, (32, 52, 64), (x, H - 30), (x + 6, H - 22), 2)
        for x in range(845, 1090, 16):
            line(surf, (40, 64, 78), (x, 22), (x - 6, 30), 2)
            line(surf, (32, 52, 64), (x, H - 30), (x - 6, H - 22), 2)

        # 四角机械铆钉
        for rx, ry in ((46, 44), (W - 46, 44), (46, H - 44), (W - 46, H - 44)):
            pg.draw.circle(surf, (54, 78, 92), (rx, ry), 5)
            pg.draw.circle(surf, (10, 18, 24), (rx, ry), 2)

        # 左右两侧青色发光指示条与箭头（参考图特征）
        for side, sx in ((-1, 22), (1, W - 22)):
            tip_x = sx - side * 12
            tri = [(sx, 368), (sx, 412), (tip_x, 390)]
            polygon(surf, CYAN, tri)
            self.blit_glow(surf, (sx, 390), CYAN, 28, strength=0.35)
            line(surf, (48, 88, 106), (sx, 140), (sx, 350), 2)
            line(surf, (48, 88, 106), (sx, 430), (sx, 640), 2)

        # 底部中央梯形 3D 控制台底座
        dock = [(322, 762), (358, 694), (842, 694), (878, 762)]
        polygon(surf, (16, 26, 34), dock)
        pg.draw.lines(surf, (48, 76, 92), True, dock, 2)
        line(surf, CYAN_SOFT, (368, 695), (832, 695), 1)
        # 底座两侧装饰斜条
        for off in range(0, 4):
            line(surf, (38, 62, 74), (274 + off * 12, 756), (296 + off * 12, 718), 3)
            line(surf, (38, 62, 74), (926 - off * 12, 756), (904 - off * 12, 718), 3)

        # 顶部斜切主 HUD 装甲面板底槽
        hud_panel = [(368, 16), (832, 16), (812, 76), (784, 92), (416, 92), (388, 76)]
        polygon(surf, (17, 29, 38), hud_panel)
        pg.draw.lines(surf, (58, 92, 110), True, hud_panel, 2)
        # 面板下沿双色能量细条（青 + 琥珀）
        line(surf, CYAN, (424, 91), (602, 91), 3)
        line(surf, AMBER, (610, 91), (776, 91), 3)
        self.blit_glow(surf, (513, 91), CYAN, 36, strength=0.22)
        self.blit_glow(surf, (693, 91), AMBER, 36, strength=0.22)

        # 顶部独立装甲铭牌与两侧嵌入式检修灯。
        for rect in ((38, 25, 322, 61), (846, 25, 316, 61)):
            pts=chamfer_rect_pts(rect,12)
            polygon(surf,(19,31,40),pts)
            pg.draw.lines(surf,(66,88,101),True,pts,2)
            pg.draw.lines(surf,(11,20,27),True,chamfer_rect_pts(pg.Rect(rect).inflate(-8,-8),9),2)
        for side in (0,1):
            xx=38 if side==0 else W-65
            rail=chamfer_rect_pts((xx,126,27,522),9)
            polygon(surf,(22,34,42),rail)
            pg.draw.lines(surf,(53,73,85),True,rail,2)
            for yy in (174,328,482):
                pg.draw.rect(surf,(9,17,22),(xx+7,yy,13,104),border_radius=4)
                for k in range(6):
                    pg.draw.rect(surf,AMBER_SOFT,(xx+10,yy+9+k*14,7,8),border_radius=2)
        dock=chamfer_rect_pts((222,689,756,73),18)
        polygon(surf,(21,33,42),dock)
        pg.draw.lines(surf,(62,84,97),True,dock,2)
        for xx in (233,470,712,954):
            line(surf,(37,57,68),(xx,706),(xx-7,746),2)
        return surf

    # ------------------------------------------------------------------
    # 预渲染当前关卡静态地板 + 墙体 AO 接地阴影
    # ------------------------------------------------------------------
    def _build_board_floor_cache(self):
        if "floor_0" in self.metal:
            surf=pg.Surface((W,H),pg.SRCALPHA)
            for y in range(self.rows):
                for x in range(self.cols):
                    if (x,y) not in self.floor and (x,y) not in self.walls:
                        continue
                    im=self.metal["floor_"+str((x*7+y*3+x*y)%4)]
                    a=self.project(x,y)
                    b=self.project(x+1,y+1)
                    size=(round(b[0])-round(a[0]),round(b[1])-round(a[1]))
                    tile=pg.transform.smoothscale(im,size)
                    surf.blit(tile,(round(a[0]),round(a[1])))
            return surf
        surf = pg.Surface((W, H), pg.SRCALPHA)

        # 整块棋盘外围沉降投影（让平台浮于暗背景之上）
        board_outer = [
            self.project(-0.18, -0.18, 0),
            self.project(self.cols + 0.18, -0.18, 0),
            self.project(self.cols + 0.25, self.rows + 0.30, 0),
            self.project(-0.25, self.rows + 0.30, 0),
        ]
        polygon(surf, (2, 5, 8, 220), board_outer)

        for y in range(self.rows):
            for x in range(self.cols):
                p = self.face(x + 0.5, y + 0.5, 0.5, 0.5, 0)
                tone = (x + y) % 2
                col = (18 + tone * 3, 28 + tone * 3, 36 + tone * 4, 255)
                polygon(surf, col, p)
                pg.draw.lines(surf, (9, 17, 23, 255), True, p, 2)
                inset = self.face(x + .5, y + .5, .465, .455, 0)
                pg.draw.lines(surf, (40, 55, 65, 255), True, inset, 1)
                line(surf, (48, 64, 73), inset[0], inset[1], 1)
                # 固定种子的细颗粒金属纹理，缓存后不再重复绘制。
                grain = random.Random(x * 431 + y * 71)
                for _ in range(36):
                    q = self.project(x + grain.uniform(.10,.90), y + grain.uniform(.10,.90))
                    v = grain.choice((22, 26, 30, 34, 38))
                    pg.draw.circle(surf, (v, v+10, v+17, 255), rpt(q), 1)
                for rx, ry in ((.10,.12),(.90,.12),(.10,.88),(.90,.88)):
                    q = rpt(self.project(x+rx,y+ry))
                    pg.draw.circle(surf, (8,15,20,255), q, 2)
                    pg.draw.circle(surf, (57,73,82,255), (q[0],q[1]-1), 1)

                if (x, y) not in self.walls:
                    # 精致 PCB 电路板走线纹理
                    seed = x * 13 + y * 29
                    if seed % 3 == 0:
                        tpts = [
                            self.project(x + 0.14, y + 0.80),
                            self.project(x + 0.42, y + 0.80),
                            self.project(x + 0.62, y + 0.58),
                            self.project(x + 0.88, y + 0.58),
                        ]
                        pg.draw.lines(surf, (28, 56, 68, 255), False, tpts, 1)
                        pg.draw.circle(surf, (44, 102, 118, 255), rpt(tpts[0]), 2)
                        pg.draw.circle(surf, (44, 102, 118, 255), rpt(tpts[-1]), 2)
                    elif seed % 5 == 0:
                        tpts = [
                            self.project(x + 0.82, y + 0.16),
                            self.project(x + 0.82, y + 0.46),
                            self.project(x + 0.58, y + 0.72),
                        ]
                        pg.draw.lines(surf, (26, 52, 64, 255), False, tpts, 1)
                        pg.draw.circle(surf, (40, 88, 102, 255), rpt(tpts[-1]), 2)

                    # 角落小沉孔
                    c_pt = self.project(x + 0.10, y + 0.10)
                    pg.draw.circle(surf, (34, 52, 64, 255), rpt(c_pt), 1)

        return surf

    # ------------------------------------------------------------------
    # 动态元素绘制
    # ------------------------------------------------------------------
    def draw_goal(self, surf, glow_surf, x, y, occupied=False):
        px,py=map(round,self.project(x+.5,y+.5,1))
        scale=self.tile_scale
        pulse=.5+.5*math.sin(self.anim_time*2.6+x*.7+y*.5)
        self.blit_glow(glow_surf,(px,py+2*scale),self.goal_color,max(5,round((48 if occupied else 37)*scale)),
                       strength=(.65 if occupied else .28)+.05*pulse)
        if occupied:
            return
        if "target" in self.metal:
            im=self._get_scaled(("target",occupied),self.metal["target"],
                max(1,round((64 if occupied else 56)*scale)),max(1,round((64 if occupied else 56)*scale)))
            surf.blit(im,im.get_rect(center=(px,py+2)))
            for sx in (-1,1):
                for sy in (-1,1):
                    a=(px+sx*16*scale,py+2*scale+sy*13*scale)
                    line(surf,self.goal_color,a,(px+sx*10*scale,py+2*scale+sy*13*scale),max(1,round(2*scale)))
                    line(surf,self.goal_color,a,(px+sx*16*scale,py+2*scale+sy*8*scale),max(1,round(2*scale)))
            d=max(3,round(10*scale))
            pg.draw.rect(surf,(70,223,103),(round(px-d/2),round(py-d/2+2*scale),d,d),1)
            return
        # Recessed square socket with four luminous corner brackets.
        r=pg.Rect(px-26,py-23,52,46)
        polygon(surf,(8,25,20),chamfer_rect_pts(r.move(0,2),5))
        polygon(surf,(12,42,29),chamfer_rect_pts(r,5))
        pg.draw.lines(surf,(24,91,49),True,chamfer_rect_pts(r.inflate(-4,-4),4),1)
        for sx in (-1,1):
            for sy in (-1,1):
                a=(px+sx*19,py+sy*16)
                b=(px+sx*10,py+sy*16)
                c=(px+sx*19,py+sy*8)
                for end in (b,c):
                    line(surf,(25,112,55),a,end,6)
                    line(surf,(59,245,103),a,end,3)
                    line(surf,(172,255,171),a,end,1)
        center=pg.Rect(px-7,py-7,14,14)
        pg.draw.rect(surf,(17,53,29),center)
        pg.draw.rect(surf,(66,229,102),center,2)

    def draw_wall(self, surf, glow_surf, x, y):
        if "wall_square_0" in self.metal:
            bits=sum(1<<i for i,(dx,dy) in enumerate(((0,-1),(1,0),(0,1),(-1,0)))
                     if (x+dx,y+dy) in self.walls)
            scale=self.tile_scale
            variant=(x*7+y*11+x*y)%3
            suffix=f"_v{variant}" if variant else ""
            wall_src=self.metal.get(f"wall_square_{bits}{suffix}") or self.metal[f"wall_square_{bits}"]
            im=self._get_scaled(("square_wall",bits,variant),wall_src,
                                max(1,round(76*scale)),max(1,round(86*scale)))
            px,py=self.project(x,y)
            surf.blit(im,(round(px),round(py)))
            return
        if "wall_0" in self.metal:
            bits=sum(1<<i for i,(dx,dy) in enumerate(((0,-1),(1,0),(0,1),(-1,0)))
                     if (x+dx,y+dy) in self.walls)
            scale=self.tile_scale
            im=self._get_scaled(("wall",bits),self.metal[f"wall_{bits}"],
                                max(1,round(76*scale)),max(1,round(89*scale)))
            px,py=self.project(x,y)
            surf.blit(im,(round(px),round(py-14*scale)))
            return
        from wall_art import draw_rail
        draw_rail(self, surf, glow_surf, x, y)
    def _get_scaled(self, key, src, w, h):
        ck = (key, w, h)
        if ck not in self.scaled_cache:
            self.scaled_cache[ck] = pg.transform.smoothscale(src, (w, h))
        return self.scaled_cache[ck]

    def draw_crate(self, surf, glow_surf, gx, gy, on_goal=False):
        cx, cy = gx + 0.5, gy + 0.5
        scale = self.tile_scale
        px, py = self.project(cx, cy, 0)
        from crate_effects import crate_glow_color, crate_glow_strength, draw_crate_effect
        color = crate_glow_color(on_goal, self.theme)
        strength = crate_glow_strength(self.anim_time, gx+gy, on_goal, self.theme)

        # 地面软阴影
        sw, sh = round(59 * scale), round(14 * scale)
        shadow = pg.Surface((sw, sh), pg.SRCALPHA)
        pg.draw.ellipse(shadow, (3, 7, 10, 175), (0, 0, sw, sh))
        surf.blit(shadow, (round(px - sw / 2), round(py + 10 * scale)))

        # 能量箱地反射光晕与核心辉光
        self.blit_glow(
            glow_surf,
            (px, py),
            color,
            max(5, round(44 * scale)),
            strength=strength,
        )

        # 高精预渲染贴图
        key = "green" if on_goal else "blue"
        w = max(1,round(CRATE_SIZE*scale))
        h = max(1,round(CRATE_SIZE*scale))
        im = self._get_scaled(("crate", key), self.crate_sprites[key], w, h)
        surf.blit(im, im.get_rect(center=(round(px), round(py))))
        draw_crate_effect(surf, (px, py), scale, self.anim_time, on_goal, gx+gy, self.theme)

    def draw_robot(self, surf, glow_surf, gx, gy):
        cx, cy = gx + 0.5, gy + 0.52
        scale = self.tile_scale
        px, py = self.project(cx, cy, 0)
        (ox, oy), jets, pulse = pod_pose(self.anim_time, self.facing, self.pushing, self.move_anim)

        # 地面投影
        sw, sh = max(2,round(52 * scale)), max(2,round(12 * scale))
        shadow = pg.Surface((sw, sh), pg.SRCALPHA)
        for i in range(7):
            r=pg.Rect(0,0,max(1,round(sw*(1-i*.11))),max(1,round(sh*(1-i*.11))))
            r.center=(sw//2,sh//2)
            pg.draw.ellipse(shadow,(3,8,12,25+i*20),r)
        surf.blit(shadow, (round(px - sw / 2), round(py + 19 * scale)))

        self.blit_glow(glow_surf, (px, py + 10*scale), self.accent, max(5, round(33 * scale)), strength=0.18)
        strength = round((.10 + .16 * pulse) * 20) / 20
        for jx, jy in jets:
            self.blit_glow(glow_surf, (px+jx*scale, py+jy*scale), CYAN,
                           max(3, round(12*scale)), strength=strength)

        key = (self.facing, self.pushing)
        w = max(1,round(ROBOT_SIZE*scale))
        h = max(1,round(ROBOT_SIZE*scale))
        im = self._get_scaled(("robot", key), self.robot_sprites[key], w, h)
        center=(round(px+ox*scale), round(py+oy*scale))
        surf.blit(im, im.get_rect(center=center))
        draw_eyes(surf,center,ROBOT_SIZE*scale,self.facing,self.anim_time)

    # ------------------------------------------------------------------
    # HUD、顶部斜角栏、底部 3D 实体物理按钮
    # ------------------------------------------------------------------
    def draw_hud(self, surf):
        # 左上角：关卡标题与设备状态小图标
        lvl_names = self.pack_names()
        lvl_name = lvl_names[self.level % len(lvl_names)]
        self.label(surf, f"关卡 {self.level + 1:02d} · {lvl_name}", (48, 38), 20, CYAN)
        # 状态小图标（电池、芯片、信号）
        # 电池
        pg.draw.rect(surf, (66, 98, 114), (50, 68, 22, 11), 1, border_radius=2)
        pg.draw.rect(surf, (66, 98, 114), (72, 71, 2, 5))
        pg.draw.rect(surf, CYAN, (52, 70, 14, 7), border_radius=1)
        # 芯片
        pg.draw.rect(surf, (66, 98, 114), (84, 68, 11, 11), 1)
        pg.draw.rect(surf, CYAN_SOFT, (87, 71, 5, 5))
        # 信号条
        for i in range(4):
            bh = 3 + i * 2
            pg.draw.rect(surf, CYAN if i < 3 else (46, 70, 82), (105 + i * 5, 78 - bh, 3, bh))
        self.label(surf, "系统在线", (134, 66), 12, TEXT_DIM)

        # 中央斜角主面板：STEPS: XX / PAR + BEST SCORE 琥珀铭牌
        best = self.best_scores.get(self.level)
        self.label(surf, "步数", (422, 39), 20, TEXT_BRIGHT)
        self.label(surf, f"{self.moves:02d}", (504, 30), 34, CYAN)
        # Put the box counter on a second line so it cannot run into two-digit steps.
        self.label(surf, f"箱数 {len(self.boxes)}", (610, 72), 14, TEXT_DIM, right=True)

        # 右侧琥珀色 BEST SCORE 小铭牌
        best_rect = pg.Rect(622, 36, 152, 30)
        score_color = self.accent if self.theme in ("matrix","steel") else AMBER
        score_bg = (12, 27, 38) if self.theme=="matrix" else ((23,32,37) if self.theme=="steel" else (38,26,12))
        pg.draw.rect(surf, score_bg, best_rect, border_radius=5)
        pg.draw.rect(surf, score_color if self.theme in ("matrix","steel") else AMBER_SOFT,
                     best_rect, 2, border_radius=5)
        best_txt = f"{best:02d}" if best is not None else "--"
        self.label(surf, f"最佳步数 {best_txt}", best_rect.center, 14, score_color, center=True)

        # 右上角：TARGETS 进度
        done = len(self.boxes & self.goals)
        total = len(self.goals)
        self.label(surf, "归位", (W - 108, 38), 18, TEXT_DIM, right=True)
        self.label(surf, f"{done}/{total}", (W - 48, 34), 24, GREEN if done == total else CYAN, right=True)
        # 目标进度微灯条
        segments=min(total,8)
        lit=round(done/total*segments) if total else 0
        for i in range(segments):
            bx=W-48-segments*16+i*16
            pg.draw.rect(surf,GREEN if i<lit else (24,42,52),(bx,68,12,6),border_radius=2)
            pg.draw.rect(surf,(62,108,96) if i<lit else (44,68,80),(bx,68,12,6),1,border_radius=2)

    def draw_3d_button(self, surf, rect, title, key_hint, color, hovered=False, pressed=False):
        if "button" in self.metal:
            r=pg.Rect(rect)
            skin=self._get_scaled(("button",),self.metal["button"],r.width,r.height+8)
            surf.blit(skin,(r.x,r.y+(3 if pressed else 0)))
            text=title.strip("[]")
            display={"UNDO":"撤销","RESET":"重置","LEVELS":"关卡","NEXT LEVEL":"下一关"}.get(text,text)
            self.label(surf,display,(r.centerx,r.centery-2+(3 if pressed else 0)),20,TEXT_BRIGHT,center=True)
            if text in ("UNDO","RESET","LEVELS"):
                ix,iy=r.x+25,r.centery-2
                if text=="LEVELS":
                    for dx in (-5,2):
                        for dy in (-5,2):
                            pg.draw.rect(surf,CYAN,(ix+dx,iy+dy,5,5))
                else:
                    pg.draw.arc(surf,CYAN,(ix-7,iy-7,14,14),.2,5.2,2)
            if hovered:
                pg.draw.lines(surf,CYAN,True,chamfer_rect_pts(r.inflate(-8,-8),8),1)
            self.label(surf,key_hint,(r.right-16,r.y+9),10,TEXT_DIM,center=True,shadow=False)
            return
        """带实体 3D 厚度与真实下沉按压反馈的机械按钮。"""
        r = pg.Rect(rect)
        depth = 2 if pressed else 6
        dy = 4 if pressed else 0
        cap = r.move(0, dy)

        # 底部阴影与侧壁厚度（营造实体键帽 3D 感）
        polygon(surf,(4,8,12),chamfer_rect_pts(r.move(0,8),12))
        polygon(surf,shade(color,.32),chamfer_rect_pts(cap.move(0,depth),12))
        polygon(surf,(20,32,40),chamfer_rect_pts(cap.move(0,depth-2),12))

        # 顶面金属外框
        pts=chamfer_rect_pts(cap,12)
        polygon(surf,(67,83,95),pts)
        pg.draw.lines(surf,(103,123,136),True,pts,1)
        inner = cap.inflate(-6, -6)
        fill = shade(color, 0.28) if pressed else (shade(color, 0.18) if hovered else (20, 32, 42))
        polygon(surf,fill,chamfer_rect_pts(inner,9))

        # 霓虹边框与顶部高光
        border_col = mix_col(color, (255, 255, 255), 0.35) if (hovered or pressed) else shade(color, 0.85)
        pg.draw.lines(surf,border_col,True,chamfer_rect_pts(cap.inflate(-2,-2),11),1)
        line(surf, mix_col(color, (255, 255, 255), 0.45), (cap.x + 8, cap.y + 4), (cap.right - 8, cap.y + 4), 2)
        line(surf, shade(color, 0.35), (cap.x + 10, cap.bottom - 5), (cap.right - 10, cap.bottom - 5), 1)

        # 悬停/按下微光晕
        if hovered or pressed:
            self.blit_glow(surf, cap.center, color, 58, strength=0.30 if pressed else 0.18)

        # 按钮文字
        text=title.strip("[]")
        display_text={"UNDO":"撤销","RESET":"重置","LEVELS":"关卡",
                      "NEXT LEVEL":"下一关"}.get(text,text)
        self.label(surf,display_text,cap.center,20,TEXT_BRIGHT,center=True)
        if text in ("UNDO","RESET","LEVELS"):
            ix,iy=cap.x+25,cap.centery
            if text=="LEVELS":
                for ox in (-5,2):
                    for oy in (-5,2):
                        pg.draw.rect(surf,color,(ix+ox,iy+oy,5,5))
            else:
                pg.draw.arc(surf,color,(ix-7,iy-7,14,14),.25,5.2,2)
                polygon(surf,color,[(ix-8,iy-5),(ix-2,iy-7),(ix-4,iy-1)])

        # 右上角微型实体键帽标签（Z / R / ESC）
        kw = max(20, len(key_hint) * 9 + 10)
        kr = pg.Rect(cap.right - kw + 4, cap.y - 10, kw, 17)
        pg.draw.rect(surf, (18, 28, 36), kr, border_radius=3)
        pg.draw.rect(surf, shade(color, 0.65), kr, 1, border_radius=3)
        self.label(surf, key_hint, kr.center, 10, color, center=True, shadow=False)

    def draw_particles(self, surf):
        for p in self.particles:
            alpha = max(0.0, p["life"] / p["max_life"])
            col = shade(p["color"], 0.5 + 0.5 * alpha)
            r = max(1, round(p["size"] * alpha))
            pg.draw.circle(surf, col, (round(p["x"]), round(p["y"])), r)

    # ------------------------------------------------------------------
    # 主渲染管线（画家算法 + BLEND_RGBA_ADD 霓虹泛光）
    # ------------------------------------------------------------------
    def draw(self):
        if self.in_main_menu:
            if not self.headless:
                self.hd.setup(self.screen.get_size())
            self.game_menu.render(self.canvas, self.mousepos())
            if not self.headless:
                self.screen.fill((6, 11, 16))
                size=(round(W*self.hd.scale), round(H*self.hd.scale))
                image=pg.transform.smoothscale(self.canvas, size)
                self.screen.blit(image, (round(self.hd.ox), round(self.hd.oy)))
                pg.display.flip()
            return
        if not self.headless:
            self.hd.render(self,self.screen)
            pg.display.flip()
            return
        s = self.canvas
        g = self.glow_layer
        g.fill((0, 0, 0, 0))

        # 1. 背景 HUD 框架层
        s.blit(self.bg_cache, (0, 0))
        # 2. 静态地板与 AO 阴影层
        s.blit(self.board_floor_cache, (0, 0))

        # 3. 目标点基座层
        for gx, gy in self.goals:
            self.draw_goal(s, g, gx, gy, occupied=(gx, gy) in self.boxes)

        # 4. 计算平滑插值坐标
        t = 1.0 - (1.0 - min(1.0, self.move_anim)) ** 3  # ease-out cubic
        if self.anim_from_player and self.move_anim < 1.0:
            p_draw = (
                self.anim_from_player[0] + (self.player[0] - self.anim_from_player[0]) * t,
                self.anim_from_player[1] + (self.player[1] - self.anim_from_player[1]) * t,
            )
        else:
            p_draw = self.player

        box_draws = []
        for bx, by in self.boxes:
            if self.anim_box_move and (bx, by) == self.anim_box_move[1] and self.move_anim < 1.0:
                fx, fy = self.anim_box_move[0]
                dx = fx + (bx - fx) * t
                dy = fy + (by - fy) * t
                box_draws.append((dx, dy, (bx, by) in self.goals))
            else:
                box_draws.append((bx, by, (bx, by) in self.goals))

        # 5. 画家算法：严格按 y 坐标从小到大逐行绘制墙体、箱子与角色
        render_items = []
        for wy in self.wall_rows:
            render_items.append((wy, 0, "wall", 0, wy, False))
        for bx, by, on_g in box_draws:
            render_items.append((by, 1, "box", bx, by, on_g))
        render_items.append((p_draw[1] + 0.04, 2, "robot", p_draw[0], p_draw[1], False))
        render_items.sort(key=lambda item: (item[0], item[1]))

        for _, _, kind, ix, iy, flag in render_items:
            if kind == "wall":
                wall,light,top=self.wall_rows[iy]
                s.blit(wall,(0,top))
                g.blit(light,(0,top))
            elif kind == "box":
                self.draw_crate(s, g, ix, iy, on_goal=flag)
            else:
                self.draw_robot(s, g, ix, iy)

        # 6. 一次性叠加霓虹泛光层（BLEND_RGBA_ADD）
        s.blit(g, (0, 0), special_flags=pg.BLEND_RGBA_ADD)

        # 7. 粒子层
        self.draw_particles(s)

        # 8. 顶部 HUD 信息
        self.draw_hud(s)

        # 9. 底部 3D 物理按钮
        mouse = self.mousepos()
        labels = ["[UNDO]", "[RESET]", "[LEVELS]", "切换主题", "主菜单"]
        hints = ["Z", "R", "ESC", "T", "M"]
        colors = [self.accent, AMBER, self.goal_color, self.accent, self.accent]
        for i, rect in enumerate(self.buttons):
            hov = rect.collidepoint(mouse) and not self.menu and not self.won
            prs = (self.pressed_btn == i and hov) or self.key_flash[i] > 0
            self.draw_3d_button(s, rect, labels[i], hints[i], colors[i], hovered=hov, pressed=prs)

        # 10. 关卡选择 / 通关弹窗
        if self.menu or self.won:
            self._draw_modal(s, mouse)

        if not self.headless:
            pg.transform.smoothscale(s, self.screen.get_size(), self.screen)
            pg.display.flip()

    def _draw_modal(self, s, mouse):
        overlay = pg.Surface((W, H), pg.SRCALPHA)
        overlay.fill((3, 8, 13, 196))
        s.blit(overlay, (0, 0))

        panel = pg.Rect(250, 158, 700, 456) if self.menu and not self.won else pg.Rect(356, 226, 488, 300)
        pts = chamfer_rect_pts(panel, 18)
        polygon(s, (16, 28, 37), pts)
        pg.draw.lines(s, CYAN_SOFT if self.menu else GREEN_SOFT, True, pts, 3)
        inner = chamfer_rect_pts(panel.inflate(-14, -14), 14)
        pg.draw.lines(s, (36, 58, 72), True, inner, 1)

        if self.won:
            self.label(s, "核心已稳定", (600, 282), 30, GREEN, center=True)
            par = self.pack_bounds()[self.level]
            best = self.best_scores.get(self.level, self.moves)
            self.label(s, f"步数 {self.moves}  /  推箱下界 {par}  /  最佳 {best}", (600, 336), 17, CYAN, center=True)
            nxt = pg.Rect(476, 386, 248, 46)
            title="关卡列表" if self.level==len(self.pack_levels())-1 else "NEXT LEVEL"
            self.draw_3d_button(s, nxt, title, "回车", GREEN, hovered=nxt.collidepoint(mouse))
            self.label(s, "按 Esc 重玩本关", (600, 482), 14, TEXT_DIM, center=True)
        else:
            mp = PACKS[self.menu_pack]
            levels = mp["levels"]
            names = mp["names"]
            scores = self.pack_scores(self.menu_pack)
            self.label(s, "选择关卡", (600, 192), 26, CYAN, center=True)
            for pid in PACK_ORDER:
                pr = self.pack_tab_button(pid)
                col = GREEN if pid == self.menu_pack else CYAN
                self.draw_3d_button(s, pr, PACKS[pid]["name"], "", col, hovered=pr.collidepoint(mouse))
            start=self.menu_page*10
            for slot,i in enumerate(range(start,min(start+10,len(levels)))):
                br=self.level_button(slot)
                col = GREEN if (self.menu_pack == self.pack and i == self.level) else CYAN
                self.draw_3d_button(s, br, f"第 {i + 1:02d} 关", str((slot+1)%10), col, hovered=br.collidepoint(mouse))
                best = scores.get(i)
                btxt = f"最佳 {best}" if best is not None else names[i]
                self.label(s, btxt, (br.centerx, br.bottom + 12), 12, AMBER if best is not None else TEXT_DIM, center=True)
            prev,nxt=self.page_buttons()
            self.draw_3d_button(s,prev,"上一页","←",CYAN,hovered=prev.collidepoint(mouse))
            self.draw_3d_button(s,nxt,"下一页","→",CYAN,hovered=nxt.collidepoint(mouse))
            self.label(s,f"第 {self.menu_page+1} / {(len(levels)+9)//10} 页",(600,520),18,CYAN,center=True)
            self.label(s,"Tab 切换关卡包 · 方向键翻页 · 数字选关 · Esc 关闭",(600,574),13,TEXT_DIM,center=True)

    def pack_tab_button(self, pack_id):
        idx = PACK_ORDER.index(pack_id)
        return pg.Rect(348 + idx * 260, 218, 244, 38)

    def level_button(self, slot):
        return pg.Rect(273+(slot%5)*132,282+(slot//5)*92,124,46)

    def page_buttons(self):
        return pg.Rect(352,488,132,42),pg.Rect(716,488,132,42)

    def set_menu_pack(self, pack_id):
        if pack_id in PACKS and pack_id != self.menu_pack:
            self.menu_pack = pack_id
            self.menu_page = (self.level // 10) if pack_id == self.pack else 0
            self.sfx.play("click")

    def change_page(self, delta):
        total = len(self.pack_levels(self.menu_pack))
        self.menu_page=(self.menu_page+delta)%((total+9)//10)
        self.sfx.play("click")

    def select_level(self, index, pack_id=None):
        pid = self.menu_pack if pack_id is None else pack_id
        levels = self.pack_levels(pid)
        if 0<=index<len(levels):
            self.sfx.play("confirm")
            if pid != self.pack:
                self.pack = pid
                self.best_scores = self._profile_scores()
            self.menu_pack = pid
            self.level=index
            self.menu=False
            self.load()
            self._save_game()

    def open_menu(self):
        self.menu_pack=self.pack
        self.menu_page=self.level//10
        self.menu=True
        self.sfx.play("click")

    def advance_level(self):
        if self.level==len(self.pack_levels())-1:
            self.won=False
            self.open_menu()
        else:
            self.select_level(self.level+1, self.pack)

    def mousepos(self):
        if self.headless:
            return (-100, -100)
        x, y = pg.mouse.get_pos()
        w, h = self.screen.get_size()
        scale=self.hd.scale
        return ((x-self.hd.ox)/scale,(y-self.hd.oy)/scale)

    def toggle_fullscreen(self):
        if self.headless:
            return
        self.fullscreen=not self.fullscreen
        self.screen=pg.display.set_mode(
            (0,0) if self.fullscreen else self.windowed_size,
            pg.FULLSCREEN if self.fullscreen else pg.RESIZABLE
        )

    def step_animations(self, dt):
        self.anim_time += dt
        if self.move_anim < 1.0:
            self.move_anim = min(1.0, self.move_anim + dt / 0.11)
        for i in range(len(self.key_flash)):
            if self.key_flash[i] > 0:
                self.key_flash[i] = max(0.0, self.key_flash[i] - dt)
        alive = []
        for p in self.particles:
            p["life"] -= dt
            if p["life"] > 0:
                p["x"] += p["vx"] * dt
                p["y"] += p["vy"] * dt
                p["vy"] += 45 * dt  # 轻微重力
                alive.append(p)
        self.particles = alive

    def run(self):
        running = True
        self.draw()
        while running:
            dt = min(0.05, self.clock.tick(60) / 1000.0)
            for e in pg.event.get():
                if e.type == pg.QUIT:
                    running = False
                elif e.type == pg.KEYDOWN and e.key == pg.K_F11:
                    self.toggle_fullscreen()
                elif self.in_main_menu:
                    if not self.game_menu.event(e):
                        running = False
                        break
                elif e.type == pg.KEYDOWN:
                    if e.key == pg.K_m:
                        self.open_main_menu()
                    elif e.key == pg.K_ESCAPE:
                        if self.won:
                            self.reset_level()
                        else:
                            if self.menu:
                                self.menu=False
                            else:
                                self.open_menu()
                            self.key_flash[2] = 0.14
                    elif self.won and e.key in (pg.K_RETURN, pg.K_SPACE):
                        self.advance_level()
                    elif self.menu:
                        if e.key == pg.K_TAB:
                            cur_idx = PACK_ORDER.index(self.menu_pack)
                            self.set_menu_pack(PACK_ORDER[(cur_idx + 1) % len(PACK_ORDER)])
                        elif e.key in (pg.K_LEFT,pg.K_UP):
                            self.change_page(-1)
                        elif e.key in (pg.K_RIGHT,pg.K_DOWN):
                            self.change_page(1)
                        elif e.unicode in "0123456789" and e.unicode:
                            slot=(int(e.unicode)-1)%10
                            self.select_level(self.menu_page*10+slot)
                    elif e.key == pg.K_z:
                        self.undo()
                    elif e.key == pg.K_r:
                        self.reset_level()
                    elif e.key == pg.K_t:
                        self.toggle_theme()
                    elif e.key in (pg.K_UP, pg.K_DOWN, pg.K_LEFT, pg.K_RIGHT):
                        dx, dy = {
                            pg.K_UP: (0, -1),
                            pg.K_DOWN: (0, 1),
                            pg.K_LEFT: (-1, 0),
                            pg.K_RIGHT: (1, 0),
                        }[e.key]
                        self.move(dx, dy)
                elif e.type == pg.MOUSEBUTTONDOWN and e.button == 1:
                    p = self.mousepos()
                    if self.won:
                        if pg.Rect(476, 386, 248, 46).collidepoint(p):
                            self.advance_level()
                    elif self.menu:
                        switched = False
                        for pid in PACK_ORDER:
                            if self.pack_tab_button(pid).collidepoint(p):
                                self.set_menu_pack(pid)
                                switched = True
                                break
                        if switched:
                            continue
                        prev,nxt=self.page_buttons()
                        if prev.collidepoint(p):
                            self.change_page(-1)
                        elif nxt.collidepoint(p):
                            self.change_page(1)
                        else:
                            for slot in range(10):
                                if self.level_button(slot).collidepoint(p):
                                    self.select_level(self.menu_page*10+slot)
                                    break
                    else:
                        for i, rect in enumerate(self.buttons):
                            if rect.collidepoint(p):
                                self.pressed_btn = i
                                break
                elif e.type == pg.MOUSEBUTTONUP and e.button == 1:
                    p = self.mousepos()
                    if self.pressed_btn is not None:
                        idx = self.pressed_btn
                        self.pressed_btn = None
                        if self.buttons[idx].collidepoint(p):
                            if idx == 0:
                                self.undo()
                            elif idx == 1:
                                self.reset_level()
                            elif idx == 2:
                                self.open_menu()
                            elif idx == 3:
                                self.toggle_theme()
                            elif idx == 4:
                                self.open_main_menu()
            self.step_animations(dt)
            self.draw()
        self._save_game()
        pg.quit()


if __name__ == "__main__":
    Game().run()



