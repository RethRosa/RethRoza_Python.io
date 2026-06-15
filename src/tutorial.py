from dataclasses import dataclass


@dataclass
class Tutorial:
    key: str
    title: str
    lines: list[str]
    duration: float = 7.0


class TutorialManager:
    def __init__(self) -> None:
        self.seen: set[str] = set()
        self.current: Tutorial | None = None
        self.queue: list[Tutorial] = []
        self.timer = 0.0

    def show_once(self, key: str, title: str, lines: list[str], duration: float = 7.0) -> bool:
        if key in self.seen:
            return False
        self.seen.add(key)
        self._push(Tutorial(key, title, lines, duration))
        return True

    def show(self, key: str, title: str, lines: list[str], duration: float = 7.0) -> None:
        self.seen.add(key)
        self._push(Tutorial(key, title, lines, duration))

    def _push(self, tutorial: Tutorial) -> None:
        if self.current is None:
            self.current = tutorial
            self.timer = tutorial.duration
        else:
            self.queue.append(tutorial)

    def update(self, dt: float) -> None:
        if self.current is None:
            return
        self.timer -= dt
        if self.timer <= 0:
            self.dismiss()

    def dismiss(self) -> None:
        if self.queue:
            self.current = self.queue.pop(0)
            self.timer = self.current.duration
        else:
            self.current = None
            self.timer = 0.0
