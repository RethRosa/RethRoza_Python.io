from dataclasses import dataclass, field

import pygame

from .enemy import Enemy, Ghost
from .inventory import Item
from .settings import WORLD_HEIGHT, WORLD_WIDTH


@dataclass
class Door:
    rect: pygame.Rect
    target: str
    spawn: tuple[int, int]
    label: str
    requires: str | None = None
    requires_used: str | None = None
    requires_clear: bool = False


@dataclass
class LevelItem:
    item: Item
    rect: pygame.Rect
    message: str


@dataclass
class Level:
    key: str
    title: str
    objective: str
    wall_rects: list[pygame.Rect]
    doors: list[Door]
    items: list[LevelItem] = field(default_factory=list)
    enemies: list[Enemy] = field(default_factory=list)
    story: str = ""
    tutorial_title: str = ""
    tutorial_lines: list[str] = field(default_factory=list)
    difficulty: int = 1
    requires_flashlight: bool = False
    visited: bool = False


def r(x: int, y: int, w: int, h: int) -> pygame.Rect:
    return pygame.Rect(x, y, w, h)


def item(name: str, description: str, kind: str, x: int, y: int, message: str) -> LevelItem:
    return LevelItem(Item(name, description, kind), r(x, y, 26, 26), message)


def border_walls() -> list[pygame.Rect]:
    return [
        r(0, 0, WORLD_WIDTH, 22),
        r(0, WORLD_HEIGHT - 22, WORLD_WIDTH, 22),
        r(0, 0, 22, WORLD_HEIGHT),
        r(WORLD_WIDTH - 22, 0, 22, WORLD_HEIGHT),
    ]


