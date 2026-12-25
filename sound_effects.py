from pathlib import Path

import pygame as pg


class SoundEffects:
    """Small, optional Pygame sound bank for game feedback."""

    def __init__(self, enabled=True):
        self.sounds = {}
        self.enabled = False
        if enabled:
            self.set_enabled(True)

    def set_enabled(self, enabled):
        if not enabled:
            self.enabled = False
            return
        if self.sounds:
            self.enabled = True
            return
        try:
            if not pg.mixer.get_init():
                pg.mixer.init()
            root = Path(__file__).resolve().parent / "assets" / "sounds"
            files = {
                "step": ("move_step.ogg", 0.24),
                "push": ("crate_push.ogg", 0.42),
                "goal": ("crate_goal.ogg", 0.38),
                "click": ("ui_click.ogg", 0.30),
                "back": ("ui_back.ogg", 0.28),
                "confirm": ("ui_confirm.ogg", 0.38),
            }
            for key, (filename, volume) in files.items():
                path = root / filename
                if path.is_file():
                    sound = pg.mixer.Sound(str(path))
                    sound.set_volume(volume)
                    self.sounds[key] = sound
            self.enabled = bool(self.sounds)
        except (pg.error, OSError):
            self.enabled = False
            self.sounds.clear()

    def play(self, key):
        sound = self.sounds.get(key) if self.enabled else None
        if sound is not None:
            try:
                sound.play()
            except pg.error:
                pass
