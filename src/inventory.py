from dataclasses import dataclass


@dataclass(frozen=True)
class Item:
    name: str
    description: str
    kind: str = "story"


class Inventory:
    def __init__(self) -> None:
        self.items: list[Item] = []
        self.selected_index = 0

    def add(self, item: Item) -> None:
        if not self.has(item.name):
            self.items.append(item)
            self.selected_index = min(self.selected_index, max(0, len(self.items) - 1))

    def remove(self, name: str) -> bool:
        for item in self.items:
            if item.name == name:
                self.items.remove(item)
                self.selected_index = min(self.selected_index, max(0, len(self.items) - 1))
                return True
        return False

    def has(self, name: str) -> bool:
        return any(item.name == name for item in self.items)

    def names(self) -> list[str]:
        return [item.name for item in self.items]

    def selected(self) -> Item | None:
        if not self.items:
            return None
        self.selected_index %= len(self.items)
        return self.items[self.selected_index]

    def move_selection(self, amount: int) -> None:
        if self.items:
            self.selected_index = (self.selected_index + amount) % len(self.items)

    def story_items(self) -> list[Item]:
        return [item for item in self.items if item.kind in {"note", "journal", "story"}]
