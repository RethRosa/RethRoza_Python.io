from pathlib import Path

import pygame

from .settings import ASSET_DIR


class AudioManager:
    """Gracefully uses audio files when present, but keeps the game playable without them."""

    def __init__(self) -> None:
        self.enabled = False
        self.music_state = None
        self.sfx: dict[str, pygame.mixer.Sound] = {}
        try:
            pygame.mixer.init()
            self.enabled = True
        except pygame.error:
            return
        self._load_sfx()

    def _load_sfx(self) -> None:
        sfx_dir = ASSET_DIR / "sounds" / "sfx"
        for path in sfx_dir.glob("*.wav"):
            try:
                self.sfx[path.stem] = pygame.mixer.Sound(path)
            except pygame.error:
                pass

    def play_sfx(self, name: str, volume: float = 1.0) -> None:
        sound = self.sfx.get(name)
        if not self.enabled or sound is None:
            return
        sound.set_volume(max(0.0, min(1.0, volume)))
        sound.play()

    def play_music(self, name: str, volume: float = 0.45) -> None:
        if not self.enabled or self.music_state == name:
            return
        path = self._music_path(name)
        if path is None:
            self.music_state = name
            return
        try:
            pygame.mixer.music.fadeout(500)
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(volume)
            pygame.mixer.music.play(-1)
            self.music_state = name
        except pygame.error:
            pass

    def _music_path(self, name: str) -> Path | None:
        music_dir = ASSET_DIR / "sounds" / "music"
        for ext in (".ogg", ".mp3", ".wav"):
            path = music_dir / f"{name}{ext}"
            if path.exists():
                return path
        return None