def build_levels() -> dict[str, Level]:
    levels: dict[str, Level] = {}

    levels["gate"] = Level(
        "gate",
        "Level 1A - Mansion Gate",
        "Enter the mansion.",
        border_walls() + [r(160, 120, 520, 24), r(160, 120, 24, 230), r(656, 120, 24, 230)],
        [Door(r(398, 96, 70, 34), "hall", (420, 460), "Mansion Door")],
        story="Rain needles the iron gate. Voss Mansion waits past the fog, its front door open by a hand you cannot see.",
        tutorial_title="Movement Controls",
        tutorial_lines=["WASD or Arrow Keys = Move", "SHIFT = Run", "E = Interact with doors, items, and tutorials"],
        difficulty=1,
    )

    levels["hall"] = Level(
        "hall",
        "Level 1B - Entrance Hall",
        "Find Sam's Bag and defeat the spider to continue.",
        border_walls() + [r(270, 140, 360, 30), r(400, 250, 60, 140), r(92, 250, 150, 24), r(620, 250, 150, 24)],
        [
            Door(r(20, 210, 30, 95), "library", (760, 270), "Library", requires_clear=True),
            Door(r(810, 210, 30, 95), "dining", (60, 270), "Dining Hall", requires_clear=True),
            Door(r(390, 500, 80, 30), "gate", (420, 130), "Outside"),
        ],
        [
            item("Sam's Bag", "Sam's torn field bag. It proves Sam reached the mansion alive.", "story", 260, 315, "You found Sam's bag. The straps are slashed, not torn."),
            item("Flashlight", "A heavy flashlight for dark areas. This looks important for basement exploration.", "tool", 320, 315, "You pick up Sam's flashlight. The beam coughs to life. This will be useful later."),
            item("Sam's Note 1", "Alex, if you find this, do not trust the basement lights.", "note", 560, 315, "Sam's handwriting shakes across the paper."),
        ],
        [
            Enemy(
                "Mutated Laboratory Spider",
                (680, 345),
                [(680, 345), (610, 360), (650, 430)],
                speed=80,
                damage_per_sec=5,
                hp=20,
                color=(84, 58, 92),
                behavior="chase",
                drop="Battery",
                chase_radius=150,
            )
        ],
        story="The entrance hall smells of old dust and burnt chemicals. Sam's bag lies ripped open near the staircase.",
        tutorial_title="Inventory and Combat",
        tutorial_lines=["Press I to open Inventory. Use Up/Down to select an item.", "Press U or Enter to USE the selected item.", "Press F to attack. Defeat the spider to continue."],
        difficulty=1,
    )

    levels["library"] = Level(
        "library",
        "Level 2 - Library",
        "Watch enemy patrols, find the crowbar, and unblock the exit.",
        border_walls() + [r(120, 90, 42, 370), r(382, 90, 42, 370), r(515, 70, 42, 410), r(650, 90, 42, 370)],
        [Door(r(810, 230, 30, 85), "hall", (70, 255), "Entrance Hall", requires_used="Crowbar")],
        [
            item("Voss Journal", "Voss believed grief could be distilled into power.", "journal", 715, 110, "The journal pages are stained with silver ash."),
            item("Torn Note", "The chamber seal weakens when the right chemical is added.", "note", 170, 465, "A torn note names the experiment but not the cost."),
            item("Basement Key", "Cold brass key marked B-LAB. It opens the basement access.", "key", 720, 455, "You found the basement key. This looks important."),
            item("Crowbar", "A rusted crowbar for forcing blocked doors, moving obstacles, and breaking weak barriers.", "tool", 335, 465, "You found a crowbar. It could help force open blocked paths."),
        ],
        [
            Enemy("Shadow Figure", (420, 250), [(430, 120), (430, 450), (720, 450), (720, 120)], 145, 10, 30, (30, 24, 42), "patrol")
        ],
        story="Bookcases lean like witnesses. A small shadow moves against the lantern glow, then moves again without a body.",
        tutorial_title="Enemy Awareness",
        tutorial_lines=["Enemies can patrol rooms and damage you on contact.", "Monitor your HP in the HUD.", "Find Crowbar, open Inventory, select Crowbar, then USE it."],
        difficulty=2,
    )

    levels["dining"] = Level(
        "dining",
        "Level 3 - Dining Hall",
        "Learn healing and push through to the kitchen.",
        border_walls() + [r(190, 150, 520, 48), r(190, 330, 520, 48), r(220, 220, 100, 65), r(535, 220, 100, 65)],
        [
            Door(r(20, 230, 30, 85), "hall", (760, 255), "Entrance Hall"),
            Door(r(810, 230, 30, 85), "kitchen", (60, 265), "Kitchen", requires_clear=True),
        ],
        [item("Dinner Clue", "Voss invited no guests after the explosion. The table is still set for three.", "note", 420, 255, "The note smells faintly of smoke.")],
        [
            Enemy("Crawling Phantom", (640, 265), [(640, 265), (460, 225), (280, 280), (520, 360)], 115, 10, 40, (94, 96, 125), "chase", "Small Health", chase_radius=185)
        ],
        story="The dining table is set with cracked plates. One chair is pulled back as if someone just stood up.",
        tutorial_title="Healing System",
        tutorial_lines=["Medical Kits and small health items restore HP.", "Open Inventory, select a healing item, then USE it.", "Some defeated enemies drop survival supplies."],
        difficulty=3,
    )

    levels["kitchen"] = Level(
        "kitchen",
        "Level 4 - Kitchen",
        "Collect chemicals and survive the Chemical Rat.",
        border_walls() + [r(95, 95, 690, 34), r(95, 405, 690, 34), r(120, 175, 80, 180), r(660, 175, 80, 180)],
        [
            Door(r(20, 230, 30, 85), "dining", (760, 260), "Dining Hall"),
            Door(r(390, 20, 90, 30), "upper", (420, 455), "Stairs Up", requires_clear=True),
        ],
        [
            item("Chemical Vial", "A violet reagent needed to destabilize Voss's preserved experiment in the final chamber.", "chemical", 330, 250, "The vial is warm even through the glass. This item may be useful later."),
            item("Medical Kit", "Restores 50 HP when used.", "medical", 520, 250, "You found a medical kit."),
            item("Battery", "Restores a large amount of flashlight charge.", "battery", 430, 155, "You found a spare battery."),
        ],
        [
            Enemy("Chemical Rat", (610, 320), [(610, 320), (520, 160), (270, 180), (330, 365)], 135, 12, 50, (108, 146, 68), "chase", None, chase_radius=210)
        ],
        story="Broken jars glitter on the tiles. A sink drips black water in careful, timed drops.",
        tutorial_title="Crafting System",
        tutorial_lines=["Chemicals become important later.", "Collect Chemical Vial and keep it for the final chamber.", "More dangerous enemies now have higher HP and damage."],
        difficulty=4,
    )

    levels["upper"] = Level(
        "upper",
        "Level 5 - Upper Hallway",
        "Escape Dr. Voss and search the bedroom. The basement needs a key.",
        border_walls() + [r(120, 128, 620, 35), r(120, 382, 620, 35), r(390, 190, 80, 160)],
        [
            Door(r(110, 220, 30, 90), "bedroom", (720, 255), "Bedroom"),
            Door(r(405, 500, 85, 30), "kitchen", (425, 70), "Kitchen"),
            Door(r(810, 220, 30, 90), "stairs", (60, 255), "Basement Stairs", "Basement Key"),
        ],
        enemies=[Ghost((620, 240), [(620, 220), (220, 220), (220, 340), (620, 340)], damage=15, speed=128, attack_interval=2.0)],
        story="A burnt figure flickers at the far end of the corridor. 'Leave my work,' Dr. Voss whispers, 'or become part of it.'",
        tutorial_title="Danger Level Increased",
        tutorial_lines=["Dr. Voss cannot be killed.", "Some enemies are chase threats, not combat targets.", "Run, break line of movement, and escape through doors."],
        difficulty=5,
    )

    levels["bedroom"] = Level(
        "bedroom",
        "Level 6 - Bedroom",
        "Investigate Sam's note and defeat the Ghost Child.",
        border_walls() + [r(130, 105, 220, 140), r(530, 320, 220, 60), r(475, 90, 50, 260)],
        [Door(r(810, 230, 30, 90), "upper", (150, 260), "Upper Hallway", requires_clear=True)],
        [
            item("Sam's Note 2", "I hear Voss below me. If Alex comes, tell them the violet vial breaks the seal.", "note", 610, 260, "Sam was here. Recently."),
            item("Medical Kit", "Restores 50 HP when used.", "medical", 205, 180, "You found a medical kit tucked under the bed."),
        ],
        [Enemy("Ghost Child", (275, 310), [(275, 310), (400, 420), (700, 250), (330, 140)], 100, 8, 45, (138, 164, 190), "chase", None, chase_radius=185, attack_interval=1.6)],
        story="The bedroom window is nailed shut from the inside. Someone scratched a sunrise into the wall.",
        tutorial_title="Story Investigation",
        tutorial_lines=["Notes and journals reveal what happened to Sam and Voss.", "Collect story clues before rushing forward.", "Enemies now punish standing still."],
        difficulty=6,
    )

    levels["stairs"] = Level(
        "stairs",
        "Level 7 - Basement Stairs",
        "Manage flashlight battery and survive the Shadow Stalker.",
        border_walls() + [r(190, 115, 480, 30), r(190, 245, 480, 30), r(190, 375, 480, 30)],
        [
            Door(r(20, 230, 30, 90), "upper", (760, 255), "Upper Hallway"),
            Door(r(810, 230, 30, 90), "lab", (70, 255), "Basement Laboratory", requires_clear=True),
        ],
        items=[item("Battery", "Restores a large amount of flashlight charge.", "battery", 420, 305, "You found a fresh battery beside the stairs.")],
        enemies=[Enemy("Shadow Stalker", (590, 280), [(590, 280), (270, 140), (650, 420), (250, 420)], 108, 8, 50, (24, 18, 28), "chase", None, chase_radius=200, attack_interval=1.7)],
        requires_flashlight=True,
        story="The basement stairs drink the flashlight beam. Without it, the dark feels solid enough to touch.",
        tutorial_title="Flashlight Management",
        tutorial_lines=["Watch the Battery meter.", "Darkness increases danger and hurts you when the battery dies.", "Use Battery from Inventory when the light gets weak."],
        difficulty=7,
    )

    levels["lab"] = Level(
        "lab",
        "Level 8 - Basement Laboratory",
        "Prepare for the ending and defeat the Mutated Experiment.",
        border_walls() + [r(160, 115, 560, 38), r(160, 390, 560, 38), r(250, 205, 100, 110), r(530, 205, 100, 110)],
        [
            Door(r(20, 230, 30, 90), "stairs", (760, 255), "Basement Stairs"),
            Door(r(810, 230, 30, 90), "final", (70, 255), "Final Chamber", requires_clear=True),
        ],
        [
            item("Lab Journal", "Voss trapped himself in the experiment's field. Destroying it frees every soul bound here.", "journal", 420, 215, "The lab journal confirms Sam is trapped beyond the final chamber."),
            item("Medical Kit", "Restores 50 HP when used.", "medical", 300, 345, "You found an emergency medical kit near Sam's chamber."),
        ],
        [Enemy("Mutated Experiment", (610, 275), [(610, 275), (420, 430), (260, 260), (440, 120)], 105, 10, 70, (151, 70, 80), "chase", "Medical Kit", chase_radius=210, attack_interval=2.0)],
        story="Sam pounds weakly from behind reinforced glass. 'Alex! The chamber controls are through there!'",
        tutorial_title="Boss Preparation",
        tutorial_lines=["This mini-boss has high HP and damage.", "Use inventory wisely and save healing items.", "You are close to the final decision."],
        difficulty=8,
    )

    levels["final"] = Level(
        "final",
        "Level 9 - Final Chamber",
        "Defeat the final summons, then reach Sam and the experiment.",
        border_walls() + [r(330, 140, 210, 220), r(120, 90, 90, 360), r(660, 90, 90, 360)],
        [Door(r(20, 230, 30, 90), "lab", (760, 255), "Laboratory")],
        enemies=[
            Enemy("Final Shadow", (610, 140), [(610, 140), (705, 360), (450, 405)], 105, 7, 35, (36, 28, 48), "chase", chase_radius=205, attack_interval=1.8),
            Enemy("Voss Summon", (245, 410), [(245, 410), (290, 145), (580, 410)], 95, 6, 30, (68, 56, 92), "chase", chase_radius=190, attack_interval=1.8),
            Enemy("Unstable Experiment", (700, 270), [(700, 270), (575, 390), (560, 145)], 80, 8, 45, (145, 70, 84), "chase", chase_radius=180, attack_interval=2.0),
        ],
        story="Sam is trapped but alive beside Voss's unfinished experiment. Dr. Voss whispers that if Alex completes it, every answer will be revealed.",
        tutorial_title="Final Decision",
        tutorial_lines=["Defeat 1-3 final enemies first.", "After combat ends, choose whether to help Sam or complete the experiment.", "Combat stops permanently after the final wave."],
        difficulty=9,
    )

    return levels
