"""Main menu and local profile screens built directly from the cropped workshop artwork."""
import math
import pygame as pg

CYAN = (76, 224, 255)
AMBER = (255, 190, 72)
PURPLE = (172, 128, 255)
BLUE = (96, 208, 255)
RED = (255, 96, 108)
GREEN = (74, 232, 128)
WHITE = (242, 248, 252)
DIM = (160, 184, 204)
MUTED = (104, 130, 152)

THEME_OPTIONS = (
    ("lava", "熔岩核心", (255, 129, 47)),
    ("deep", "深海遗迹", (43, 224, 198)),
    ("matrix", "深空矩阵", (76, 220, 242)),
    ("steel", "钢铁工坊", (111, 226, 194)),
)

def _perspective_chamfer(lx, rx, tl, tr, bl, br, cut=14):
    """Build an 8-point chamfered polygon matching the 3D perspective buttons."""
    h_l = max(1, bl - tl)
    h_r = max(1, br - tr)
    w = max(1, rx - lx)
    top_y_c = tl + (tr - tl) * (cut / w)
    top_y_rc = tr - (tr - tl) * (cut / w)
    bot_y_c = bl + (br - bl) * (cut / w)
    bot_y_rc = br - (br - bl) * (cut / w)
    cl = min(cut, h_l // 3)
    cr = min(cut, h_r // 3)
    return (
        (round(lx + cut), round(top_y_c)),
        (round(rx - cut), round(top_y_rc)),
        (round(rx), round(tr + cr)),
        (round(rx), round(br - cr)),
        (round(rx - cut), round(bot_y_rc)),
        (round(lx + cut), round(bot_y_c)),
        (round(lx), round(bl - cl)),
        (round(lx), round(tl + cl)),
    )


# Exact perspective chamfered polygons aligned to assets/ui/menu_steel_bg.png (1200x780).
MAIN_BUTTONS = (
    ("resume", AMBER, _perspective_chamfer(754, 1130, 206, 196, 276, 271, 14)),
    ("profiles", CYAN, _perspective_chamfer(754, 1128, 291, 286, 358, 355, 14)),
    ("create", PURPLE, _perspective_chamfer(754, 1128, 371, 369, 438, 438, 14)),
    ("settings", BLUE, _perspective_chamfer(754, 1129, 451, 451, 520, 522, 14)),
    ("exit", RED, _perspective_chamfer(754, 1130, 533, 537, 600, 607, 14)),
)

# Top-right circular icon buttons: speaker, note/theme, help, fullscreen.
ICON_BUTTONS = (
    ("toggle_sound", (972, 94), 20),
    ("toggle_theme", (1028, 94), 20),
    ("help", (1085, 94), 20),
    ("fullscreen", (1143, 94), 20),
)

# Per-theme vertical offset (deep, lava, matrix artwork sits ~9px lower than steel).
THEME_OFFSET_Y = {
    "steel": 0,
    "deep": 9,
    "lava": 9,
    "matrix": 9,
}


def _rgba(color, alpha):
    return (color[0], color[1], color[2], max(0, min(255, int(alpha))))


def _mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return (
        int(a[0] + (b[0] - a[0]) * t),
        int(a[1] + (b[1] - a[1]) * t),
        int(a[2] + (b[2] - a[2]) * t),
    )


def _chamfer_points(rect, cut=16):
    x1, y1, x2, y2 = rect.left, rect.top, rect.right, rect.bottom
    return (
        (x1 + cut, y1),
        (x2 - cut, y1),
        (x2, y1 + cut),
        (x2, y2 - cut),
        (x2 - cut, y2),
        (x1 + cut, y2),
        (x1, y2 - cut),
        (x1, y1 + cut),
    )


class GameMenu:
    def __init__(self, game):
        self.game = game
        self.page = "main"
        self.index = 0
        self.name = ""
        self.message = ""
        self.target = None
        self.actions = []
        self.focus = 0
        self.toast = ""
        self.toast_timer = 0.0
        self._last_time = 0.0
        self._total_levels = self._get_total_levels()
        self.bg_art = None
        self.blur_art = None
        self.theme_bg_art = {}
        self.theme_blur_art = {}
        self._load_art()

    @staticmethod
    def _get_total_levels():
        try:
            from level_data import LEVELS
            return max(1, len(LEVELS))
        except Exception:
            return 50

    def _load_art(self):
        from main import ASSETS
        bg_path = ASSETS / "ui" / "menu_steel_bg.png"
        blur_path = ASSETS / "ui" / "menu_steel_blur.png"
        has_display = pg.display.get_surface() is not None
        if bg_path.exists():
            im = pg.image.load(str(bg_path))
            self.bg_art = im.convert() if has_display else im
        if blur_path.exists():
            im = pg.image.load(str(blur_path))
            self.blur_art = im.convert() if has_display else im
        for theme in ("lava", "deep", "matrix"):
            themed_bg = ASSETS / "ui" / f"menu_{theme}_bg.png"
            themed_blur = ASSETS / "ui" / f"menu_{theme}_blur.png"
            if themed_bg.exists():
                im = pg.image.load(str(themed_bg))
                self.theme_bg_art[theme] = im.convert() if has_display else im
            if themed_blur.exists():
                im = pg.image.load(str(themed_blur))
                self.theme_blur_art[theme] = im.convert() if has_display else im

    def show(self, page):
        if self.page == "create" and not self.game.headless:
            pg.key.stop_text_input()
        self.page = page
        self.message = ""
        self.focus = 0
        if page == "create":
            self.name = ""
            if not self.game.headless:
                pg.key.start_text_input()

    def _notify(self, text, duration=1.8):
        self.toast = text
        self.toast_timer = duration

    def _draw_chamfer_panel(self, surf, rect, border=CYAN, cut=20):
        ov = pg.Surface(surf.get_size(), pg.SRCALPHA)
        pts = _chamfer_points(rect, cut)
        # Outer soft glow
        for width, alpha in ((14, 24), (8, 42), (4, 80)):
            pg.draw.polygon(ov, _rgba(border, alpha), pts, width)
        # Dark blue translucent glass fill
        pg.draw.polygon(ov, (6, 18, 36, 224), pts)
        pg.draw.polygon(ov, _rgba(border, 225), pts, 2)
        inner = _chamfer_points(rect.inflate(-10, -10), max(8, cut - 5))
        pg.draw.polygon(ov, _rgba(border, 62), inner, 1)
        # Top accent trace
        pg.draw.line(ov, _rgba(AMBER, 220), (rect.x + cut + 16, rect.y + 1), (rect.centerx - 24, rect.y + 1), 3)
        pg.draw.line(ov, _rgba(border, 220), (rect.centerx + 24, rect.y + 1), (rect.right - cut - 16, rect.y + 1), 3)
        surf.blit(ov, (0, 0))

    def _draw_profile_stats_text(self, profile):
        if not profile:
            return "未创建档案"
        scores = profile.get("scores") or {}
        cleared = len(scores)
        pack_scores = profile.get("pack_scores") or {}
        mb_cleared = len(pack_scores.get("microban") or {})
        try:
            from level_data import PACKS
            orig_total = len(PACKS["original"]["levels"])
            mb_total = len(PACKS["microban"]["levels"])
        except Exception:
            orig_total, mb_total = self._total_levels, 155
        if mb_cleared > 0:
            return f"原版 {cleared}/{orig_total} · 精选 {mb_cleared}/{mb_total}"
        game_state = profile.get("game") or {}
        cur_level = None
        if isinstance(game_state, dict) and "level" in game_state:
            try:
                cur_level = int(game_state["level"]) + 1
            except (TypeError, ValueError):
                cur_level = None
        if cur_level:
            cur_pack = game_state.get("pack", "original") if isinstance(game_state, dict) else "original"
            prefix = "精选" if cur_pack == "microban" else "原版"
            return f"原版 {cleared}/{orig_total} · {prefix}第 {cur_level} 关"
        return f"原版 {cleared}/{orig_total} · 精选 {mb_cleared}/{mb_total}"

    def _draw_main(self, surf, mouse, t):
        g = self.game
        theme_bg = self.theme_bg_art.get(g.theme, self.bg_art)
        if theme_bg:
            surf.blit(theme_bg, (0, 0))
        else:
            surf.blit(g.bg_cache, (0, 0))

        oy = THEME_OFFSET_Y.get(g.theme, 0)

        # Subtle breathing glow around the central hologram cube.
        pulse = 0.5 + 0.5 * math.sin(t * 2.2)
        cube_glow = g.get_glow(CYAN, 118, 0.08 + 0.06 * pulse)
        surf.blit(cube_glow, cube_glow.get_rect(center=(596, 458 + oy)), special_flags=pg.BLEND_RGBA_ADD)

        # Dynamic commander name inside the left card's clean dark slot.
        active = g.profiles.active
        name = active["name"] if active else "未创建"
        # Shrink font smoothly for long names so it always fits inside the card.
        fsize = 28 if len(name) <= 5 else (23 if len(name) <= 8 else (19 if len(name) <= 12 else 16))
        f = g.font(fsize, True)
        name_cx, name_cy = (128, 220 + oy) if oy == 0 else (127, 228)
        sh = f.render(name, True, (3, 10, 22))
        surf.blit(sh, sh.get_rect(center=(name_cx, name_cy + 2)))
        im = f.render(name, True, WHITE if active else AMBER)
        surf.blit(im, im.get_rect(center=(name_cx, name_cy)))

        # If no profile exists yet, overlay the bottom status row clearly.
        if not active:
            patch = pg.Surface((120, 30), pg.SRCALPHA)
            pg.draw.rect(patch, (7, 25, 48, 240), patch.get_rect(), border_radius=6)
            surf.blit(patch, (78, 248 + oy))
            pg.draw.circle(surf, AMBER, (181, 263 + oy), 8)
            g.label(surf, "请新建档案", (124, 263 + oy), 13, AMBER, center=True, shadow=False)

        # Main 5 perspective button hotspots + glow highlight.
        overlay = pg.Surface((1200, 780), pg.SRCALPHA)
        for i, (action, color, base_poly) in enumerate(MAIN_BUTTONS):
            poly = tuple((px, py + oy) for px, py in base_poly)
            xs = [p[0] for p in poly]
            ys = [p[1] for p in poly]
            hit = pg.Rect(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))
            self.actions.append((hit, action))
            is_hovered = hit.collidepoint(mouse)
            is_focused = i == self.focus
            if is_hovered or is_focused:
                # 2x supersampled chamfered ring matching the top-right circular icon hover style.
                pad = 8
                bx, by = hit.x - pad, hit.y - pad
                bw, bh = hit.width + pad * 2, hit.height + pad * 2
                aa = pg.Surface((bw * 2, bh * 2), pg.SRCALPHA)
                pts2 = [((px - bx) * 2, (py - by) * 2) for px, py in poly]
                pg.draw.polygon(aa, _rgba(color, 44 if is_hovered else 28), pts2)
                pg.draw.polygon(aa, _rgba(color, 95), pts2, 8)
                pg.draw.polygon(aa, _rgba(WHITE, 238), pts2, 4)
                overlay.blit(pg.transform.smoothscale(aa, (bw, bh)), (bx, by))

        # Top-right circular shortcut buttons.
        for action, (cx, base_cy), r in ICON_BUTTONS:
            cy = base_cy + oy
            hit = pg.Rect(cx - r, cy - r, r * 2, r * 2)
            self.actions.append((hit, action))
            if hit.collidepoint(mouse):
                size = (r + 6) * 2
                aa = pg.Surface((size * 2, size * 2), pg.SRCALPHA)
                c = size
                pg.draw.circle(aa, _rgba(CYAN, 52), (c, c), (r - 1) * 2)
                pg.draw.circle(aa, _rgba(WHITE, 235), (c, c), r * 2, 4)
                overlay.blit(pg.transform.smoothscale(aa, (size, size)), (cx - r - 6, cy - r - 6))
            if action == "toggle_sound" and not g.sound_enabled:
                pg.draw.line(overlay, _rgba(RED, 240), (cx - 10, cy - 10), (cx + 10, cy + 10), 4)

        surf.blit(overlay, (0, 0))

        # Brief floating notification toast (theme switch / sound toggle).
        if self.toast and self.toast_timer > 0:
            tw = max(160, g.font(14, True).size(self.toast)[0] + 44)
            tr = pg.Rect(600 - tw // 2, 24, tw, 36)
            ts = pg.Surface(tr.size, pg.SRCALPHA)
            pg.draw.rect(ts, (6, 20, 40, 225), ts.get_rect(), border_radius=18)
            pg.draw.rect(ts, _rgba(CYAN, 200), ts.get_rect(), 1, border_radius=18)
            surf.blit(ts, tr.topleft)
            g.label(surf, self.toast, tr.center, 14, WHITE, center=True, shadow=False)

    def _draw_subpage_button(self, surf, mouse, rect, text, action, color=CYAN, disabled=False):
        g = self.game
        r = pg.Rect(rect)
        idx = len(self.actions)
        if not disabled:
            self.actions.append((r, action))
        active = (not disabled) and (r.collidepoint(mouse) or idx == self.focus)
        ov = pg.Surface((r.width + 12, r.height + 12), pg.SRCALPHA)
        lr = pg.Rect(6, 6, r.width, r.height)
        pts = _chamfer_points(lr, 10)
        if disabled:
            pg.draw.polygon(ov, (14, 26, 42, 180), pts)
            pg.draw.polygon(ov, (50, 74, 96, 160), pts, 1)
            surf.blit(ov, (r.x - 6, r.y - 6))
            g.label(surf, text, r.center, 16, MUTED, center=True, shadow=False)
            return
        if active:
            pg.draw.polygon(ov, _rgba(color, 75), pts, 6)
        fill = _mix((10, 26, 48), color, 0.28 if active else 0.12)
        pg.draw.polygon(ov, _rgba(fill, 232), pts)
        pg.draw.polygon(ov, _rgba(_mix(color, WHITE, 0.35) if active else color, 240 if active else 170), pts, 2 if active else 1)
        surf.blit(ov, (r.x - 6, r.y - 6))
        g.label(surf, text, r.center, 16, WHITE if active else _mix(WHITE, color, 0.2), center=True, shadow=True)

    def _draw_subpage(self, surf, mouse, t):
        g = self.game
        theme_bg = self.theme_blur_art.get(g.theme, self.blur_art)
        if theme_bg:
            surf.blit(theme_bg, (0, 0))
        else:
            surf.blit(g.bg_cache, (0, 0))

        panel = pg.Rect(218, 76, 764, 628)
        border = RED if self.page in ("delete", "exit") else (PURPLE if self.page == "create" else CYAN)
        self._draw_chamfer_panel(surf, panel, border=border, cut=24)

        titles = {
            "profiles": "管理 / 切换档案",
            "create": "新建档案",
            "settings": "游戏设置",
            "delete": "删除档案",
            "exit": "退出指挥舱",
            "help": "操作说明",
        }
        g.label(surf, f"兔司令 · {g.theme_title}", (600, 118), 12, AMBER, center=True)
        g.label(surf, titles[self.page], (600, 158), 28, WHITE, center=True)
        pg.draw.line(surf, _mix((20, 40, 64), border, 0.65), (390, 192), (810, 192), 1)

        if self.page == "profiles":
            keys = list(g.profiles.data["profiles"])
            pages = max(1, (len(keys) + 4) // 5)
            self.index = min(self.index, pages - 1)
            for i, key in enumerate(keys[self.index * 5 : self.index * 5 + 5]):
                p = g.profiles.data["profiles"][key]
                is_active = key == g.profiles.data["active"]
                card = pg.Rect(270, 214 + i * 68, 660, 58)
                cs = pg.Surface(card.size, pg.SRCALPHA)
                pts = _chamfer_points(cs.get_rect(), 10)
                pg.draw.polygon(cs, (10, 28, 52, 224), pts)
                pg.draw.polygon(cs, _rgba(CYAN if is_active else (58, 94, 126), 230 if is_active else 160), pts, 2 if is_active else 1)
                surf.blit(cs, card.topleft)
                g.label(surf, p["name"], (card.x + 24, card.y + 10), 17, WHITE)
                if is_active:
                    nw = g.font(17, True).size(p["name"])[0]
                    br = pg.Rect(card.x + 34 + nw, card.y + 13, 46, 20)
                    pg.draw.rect(surf, _mix((10, 28, 52), GREEN, 0.25), br, border_radius=10)
                    pg.draw.rect(surf, GREEN, br, 1, border_radius=10)
                    g.label(surf, "当前", br.center, 11, GREEN, center=True, shadow=False)
                g.label(surf, self._draw_profile_stats_text(p), (card.x + 24, card.y + 34), 12, DIM, shadow=False)
                self._draw_subpage_button(surf, mouse, (card.right - 204, card.y + 9, 90, 40), "载入", ("select", key), CYAN)
                self._draw_subpage_button(surf, mouse, (card.right - 104, card.y + 9, 90, 40), "删除", ("delete", key), RED)

            if not keys:
                g.label(surf, "暂无用户档案", (600, 350), 20, DIM, center=True)

            self._draw_subpage_button(surf, mouse, (270, 582, 108, 44), "上一页", "prev", CYAN, disabled=self.index <= 0)
            g.label(surf, f"{self.index + 1} / {pages}", (428, 604), 14, DIM, center=True, shadow=False)
            self._draw_subpage_button(surf, mouse, (478, 582, 108, 44), "下一页", "next", CYAN, disabled=self.index >= pages - 1)
            self._draw_subpage_button(surf, mouse, (654, 582, 130, 44), "新建档案", "create", PURPLE)
            self._draw_subpage_button(surf, mouse, (800, 582, 130, 44), "返回", "main", AMBER)

        elif self.page == "create":
            g.label(surf, "请输入新的指挥官名称", (600, 248), 19, WHITE, center=True)
            g.label(surf, "支持中英文与数字，最多 16 个字符", (600, 280), 13, DIM, center=True)
            box = pg.Rect(340, 320, 520, 62)
            bs = pg.Surface((box.width + 16, box.height + 16), pg.SRCALPHA)
            pg.draw.rect(bs, _rgba(PURPLE, 56), bs.get_rect(), border_radius=14)
            surf.blit(bs, (box.x - 8, box.y - 8))
            pg.draw.rect(surf, (8, 22, 42), box, border_radius=10)
            pg.draw.rect(surf, PURPLE, box, 2, border_radius=10)
            caret = "▏" if int(t * 2.2) % 2 == 0 else ""
            g.label(surf, self.name + caret, (box.x + 22, box.y + 18), 22, WHITE, shadow=False)
            g.label(surf, f"{len(self.name)} / 16", (box.right - 18, box.centery), 12, AMBER if len(self.name) >= 14 else DIM, right=True, shadow=False)
            self._draw_subpage_button(surf, mouse, (375, 446, 210, 54), "创建档案", "create_confirm", AMBER)
            self._draw_subpage_button(surf, mouse, (615, 446, 210, 54), "返回", "main", CYAN)

        elif self.page == "settings":
            enabled = g.sound_enabled
            state_txt = "音效：开启" if enabled else "音效：静音"
            self._draw_subpage_button(surf, mouse, (320, 232, 560, 66), state_txt, "toggle_sound", CYAN if enabled else RED)
            g.label(surf, "选择游戏视觉主题（点击实时切换）", (600, 336), 14, DIM, center=True)
            cur_theme = getattr(g, "theme", "steel")
            for idx, (tid, title, tcol) in enumerate(THEME_OPTIONS):
                cx = 320 + (idx % 2) * 288
                cy = 368 + (idx // 2) * 74
                label = f"{title}  ·  当前" if tid == cur_theme else title
                self._draw_subpage_button(surf, mouse, (cx, cy, 272, 58), label, ("theme", tid), tcol)
            self._draw_subpage_button(surf, mouse, (490, 558, 220, 54), "返回主菜单", "main", AMBER)

        elif self.page == "help":
            rows = (
                ("↑ ↓ ← →", "移动机器人 / 推箱子"),
                ("Z", "撤销上一步操作"),
                ("R", "重置当前关卡"),
                ("Esc", "打开关卡列表 / 返回上一页"),
                ("T", "快速切换四套视觉主题"),
                ("M", "打开或返回游戏主菜单"),
                ("F11", "切换全屏 / 窗口模式"),
            )
            for i, (key_txt, desc) in enumerate(rows):
                y = 228 + i * 44
                kr = pg.Rect(330, y, 130, 32)
                pg.draw.rect(surf, (12, 30, 54), kr, border_radius=7)
                pg.draw.rect(surf, CYAN, kr, 1, border_radius=7)
                g.label(surf, key_txt, kr.center, 14, CYAN, center=True, shadow=False)
                g.label(surf, desc, (492, y + 6), 16, WHITE, shadow=True)
            self._draw_subpage_button(surf, mouse, (490, 566, 220, 52), "返回主菜单", "main", AMBER)

        else:
            if self.page == "delete":
                p = g.profiles.data["profiles"].get(self.target)
                prompt = f"永久删除「{p['name'] if p else ''}」？"
                detail = "该档案的关卡进度与最佳成绩将被删除，无法恢复。"
                action, back = "delete_confirm", "profiles"
            else:
                prompt, detail, action, back = "确定退出游戏？", "当前关卡进度与设置会自动保存。", "exit_confirm", "main"
            g.label(surf, prompt, (600, 290), 24, WHITE, center=True)
            g.label(surf, detail, (600, 336), 15, DIM, center=True)
            self._draw_subpage_button(surf, mouse, (375, 446, 210, 54), "确认", action, RED)
            self._draw_subpage_button(surf, mouse, (615, 446, 210, 54), "取消", back, CYAN)

        if self.message:
            mw = max(240, g.font(14, True).size(self.message)[0] + 48)
            mr = pg.Rect(600 - mw // 2, 628, mw, 36)
            pg.draw.rect(surf, (58, 18, 28), mr, border_radius=18)
            pg.draw.rect(surf, RED, mr, 1, border_radius=18)
            g.label(surf, self.message, mr.center, 14, WHITE, center=True, shadow=False)

    def render(self, surf, mouse):
        t = getattr(self.game, "anim_time", 0.0)
        dt = max(0.0, min(0.1, t - self._last_time)) if self._last_time else 1 / 60
        self._last_time = t
        if self.toast_timer > 0:
            self.toast_timer = max(0.0, self.toast_timer - dt)

        self.actions = []
        if self.page == "main":
            self._draw_main(surf, mouse, t)
        else:
            self._draw_subpage(surf, mouse, t)

    def activate(self, action):
        g = self.game
        g.sfx.play("click")
        if isinstance(action, tuple):
            kind, key = action
            if kind == "select":
                g.use_profile(key)
                self.show("main")
            elif kind == "theme":
                g._apply_theme(key)
                g._save_theme()
                self._notify(f"已切换主题：{g.theme_title}")
            else:
                self.target = key
                self.show("delete")
        elif action in ("main", "profiles", "create", "settings", "exit", "help"):
            self.show(action)
        elif action == "resume":
            if g.profiles.active:
                self.show("main")
                g.in_main_menu = False
            else:
                self.show("create")
        elif action == "create_confirm":
            try:
                key = g.profiles.create(self.name)
                g.use_profile(key)
                self.show("main")
            except ValueError as exc:
                self.message = str(exc)
        elif action == "toggle_sound":
            g.toggle_sound()
            self._notify("音效已开启" if g.sound_enabled else "音效已静音")
        elif action == "toggle_theme":
            g.toggle_theme()
            self._notify(f"已切换主题：{g.theme_title}")
        elif action == "fullscreen":
            g.toggle_fullscreen()
        elif action == "delete_confirm":
            g.profiles.delete(self.target)
            g.use_profile(g.profiles.data["active"])
            self.show("profiles")
        elif action == "exit_confirm":
            return False
        elif action in ("prev", "next"):
            count = max(1, (len(g.profiles.data["profiles"]) + 4) // 5)
            self.index = (self.index + (-1 if action == "prev" else 1)) % count
            self.focus = 0
        return True

    def event(self, e):
        if e.type == pg.TEXTINPUT and self.page == "create":
            self.name = (self.name + e.text)[:16]
            self.message = ""
        elif e.type == pg.KEYDOWN:
            if e.key == pg.K_ESCAPE:
                if self.page != "main":
                    self.show("profiles" if self.page == "delete" else "main")
                elif self.game.profiles.active:
                    return self.activate("resume")
            elif self.page == "create" and e.key == pg.K_BACKSPACE:
                self.name = self.name[:-1]
            elif self.page == "create" and e.key == pg.K_RETURN:
                return self.activate("create_confirm")
            elif e.key in (pg.K_UP, pg.K_LEFT, pg.K_DOWN, pg.K_RIGHT) and self.actions:
                limit = len(MAIN_BUTTONS) if self.page == "main" else len(self.actions)
                self.focus = (self.focus + (-1 if e.key in (pg.K_UP, pg.K_LEFT) else 1)) % limit
            elif e.key in (pg.K_RETURN, pg.K_SPACE) and self.actions:
                return self.activate(self.actions[self.focus % len(self.actions)][1])
        elif e.type == pg.MOUSEBUTTONUP and e.button == 1:
            for rect, action in self.actions:
                if rect.collidepoint(self.game.mousepos()):
                    return self.activate(action)
        return True
