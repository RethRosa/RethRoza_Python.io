import math
import random
import sys
from textwrap import wrap

import pygame

from .audio_manager import AudioManager
from .inventory import Item
from .level import Door, Level, LevelItem, build_levels
from .player import Player
from .settings import (
    ASSET_DIR,
    COLOR_ACCENT,
    COLOR_BG,
    COLOR_DOOR,
    COLOR_GHOST,
    COLOR_ITEM,
    COLOR_MUTED,
    COLOR_PANEL,
    COLOR_PANEL_EDGE,
    COLOR_PLAYER,
    COLOR_TEXT,
    COLOR_WALL,
    DARKNESS_ALPHA,
    FLASHLIGHT_DRAIN_PER_SEC,
    FLASHLIGHT_MAX_BATTERY,
    FLASHLIGHT_RECHARGE_AMOUNT,
    FPS,
    PLAYER_MAX_HP,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    WORLD_HEIGHT,
    WORLD_OFFSET_X,
    WORLD_OFFSET_Y,
    WORLD_WIDTH,
)
from .tutorial import TutorialManager


class GameManager:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("The Cursed LAB")
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 26)
        self.small_font = pygame.font.Font(None, 21)
        self.title_font = pygame.font.Font(None, 42)
        self.audio = AudioManager()
        self.sprites = self._load_sprites()
        self.levels = build_levels()
        self.current_level: Level = self.levels["gate"]
        self.player = Player((420, 420))
        self.dialogue: list[str] = [
            "Dr. Alex Mercer arrives at Voss Mansion after Sam's distress call. Press E near doors and items. Press I for inventory."
        ]
        self.inventory_open = False
        self.used_items: set[str] = set()
        self.game_state = "title"
        self.ending_text: list[str] = []
        self.message_timer = 0.0
        self.last_message = ""
        self.whisper_timer = random.uniform(24, 45)
        self.heartbeat_timer = 0.0
        self.boss_summon_timer = 5.0
        self.attack_flash_timer = 0.0
        self.fade_alpha = 0
        self.tutorials = TutorialManager()
        self.final_choice_open = False
        self.final_review_open = False
        self.final_phase = "inactive"
        self.final_combat_locked = False
        self.final_dialogue_triggered = False
        self.sam_rect = pygame.Rect(558, 245, 28, 34)
        self.voss_rect = pygame.Rect(640, 180, 34, 46)
        self.experiment_rect = pygame.Rect(378, 175, 112, 140)
        self.sam_following = False
        self.final_choice_index = 0
        self.experiment_step = 0
        self.experiment_started = False
        self.explosion_timer = 0.0
        self.experiment_steps = [
            ("Place Chemical Vial", "Chemical Vial", "Alex locks the Chemical Vial into the cracked injector."),
            ("Insert Research Notes", "Lab Journal", "Alex feeds the gathered research notes into Voss's console."),
            ("Activate Generator", None, "The generator coughs awake. Blue light crawls across the chamber."),
            ("Use Voss Journal Formula", "Voss Journal", 'Dr. Voss smiles as Alex completes the final calculation. Then he whispers, "No... something is wrong..."'),
        ]

    def _load_sprites(self) -> dict[str, pygame.Surface]:
        sprites = {
            "sam":      self._load_sprite("sam.png",      (34, 48)),
            "dr_voss":  self._load_sprite("dr_voss.png",  (44, 68)),
            # Inventory items
            "bag":       self._load_sprite("bag.png",       (52, 52)),
            "vial":      self._load_sprite("vial.png",      (44, 52)),
            "medkit":    self._load_sprite("medkit.png",    (52, 44)),
            "torn_note": self._load_sprite("torn_note.png", (48, 48)),
            "sam_note":  self._load_sprite("sam_note.png",  (48, 48)),
            "lab_journal":self._load_sprite("lab_journal.png",(52,44)),
            "battery":    self._load_sprite("battery.png",   (48, 48)),
            "flashlight": self._load_sprite("flashlight.png",(48, 48)),
            "key":        self._load_sprite("key.png",       (48, 48)),
            "crowbar":    self._load_sprite("crowbar.png",   (48, 48)),
            # Room objects
            "bookshelf":  self._load_sprite("bookshelf.png",        (120,100)),
            "dining_table":self._load_sprite("dining_table.png",    (160, 90)),
            "bed":        self._load_sprite("bed.png",               (140, 90)),
            "glass_chamber":self._load_sprite("glass_chamber.png",  ( 90,130)),
            "experiment_machine":self._load_sprite("experiment_machine.png",(100,130)),
            # Enemy
            "shadow":     self._load_sprite("shadow.png",           ( 55, 90)),
        }
        # Load Alex animated frames
        frame_dir   = ASSET_DIR / "images" / "alex_frames"
        self.alex_frames: dict[str, list[pygame.Surface]] = {}
        frame_counts = {"down": 4, "left": 4, "right": 4, "up": 6}
        TARGET_H = 48
        for direction, count in frame_counts.items():
            frames = []
            for i in range(count):
                fpath = frame_dir / f"{direction}_{i}.png"
                if fpath.exists():
                    try:
                        img = pygame.image.load(str(fpath)).convert_alpha()
                        oh  = img.get_height(); ow = img.get_width()
                        nw  = max(1, int(ow * TARGET_H / oh))
                        img = pygame.transform.smoothscale(img, (nw, TARGET_H))
                        frames.append(img)
                    except pygame.error:
                        frames.append(self._make_fallback(TARGET_H))
                else:
                    frames.append(self._make_fallback(TARGET_H))
            self.alex_frames[direction] = frames
        self.alex_frames["idle"] = [self.alex_frames["down"][0]]
        self.alex_anim_timer     = 0.0
        return sprites

    def _make_fallback(self, size: int) -> pygame.Surface:
        s = pygame.Surface((size, size), pygame.SRCALPHA)
        s.fill((70, 168, 205, 200))
        return s

    def _load_sprite(self, filename: str, size: tuple[int, int]) -> pygame.Surface | None:
        path = ASSET_DIR / "images" / filename
        if not path.exists():
            return None
        try:
            image = pygame.image.load(path).convert_alpha()
            # image.set_colorkey(image.get_at((0, 0)))
            return pygame.transform.smoothscale(image, size)
        except pygame.error:
            return None

    def _draw_sprite(self, surface: pygame.Surface, name: str, rect: pygame.Rect, fallback_color, radius: int = 5) -> None:
        sprite = self.sprites.get(name)
        if sprite is None:
            pygame.draw.rect(surface, fallback_color, rect, border_radius=radius)
            return
        draw_rect = sprite.get_rect(center=rect.center)
        surface.blit(sprite, draw_rect)

    def run(self) -> None:
        while True:
            dt = self.clock.tick(FPS) / 1000
            self._handle_events()
            if self.game_state == "playing":
                self._update(dt)
            self._draw()

    def _handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN and self.game_state == "playing":
                self._handle_mouse_click(event.pos)
            if event.type != pygame.KEYDOWN:
                continue
            if self.game_state == "title" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._start_game()
            elif self.game_state in {"good_ending", "bad_ending", "dead"} and event.key == pygame.K_r:
                self.__init__()
            elif self.game_state == "playing":
                self._handle_play_key(event.key)

    def _handle_play_key(self, key: int) -> None:
        if key == pygame.K_e and self.tutorials.current is not None:
            self.tutorials.dismiss()
        elif self.current_level.key == "final" and self.final_phase == "story" and key in (pygame.K_e, pygame.K_SPACE, pygame.K_RETURN):
            self._advance_dialogue()
        elif self.current_level.key == "final" and self.final_phase == "choice" and key in (pygame.K_UP, pygame.K_w):
            self.final_choice_index = (self.final_choice_index - 1) % 2
        elif self.current_level.key == "final" and self.final_phase == "choice" and key in (pygame.K_DOWN, pygame.K_s):
            self.final_choice_index = (self.final_choice_index + 1) % 2
        elif self.current_level.key == "final" and self.final_phase == "choice" and key in (pygame.K_RETURN, pygame.K_e):
            self._confirm_final_choice()
        elif self.current_level.key == "final" and self.final_phase in {"experiment", "experiment_overload"} and key == pygame.K_e:
            if self.dialogue:
                self._advance_dialogue()
                if self.final_phase == "experiment_overload" and not self.dialogue:
                    self._start_explosion()
            else:
                self._try_experiment_step()
        elif key == pygame.K_i:
            self.inventory_open = not self.inventory_open
        elif self.inventory_open and key in (pygame.K_UP, pygame.K_w):
            self.player.inventory.move_selection(-1)
        elif self.inventory_open and key in (pygame.K_DOWN, pygame.K_s):
            self.player.inventory.move_selection(1)
        elif self.inventory_open and key in (pygame.K_u, pygame.K_RETURN):
            self._use_selected_item()
        elif key == pygame.K_f:
            self._attack()
        elif key == pygame.K_h:
            self._use_medkit()
        elif key == pygame.K_b:
            self._use_battery()
        elif key == pygame.K_e:
            self._interact()
        elif key == pygame.K_v and self.current_level.key == "final" and self.final_phase == "choice":
            self.final_review_open = not self.final_review_open
        elif key == pygame.K_1 and self.current_level.key == "final" and self.final_phase == "choice":
            self._choose_help_sam()
        elif key == pygame.K_2 and self.current_level.key == "final" and self.final_phase == "choice":
            self._choose_experiment()
        elif key in (pygame.K_SPACE, pygame.K_RETURN):
            self._advance_dialogue()

    def _handle_mouse_click(self, pos: tuple[int, int]) -> None:
        if self.current_level.key != "final" or self.final_phase != "choice":
            return
        help_rect, experiment_rect = self._final_choice_option_rects()
        if help_rect.collidepoint(pos):
            self.final_choice_index = 0
            self._confirm_final_choice()
        elif experiment_rect.collidepoint(pos):
            self.final_choice_index = 1
            self._confirm_final_choice()

    def _advance_dialogue(self) -> None:
        if self.dialogue:
            self.dialogue.pop(0)

    def _update(self, dt: float) -> None:
        self.tutorials.update(dt)
        self.player.update(dt)
        # Advance Alex animation frame
        self.alex_anim_timer += dt
        anim_speed = 0.10
        if self.alex_anim_timer >= anim_speed:
            self.alex_anim_timer = 0.0
            direction = self.player.anim_direction if self.player.anim_moving else "idle"
            frames = self.alex_frames.get(direction, self.alex_frames["down"])
            self.player.anim_frame = (self.player.anim_frame + 1) % len(frames)
        self.attack_flash_timer = max(0.0, self.attack_flash_timer - dt)
        keys = pygame.key.get_pressed()
        self._update_final_story_gate()
        self._final_battle_safety_check()
        movement_paused = self.current_level.key == "final" and self.final_phase in {"story", "choice"}
        moved = False if movement_paused else self.player.move(dt, keys, self.current_level.wall_rects)
        self._update_sam_follower(dt)
        if moved and self.player.inventory.has("Flashlight"):
            drain = FLASHLIGHT_DRAIN_PER_SEC * (1.55 if keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT] else 1.0)
            self.player.flashlight_battery = max(0, self.player.flashlight_battery - drain * dt)

        if self.message_timer > 0:
            self.message_timer -= dt
        self.heartbeat_timer = max(0.0, self.heartbeat_timer - dt)

        chase_active = False
        combat_disabled = self.final_combat_locked or self.final_phase in {"story", "choice", "free_sam", "escape", "experiment", "experiment_overload"}
        if not combat_disabled:
            for enemy in self.current_level.enemies:
                enemy.tick_combat(dt)
                enemy.update(dt, self.player.rect, self.current_level.wall_rects)
                if enemy.rect.colliderect(self.player.rect) and enemy.can_attack():
                    if self.player.damage(enemy.damage_per_sec):
                        enemy.mark_attacked()
                        self.audio.play_sfx("enemy_attack", 0.25)
                chase_active = chase_active or getattr(enemy, "is_chasing", False)

        self.audio.play_music("chase" if chase_active else "exploration")
        self._update_danger_audio(chase_active)
        self._update_boss(dt)
        self._update_escape_sequence()
        self._update_explosion(dt)
        self._update_experiment_prompt()
        self._update_whispers(dt)

        if self.current_level.requires_flashlight and self.player.flashlight_battery <= 0:
            self.player.damage(6)
            self._set_message("The dark closes in. You need battery power.")

        if self.player.flashlight_battery < 30 and random.random() < 0.012:
            self.audio.play_sfx("flashlight_flicker", 0.45)

        if self.player.health <= 0:
            self.game_state = "dead"
            self.ending_text = [
                "The mansion becomes quiet.",
                "When sunrise reaches the windows, Dr. Alex Mercer is no longer among the living.",
                "Press R to restart.",
            ]

    def _start_game(self) -> None:
        self.game_state = "playing"
        self.current_level.visited = True
        self.audio.play_music("exploration")
        self.dialogue.append(self.current_level.story)
        self._show_level_tutorial(self.current_level)

    def _update_whispers(self, dt: float) -> None:
        haunted = self.current_level.key in {"upper", "stairs", "lab", "final"}
        self.whisper_timer -= dt * (1.8 if haunted else 1.0)
        if self.whisper_timer <= 0:
            self.audio.play_sfx("ghost_whisper", 0.55)
            self._set_message(random.choice(["A whisper slides through the walls.", "Something says Sam's name behind you.", "Voss breathes beside your ear."]))
            self.whisper_timer = random.uniform(18, 38)

    def _interact(self) -> None:
        if self.current_level.key == "final":
            if self.final_phase == "battle":
                self._set_message("Defeat the final enemies first.")
                return
            if self.final_phase == "free_sam":
                self._try_free_sam()
                return
            if self.final_phase == "experiment":
                self._try_experiment_step()
                return
            if self.final_phase == "choice":
                self._open_final_choice()
                return

        for level_item in list(self.current_level.items):
            if self.player.rect.inflate(28, 28).colliderect(level_item.rect):
                self._collect_item(level_item)
                return

        for door in self.current_level.doors:
            if self.player.rect.inflate(34, 34).colliderect(door.rect):
                self._enter_door(door)
                return

        self._set_message("Nothing answers.")

    def _collect_item(self, level_item) -> None:
        item = level_item.item
        self.player.inventory.add(item)
        self.current_level.items.remove(level_item)
        self.audio.play_sfx("item_pickup", 0.65)
        self.dialogue.append(level_item.message)
        if item.kind in {"note", "journal"}:
            self.dialogue.append(item.description)
        self._show_item_tutorial(item)

    def _enter_door(self, door: Door) -> None:
        if self.current_level.key == "final" and self.final_phase != "escape":
            self._set_message("You cannot leave until this is resolved.")
            return
        if door.requires and not self.player.inventory.has(door.requires):
            self.audio.play_sfx("door_locked", 0.55)
            self._set_message(f"{door.label} is locked. You need {door.requires}.")
            return
        if door.requires_used and door.requires_used not in self.used_items:
            self.audio.play_sfx("door_locked", 0.55)
            self._set_message(f"A fallen bookshelf blocks the exit. Use {door.requires_used} from Inventory.")
            return
        if door.requires_clear and self._living_blocking_enemies() and self.final_phase != "escape":
            self.audio.play_sfx("door_locked", 0.55)
            self._set_message("Defeat the enemy in this room before continuing.")
            return
        if door.target == "stairs" and not self.player.inventory.has("Flashlight"):
            self._set_message("The stairwell is too dark without a flashlight.")
            return
        self.current_level = self.levels[door.target]
        self.player.rect.topleft = door.spawn
        if door.target == "final":
            self._start_final_sequence()
        elif self.sam_following:
            self.sam_rect.topleft = (self.player.rect.x - 38, self.player.rect.y + 10)
            self.current_level.enemies.clear()
            self.current_level.objective = "Escape the Mansion with Sam."
        self.audio.play_sfx("door_open", 0.6)
        if not self.current_level.visited:
            self.current_level.visited = True
            self.dialogue.append(self.current_level.story)
            self._show_level_tutorial(self.current_level)

    def _living_blocking_enemies(self) -> list:
        return [enemy for enemy in self.current_level.enemies if enemy.can_be_killed and enemy.hp > 0]

    def _attack(self) -> None:
        if self.current_level.key == "final" and self.final_combat_locked:
            self._set_message("Combat is over. Focus on Sam and the experiment.")
            return
        if self.player.attack_cooldown > 0:
            return
        self.player.attack_cooldown = 0.45
        self.attack_flash_timer = 0.12
        hitbox = self.player.attack_rect()
        hit_any = False
        damage = 28 if self.current_level.difficulty >= 6 else 20
        for enemy in list(self.current_level.enemies):
            if not hitbox.colliderect(enemy.rect):
                continue
            hit_any = True
            if enemy.take_damage(damage):
                self._defeat_enemy(enemy)
            elif not enemy.can_be_killed:
                self._set_message(f"{enemy.name} cannot be killed. Run.")
                self.tutorials.show_once("invulnerable_enemy", "Not All Enemies Can Be Defeated", ["Dr. Voss cannot be killed.", "Escape is the best option when a ghost is hunting you."], 6.0)
        self.audio.play_sfx("enemy_attack" if hit_any else "swing", 0.35)
        if not hit_any:
            self._set_message("Your attack hits only dust.")

    def _defeat_enemy(self, enemy) -> None:
        self.current_level.enemies.remove(enemy)
        self._set_message(f"{enemy.name} defeated.")
        if enemy.drop:
            drop = self._drop_item(enemy.drop, enemy.rect.center)
            self.current_level.items.append(drop)
            self.dialogue.append(f"{enemy.name} dropped {enemy.drop}.")
        if self.current_level.key == "final" and self.final_phase == "battle" and not self._living_blocking_enemies():
            self._complete_final_battle()

    def _drop_item(self, name: str, center: tuple[int, int]) -> LevelItem:
        descriptions = {
            "Battery": ("Restores flashlight charge.", "battery", "A battery rolls across the floor."),
            "Small Health": ("Restores 25 HP when used.", "medical_small", "A small health ampoule drops nearby."),
            "Medical Kit": ("Restores 50 HP when used.", "medical", "A medical kit falls from the broken experiment shell."),
        }
        description, kind, message = descriptions[name]
        rect = pygame.Rect(center[0] - 13, center[1] - 13, 26, 26)
        return LevelItem(Item(name, description, kind), rect, message)

    def _use_selected_item(self) -> None:
        selected = self.player.inventory.selected()
        if selected is None:
            self._set_message("Inventory is empty.")
            return
        if selected.name == "Crowbar" and self.current_level.key == "library":
            self.used_items.add("Crowbar")
            self._set_message("You pry the bookshelf away from the exit.")
            self.audio.play_sfx("door_open", 0.5)
        elif selected.kind == "medical":
            self._use_medkit()
        elif selected.kind == "medical_small":
            self.player.inventory.remove(selected.name)
            self.player.heal(25)
            self._set_message("You use the small health item.")
        elif selected.kind == "battery":
            self._use_battery()
        elif selected.kind in {"note", "journal", "story"}:
            self.dialogue.append(selected.description)
        elif selected.name == "Chemical Vial" and self.current_level.key == "final":
            self._set_message("Use the Chemical Vial at the Experiment Machine.")
        else:
            self._set_message(f"{selected.name} cannot be used here.")

    def _use_medkit(self) -> None:
        if self.player.inventory.remove("Medical Kit"):
            self.player.heal(50)
            self._set_message("You use the medical kit.")
        else:
            self._set_message("No medical kit in inventory.")

    def _use_battery(self) -> None:
        if self.player.inventory.remove("Battery"):
            self.player.flashlight_battery = min(FLASHLIGHT_MAX_BATTERY, self.player.flashlight_battery + FLASHLIGHT_RECHARGE_AMOUNT)
            self._set_message("You replace the flashlight battery.")
        else:
            self._set_message("No spare battery in inventory.")

    def _start_final_sequence(self) -> None:
        self.final_phase = "battle"
        self.final_combat_locked = False
        self.final_choice_open = False
        self.final_review_open = False
        self.sam_following = False
        self.experiment_step = 0
        self.sam_rect.topleft = (558, 245)
        self.voss_rect.topleft = (640, 180)
        self.audio.play_music("final_boss")
        self._set_message("Final battle: defeat Voss's last summons.")

    def _complete_final_battle(self) -> None:
        if self.final_dialogue_triggered:
            return
        self.final_dialogue_triggered = True
        self.final_phase = "story"
        self.final_combat_locked = True
        self.current_level.enemies.clear()
        self.tutorials.current = None
        self.tutorials.queue.clear()
        self.audio.play_music("exploration")
        self.dialogue = [
            'Sam: "Alex! Thank God you\'re here!"',
            'Dr. Voss: "You still have a choice."',
            'Dr. Voss: "The experiment can be completed."',
            'Dr. Voss: "Everything I worked for can finally succeed."',
        ]
        self._set_message("Combat is over.")

    def _update_final_story_gate(self) -> None:
        if self.current_level.key == "final" and self.final_phase == "story" and not self.dialogue:
            self.final_phase = "choice"
            self.final_choice_open = True
            self._open_final_choice()

    def _final_battle_safety_check(self) -> None:
        if self.current_level.key != "final" or self.final_phase != "battle" or self.final_dialogue_triggered:
            return
        if not self._living_blocking_enemies():
            self._complete_final_battle()

    def _choose_help_sam(self) -> None:
        self.final_phase = "free_sam"
        self.final_choice_open = False
        self.final_review_open = False
        self.current_level.objective = "Walk to Sam and press E to free them."
        self.dialogue.append('Alex: "No discovery is worth losing ourselves."')
        self._set_message("Go to Sam and press E.")

    def _choose_experiment(self) -> None:
        self.final_phase = "experiment"
        self.final_choice_open = False
        self.final_review_open = False
        self.experiment_step = 0
        self.experiment_started = False
        self.current_level.objective = "Complete Dr. Voss's Experiment"
        self.dialogue = [
            "Objective Updated: Complete Dr. Voss's Experiment.",
            "Walk to the Experiment Machine and press E to continue Dr. Voss's experiment.",
        ]
        self._set_message("Objective Updated: Complete Dr. Voss's Experiment")

    def _confirm_final_choice(self) -> None:
        if self.final_choice_index == 0:
            self._choose_help_sam()
        else:
            self._choose_experiment()

    def _try_free_sam(self) -> None:
        if not self.player.rect.inflate(42, 42).colliderect(self.sam_rect):
            self._set_message("Get closer to Sam.")
            return
        self.sam_following = True
        self.final_phase = "escape"
        self.current_level.objective = "Escape the Mansion with Sam."
        self.dialogue.extend(
            [
                "Alex breaks the chamber lock. Sam stumbles free and grabs Alex's arm.",
                "The lights flicker. The mansion starts to shake. Run for the front gate.",
            ]
        )
        self.audio.play_music("chase")

    def _try_experiment_step(self) -> None:
        if not self._near_experiment_machine():
            self._set_message("Stand beside the Experiment Machine.")
            return
        if self.experiment_step >= len(self.experiment_steps):
            return
        label, required_item, success = self.experiment_steps[self.experiment_step]
        self.experiment_started = True
        if required_item and not self.player.inventory.has(required_item):
            success = f"Alex cannot find {required_item}, but reconstructs the missing detail from memory. {success}"
        self.dialogue = [f"{label}: {success}", "Press E to continue."]
        self.experiment_step += 1
        if self.experiment_step >= len(self.experiment_steps):
            self.final_phase = "experiment_overload"
            self.dialogue.extend(["Warning lights activate. The experiment overloads.", "The experiment overloads. BOOM!"])
            self._set_message("The experiment overloads. Press E.")
        else:
            self._set_message(self._experiment_prompt())

    def _experiment_prompt(self) -> str:
        label, required_item, _ = self.experiment_steps[self.experiment_step]
        if required_item:
            return f"Step {self.experiment_step + 1}: {label}. Press E at the machine."
        return f"Step {self.experiment_step + 1}: {label}. Press E at the generator console."

    def _update_experiment_prompt(self) -> None:
        if self.current_level.key != "final" or self.final_phase != "experiment" or self.explosion_timer > 0:
            return
        if self.dialogue:
            return
        if self._near_experiment_machine():
            self._set_message("Press E to continue Dr. Voss's experiment.")

    def _experiment_access_rect(self) -> pygame.Rect:
        return self.experiment_rect.inflate(210, 190)

    def _near_experiment_machine(self) -> bool:
        return self.player.rect.colliderect(self._experiment_access_rect())

    def _start_explosion(self) -> None:
        self.explosion_timer = 2.2
        self.final_phase = "experiment"
        self.audio.play_sfx("explosion", 0.85)
        self.audio.play_sfx("thunder", 0.8)

    def _update_explosion(self, dt: float) -> None:
        if self.explosion_timer <= 0:
            return
        self.explosion_timer = max(0.0, self.explosion_timer - dt)
        if self.explosion_timer == 0:
            self._trigger_bad_ending()

    def _update_sam_follower(self, dt: float) -> None:
        if not self.sam_following:
            return
        target = pygame.Vector2(self.player.rect.centerx - 42, self.player.rect.centery + 22)
        current = pygame.Vector2(self.sam_rect.center)
        delta = target - current
        if delta.length_squared() > 16:
            move = delta.normalize() * 145 * dt
            self.sam_rect.centerx += round(move.x)
            self.sam_rect.centery += round(move.y)

    def _update_escape_sequence(self) -> None:
        if self.final_phase != "escape":
            return
        self.current_level.enemies.clear()
        if self.current_level.key == "gate" and self.player.rect.centery > 430 and self.sam_rect.centery > 390:
            self._trigger_good_ending()

    def _trigger_good_ending(self) -> None:
        self.game_state = "good_ending"
        self.audio.play_music("good_ending")
        self.ending_text = [
            "Alex and Sam burst through the front gate as sunrise breaks over Voss Mansion.",
            "Behind them, the experiment loses power. Dr. Voss fades with the last shadows of the house.",
            "For the first time in decades, the mansion becomes quiet.",
            "GOOD ENDING",
            "Friendship Over Obsession",
            "Press R to restart.",
        ]

    def _trigger_bad_ending(self) -> None:
        self.game_state = "bad_ending"
        self.audio.play_music("bad_ending")
        self.ending_text = [
            "At first, the experiment appears successful. Machines activate. Energy fills the room.",
            "Dr. Voss smiles. Sam screams for Alex to stop.",
            "The machine becomes unstable. Alarms sound. The chamber overloads in a white-hot explosion.",
            "Sam escapes alone.",
            "Alex wakes inside the mansion. Their hands are transparent. Their reflection is gone.",
            'Dr. Voss: "Now you understand."',
            "BAD ENDING",
            "The Next Voss",
            "You chose obsession over friendship.",
            "Press R to restart.",
        ]

    def _finish_good(self) -> None:
        if not self._near_final_chamber():
            self._set_message("Get closer to the experiment chamber first.")
            return
        if not self.final_choice_open:
            self._open_final_choice()
            return
        self.game_state = "good_ending"
        self.audio.play_music("good_ending")
        self.ending_text = [
            'Sam: "Alex, please. We need to leave. Now."',
            'Alex: "No discovery is worth losing ourselves."',
            "Alex frees Sam and turns away from Voss's unfinished experiment.",
            "The mansion collapses as sunrise burns through the windows. Voss screams; the experiment loses power.",
            "Alex and Sam escape through the front gate. For the first time in decades, Voss Mansion becomes silent.",
            'Alex: "Some things are better left unfinished."',
            'Sam: "And some people are worth more than any discovery."',
            "GOOD ENDING UNLOCKED - Friendship Prevails",
            "Press R to restart.",
        ]

    def _finish_bad(self) -> None:
        if not self._near_final_chamber():
            self._set_message("Get closer to the experiment chamber first.")
            return
        if not self.final_choice_open:
            self._open_final_choice()
            return
        self.game_state = "bad_ending"
        self.audio.play_music("bad_ending")
        self.ending_text = [
            "Alex chooses curiosity over Sam and studies Voss's journals one final time.",
            "Step by step, Alex completes the experiment. Machines awaken. The laboratory glows with impossible energy.",
            'Sam: "Alex, stop! Something is wrong!"',
            "The chamber becomes unstable. Alarms scream. The laboratory shakes apart and explodes.",
            "Sam escapes alone through the smoke, but Alex opens their eyes inside the mansion.",
            "Alex's hands are transparent. Their reflection is gone.",
            'Dr. Voss: "You finally understand."',
            "A new scientist ghost now wanders the halls.",
            "BAD ENDING UNLOCKED - The Next Voss",
            "Press R to restart.",
        ]

    def _set_message(self, text: str) -> None:
        self.last_message = text
        self.message_timer = 2.8

    def _near_final_chamber(self) -> bool:
        return self.current_level.key == "final" and self.player.rect.colliderect(pygame.Rect(318, 128, 234, 244).inflate(44, 44))

    def _open_final_choice(self) -> None:
        if self.final_phase != "choice" and not self._near_final_chamber():
            self._set_message("Get closer to Sam and the experiment chamber first.")
            return
        self.final_phase = "choice"
        self.final_choice_open = True
        self.dialogue.append("This decision will determine the ending. Press V to review Sam's Notes, Voss Journal, and Lab Journal.")
        self.dialogue.append("Dr. Voss promises that completing the experiment will reveal every answer. Sam is still alive, waiting for Alex to choose.")

    def _show_level_tutorial(self, level: Level) -> None:
        if level.tutorial_title:
            shown = self.tutorials.show_once(level.key, level.tutorial_title, level.tutorial_lines)
            if shown:
                self.audio.play_sfx("notification", 0.55)
        if level.enemies:
            enemy = level.enemies[0]
            if self.tutorials.show_once(f"enemy_{enemy.name}", f"Enemy: {enemy.name}", [f"HP: {'Invulnerable' if not enemy.can_be_killed else enemy.max_hp}", f"Damage: {enemy.damage_per_sec}", "Press F to attack killable enemies. Run from invulnerable enemies."], 6.5):
                self.audio.play_sfx("warning", 0.7)

    def _show_item_tutorial(self, item: Item) -> None:
        if item.name in {"Flashlight", "Crowbar", "Chemical Vial", "Medical Kit", "Battery"}:
            hints = {
                "Flashlight": "Flashlight helps you survive dark basement areas.",
                "Crowbar": "The Crowbar can force open blocked paths.",
                "Chemical Vial": "The Chemical Vial proves the experiment can be changed, but the final choice is about Sam or Voss's obsession.",
                "Medical Kit": "Medical Kits restore 50 HP. Save one if you can.",
                "Battery": "Batteries restore a large amount of flashlight charge.",
            }
            self.tutorials.show_once(f"item_{item.name}", f"New Item: {item.name}", [hints[item.name], "Open Inventory with I.", "Press U or Enter to USE the selected item."], 5.5)
            self.audio.play_sfx("notification", 0.5)

    def _update_danger_audio(self, chase_active: bool) -> None:
        danger = chase_active or self.player.health < 30 or self.current_level.difficulty >= 7
        if danger and self.heartbeat_timer <= 0:
            volume = 0.35 if self.player.health >= 30 else 0.65
            self.audio.play_sfx("heartbeat", volume)
            self.heartbeat_timer = 1.4 if chase_active else 2.6

    def _update_boss(self, dt: float) -> None:
        if self.current_level.key != "final" or self.game_state != "playing":
            return
        return

    def _draw(self) -> None:
        self.screen.fill(COLOR_BG)
        if self.game_state == "title":
            self._draw_title()
        elif self.game_state == "playing":
            self._draw_game()
        else:
            self._draw_ending()
        pygame.display.flip()

    def _draw_title(self) -> None:
        # Full dark background
        self.screen.fill((6, 7, 10))

        # Animated red vignette border
        tick = pygame.time.get_ticks()
        pulse = abs(math.sin(tick / 1200)) * 40 + 20
        for i in range(6):
            alpha = int(pulse - i * 6)
            if alpha <= 0:
                continue
            vig = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(vig, (120, 0, 0, alpha),
                             pygame.Rect(i*8, i*8,
                                         SCREEN_WIDTH - i*16,
                                         SCREEN_HEIGHT - i*16), 18)
            self.screen.blit(vig, (0, 0))

        # Title shadow
        shadow_surf = self.title_font.render("THE CURSED LAB", True, (60, 0, 0))
        self.screen.blit(shadow_surf, (SCREEN_WIDTH//2 - shadow_surf.get_width()//2 + 3, 193))

        # Title text
        title_surf = self.title_font.render("THE CURSED LAB", True, (210, 30, 40))
        self.screen.blit(title_surf, (SCREEN_WIDTH//2 - title_surf.get_width()//2, 190))

        # Subtitle
        sub = self.small_font.render("A Horror Adventure — Voss Mansion", True, (100, 60, 60))
        self.screen.blit(sub, (SCREEN_WIDTH//2 - sub.get_width()//2, 238))

        # Divider line
        pygame.draw.line(self.screen, (80, 20, 20),
                         (SCREEN_WIDTH//2 - 200, 262),
                         (SCREEN_WIDTH//2 + 200, 262), 1)

        # Controls box
        box = pygame.Rect(SCREEN_WIDTH//2 - 310, 278, 620, 130)
        pygame.draw.rect(self.screen, (12, 13, 18), box, border_radius=8)
        pygame.draw.rect(self.screen, (60, 20, 20), box, 1, border_radius=8)

        controls = [
            "WASD / Arrows — Move     Shift — Run",
            "E — Interact / Talk      I — Inventory",
            "F — Attack               H — Use Medkit     B — Battery",
        ]
        for i, line in enumerate(controls):
            s = self.small_font.render(line, True, (140, 110, 110))
            self.screen.blit(s, (SCREEN_WIDTH//2 - s.get_width()//2, 296 + i * 28))

        # Blinking enter prompt
        if (tick // 550) % 2 == 0:
            prompt = self.font.render("— Press ENTER to enter the mansion —", True, (200, 160, 60))
            self.screen.blit(prompt, (SCREEN_WIDTH//2 - prompt.get_width()//2, 445))

        # Bottom credit
        credit = self.small_font.render("The Cursed Lab  •  Horror Adventure", True, (40, 30, 30))
        self.screen.blit(credit, (SCREEN_WIDTH//2 - credit.get_width()//2, SCREEN_HEIGHT - 30))

    def _draw_game(self) -> None:
        shake_x = random.randint(-8, 8) if self.explosion_timer > 0 else 0
        shake_y = random.randint(-8, 8) if self.explosion_timer > 0 else 0
        world = pygame.Rect(WORLD_OFFSET_X + shake_x, WORLD_OFFSET_Y + shake_y, WORLD_WIDTH, WORLD_HEIGHT)
        pygame.draw.rect(self.screen, (16, 17, 22), world)
        area = self.screen.subsurface(world)
        area.fill((18, 19, 24))

        self._draw_level_floor(area)
        for wall in self.current_level.wall_rects:
            pygame.draw.rect(area, COLOR_WALL, wall)
        for door in self.current_level.doors:
            pygame.draw.rect(area, COLOR_DOOR, door.rect)
            self._draw_text_on(area, door.label, self.small_font, COLOR_TEXT, door.rect.x - 14, door.rect.y - 20)

        # ── Draw room objects per level ───────────────────────
        lvl = self.current_level.key
        self._draw_room_objects(area, lvl)

        # ── Draw items with real sprites ──────────────────────
        ITEM_SPRITE_MAP = {
            "Sam's Bag":       "bag",
            "Chemical Vial":   "vial",
            "Medkit":          "medkit",
            "Medical Kit":     "medkit",
            "Torn Note":       "torn_note",
            "Sam's Note":      "sam_note",
            "Lab Journal":     "lab_journal",
            "Voss Journal":    "lab_journal",
            "Basement Key":    "lab_journal",
            "Dining Note":     "torn_note",
        }
        for level_item in self.current_level.items:
            item_name  = level_item.item.name          # ← fixed
            sprite_key = ITEM_SPRITE_MAP.get(item_name)
            sprite     = self.sprites.get(sprite_key) if sprite_key else None
            if sprite:
                tick = pygame.time.get_ticks()
                glow_alpha = int(abs(math.sin(tick / 400)) * 80 + 80)
                glow_surf  = pygame.Surface((level_item.rect.w + 20,
                                             level_item.rect.h + 20), pygame.SRCALPHA)
                pygame.draw.ellipse(glow_surf, (255, 220, 60, glow_alpha),
                                    glow_surf.get_rect())
                area.blit(glow_surf, (level_item.rect.x - 10,
                                      level_item.rect.y - 10))
                draw_r = sprite.get_rect(center=level_item.rect.center)
                area.blit(sprite, draw_r)
            else:
                pygame.draw.rect(area, COLOR_ITEM, level_item.rect, border_radius=4)
            lbl = self.small_font.render(item_name, True, (220, 200, 100))
            area.blit(lbl, (level_item.rect.centerx - lbl.get_width()//2,
                             level_item.rect.top - 18))

        self._draw_story_actors(area)

        # ── Draw enemies with shadow sprite ──────────────────
        for enemy in self.current_level.enemies:
            shadow_sprite = self.sprites.get("shadow")
            if shadow_sprite:
                tick  = pygame.time.get_ticks()
                pulse = abs(math.sin(tick / 500))
                s     = shadow_sprite.copy()
                s.set_alpha(int(180 + pulse * 70))
                draw_r = s.get_rect(center=enemy.rect.center)
                area.blit(s, draw_r)
            else:
                enemy.draw(area)

        if self.attack_flash_timer > 0:
            pygame.draw.rect(area, (225, 220, 170), self.player.attack_rect(), 2, border_radius=4)
        # Draw animated Alex
        direction = self.player.anim_direction if self.player.anim_moving else "idle"
        frames    = self.alex_frames.get(direction, self.alex_frames["down"])
        frame_idx = self.player.anim_frame % len(frames)
        alex_surf = frames[frame_idx]
        alex_rect = alex_surf.get_rect(center=self.player.rect.center)
        area.blit(alex_surf, alex_rect)

        self._draw_darkness(area)
        self._draw_escape_effects(area)
        self._draw_explosion_effects(area)
        pygame.draw.rect(self.screen, COLOR_PANEL_EDGE, world, 2)
        self._draw_hud()
        self._draw_dialogue()
        if self.inventory_open:
            self._draw_inventory()
        if self.final_review_open:
            self._draw_final_review()
        elif self.final_choice_open:
            self._draw_final_choice()
        self._draw_tutorial()

    def _draw_room_objects(self, area: pygame.Surface, lvl: str) -> None:
        """Draw decorative room objects per level using real sprites."""
        def blit_obj(key, x, y):
            spr = self.sprites.get(key)
            if spr:
                area.blit(spr, (x, y))
            # No fallback — purely decorative

        if lvl == "library":
            # Bookshelves along top wall
            blit_obj("bookshelf",  10,  10)
            blit_obj("bookshelf", 145,  10)
            blit_obj("bookshelf", 580,  10)
            blit_obj("bookshelf", 715,  10)

        elif lvl == "dining":
            # Big dining table in centre
            blit_obj("dining_table", 300, 180)

        elif lvl == "bedroom":
            # Bed against top wall
            blit_obj("bed", 340, 30)

        elif lvl == "lab":
            # Glass chamber where Sam is trapped
            blit_obj("glass_chamber", 390, 60)

        elif lvl == "final":
            # Experiment machine in centre
            blit_obj("experiment_machine", 375, 150)
            blit_obj("experiment_machine", 560, 150)

    def _draw_level_floor(self, area: pygame.Surface) -> None:
        seed = abs(hash(self.current_level.key)) % 9
        for y in range(38 + seed, WORLD_HEIGHT, 64):
            pygame.draw.line(area, (25, 27, 33), (28, y), (WORLD_WIDTH - 28, y), 1)
        for x in range(42 + seed, WORLD_WIDTH, 92):
            pygame.draw.line(area, (23, 25, 30), (x, 28), (x, WORLD_HEIGHT - 28), 1)

    def _draw_darkness(self, area: pygame.Surface) -> None:
        has_light = self.player.inventory.has("Flashlight") and self.player.flashlight_battery > 0
        alpha = DARKNESS_ALPHA
        radius = 75
        if has_light:
            charge_ratio = self.player.flashlight_battery / FLASHLIGHT_MAX_BATTERY
            radius = 125 + int(charge_ratio * 150)
            alpha = max(84, int(205 - charge_ratio * 120))
        overlay = pygame.Surface((WORLD_WIDTH, WORLD_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, alpha))
        if has_light:
            pygame.draw.circle(overlay, (0, 0, 0, 0), self.player.rect.center, radius)
            if self.player.flashlight_battery < 30 and random.random() < 0.25:
                pygame.draw.circle(overlay, (0, 0, 0, 90), self.player.rect.center, radius - 35)
        area.blit(overlay, (0, 0))

    def _draw_story_actors(self, area: pygame.Surface) -> None:
        if self.current_level.key == "final" or self.sam_following:
            self._draw_sprite(area, "sam", self.sam_rect, (90, 175, 165), radius=6)
            self._draw_text_on(area, "Sam", self.small_font, COLOR_TEXT, self.sam_rect.x - 2, self.sam_rect.y - 18)
        if self.current_level.key == "final":
            machine_color = (230, 85, 65) if self.final_phase == "experiment" else (70, 205, 220)
            pygame.draw.rect(area, machine_color, self.experiment_rect, 3, border_radius=6)
            pygame.draw.circle(area, machine_color, self.experiment_rect.center, 28 + self.experiment_step * 4, 3)
            if self.final_phase == "experiment" and self._near_experiment_machine():
                pygame.draw.rect(area, (235, 220, 150), self._experiment_access_rect(), 2, border_radius=8)
                self._draw_text_on(area, "Press E", self.small_font, COLOR_TEXT, self.experiment_rect.x + 22, self.experiment_rect.bottom + 8)
            self._draw_text_on(area, "Experiment Machine", self.small_font, COLOR_TEXT, self.experiment_rect.x - 12, self.experiment_rect.y - 20)
            voss_sprite = self.sprites.get("dr_voss")
            if voss_sprite is None:
                pygame.draw.ellipse(area, COLOR_GHOST, self.voss_rect)
            else:
                area.blit(voss_sprite, voss_sprite.get_rect(center=self.voss_rect.center))
            self._draw_text_on(area, "Dr. Voss", self.small_font, COLOR_TEXT, self.voss_rect.x - 14, self.voss_rect.y - 18)
        if self.final_phase == "escape":
            for i in range(4):
                x = 120 + i * 180
                y = 120 + ((pygame.time.get_ticks() // 250 + i * 47) % 260)
                pygame.draw.ellipse(area, (80, 90, 110), (x, y, 28, 40), 1)

    def _draw_escape_effects(self, area: pygame.Surface) -> None:
        if self.final_phase != "escape":
            return
        tick = pygame.time.get_ticks()
        if (tick // 160) % 4 == 0:
            flicker = pygame.Surface((WORLD_WIDTH, WORLD_HEIGHT), pygame.SRCALPHA)
            flicker.fill((230, 220, 180, 28))
            area.blit(flicker, (0, 0))
        for y in range(50, WORLD_HEIGHT, 120):
            offset = 6 if (tick // 90 + y) % 2 == 0 else -6
            pygame.draw.line(area, (70, 58, 54), (80 + offset, y), (WORLD_WIDTH - 80 + offset, y + 18), 2)

    def _draw_explosion_effects(self, area: pygame.Surface) -> None:
        if self.explosion_timer <= 0:
            return
        tick = pygame.time.get_ticks()
        flash = pygame.Surface((WORLD_WIDTH, WORLD_HEIGHT), pygame.SRCALPHA)
        flash.fill((255, 238, 190, 95 if (tick // 80) % 2 == 0 else 35))
        area.blit(flash, (0, 0))
        radius = int(45 + (2.2 - self.explosion_timer) * 90)
        pygame.draw.circle(area, (255, 210, 120), self.experiment_rect.center, radius, 4)
        pygame.draw.circle(area, (220, 70, 55), self.experiment_rect.center, max(8, radius // 2), 3)

    def _draw_hud(self) -> None:
        # HUD background with gradient feel
        hud_surf = pygame.Surface((SCREEN_WIDTH, 82), pygame.SRCALPHA)
        hud_surf.fill((10, 11, 16, 230))
        self.screen.blit(hud_surf, (0, 0))

        # Top border red line
        pygame.draw.line(self.screen, (120, 20, 20), (0, 81), (SCREEN_WIDTH, 81), 2)

        # Level title — left side, styled
        pygame.draw.rect(self.screen, (18, 8, 8),
                         pygame.Rect(12, 10, 320, 32), border_radius=4)
        pygame.draw.rect(self.screen, (80, 20, 20),
                         pygame.Rect(12, 10, 320, 32), 1, border_radius=4)
        title_s = self.font.render(self.current_level.title, True, (210, 180, 140))
        self.screen.blit(title_s, (22, 18))

        # HP bar — improved
        hp_ratio = max(0.0, self.player.health / PLAYER_MAX_HP)
        hp_color = (190,30,40) if hp_ratio > 0.5 else (200,100,20) if hp_ratio > 0.25 else (220,40,40)
        self._draw_bar_fancy(20, 52, 180, 16, hp_ratio, hp_color, "❤  HP")

        # Battery bar — improved
        bat_ratio = max(0.0, self.player.flashlight_battery / FLASHLIGHT_MAX_BATTERY)
        bat_color = (210, 185, 60) if bat_ratio > 0.3 else (200, 100, 30)
        self._draw_bar_fancy(220, 52, 160, 16, bat_ratio, bat_color, "⚡ Battery")

        # Objective — center styled box
        obj_box = pygame.Rect(400, 8, 460, 38)
        pygame.draw.rect(self.screen, (14, 10, 10), obj_box, border_radius=4)
        pygame.draw.rect(self.screen, (60, 25, 25), obj_box, 1, border_radius=4)
        obj_text = self.current_level.objective
        if len(obj_text) > 52:
            obj_text = obj_text[:50] + "..."
        obj_s = self.small_font.render(f"▶  {obj_text}", True, (160, 130, 100))
        self.screen.blit(obj_s, (obj_box.x + 10, obj_box.y + 12))

        # Inventory count — right side
        inv_box = pygame.Rect(876, 8, 110, 38)
        pygame.draw.rect(self.screen, (14, 10, 10), inv_box, border_radius=4)
        pygame.draw.rect(self.screen, (60, 25, 25), inv_box, 1, border_radius=4)
        inv_s = self.small_font.render(f"🎒  {len(self.player.inventory.items)}", True, (180, 160, 100))
        self.screen.blit(inv_s, (inv_box.x + 12, inv_box.y + 12))

        # Difficulty badge
        diff_col = (100,20,20) if self.current_level.difficulty >= 7 else (60,40,20)
        diff_box = pygame.Rect(1000, 8, 110, 38)
        pygame.draw.rect(self.screen, diff_col, diff_box, border_radius=4)
        pygame.draw.rect(self.screen, (80, 30, 30), diff_box, 1, border_radius=4)
        diff_s = self.small_font.render(f"⚠  Lv {self.current_level.difficulty}", True, (200, 140, 100))
        self.screen.blit(diff_s, (diff_box.x + 10, diff_box.y + 12))

        # Hotkeys hint row
        hints = "I=Inventory   F=Attack   H=Medkit   B=Battery   E=Interact"
        hint_s = self.small_font.render(hints, True, (55, 45, 45))
        self.screen.blit(hint_s, (400, 54))

        # Message pop-up — styled
        if self.message_timer > 0:
            alpha = min(255, int(self.message_timer / 2.8 * 255))
            msg_surf = pygame.Surface((460, 32), pygame.SRCALPHA)
            msg_surf.fill((10, 5, 5, min(210, alpha)))
            self.screen.blit(msg_surf, (760, 48))
            pygame.draw.rect(self.screen, (100, 30, 30),
                             pygame.Rect(760, 48, 460, 32), 1, border_radius=4)
            msg_s = self.font.render(self.last_message[:54], True, (220, 190, 140))
            self.screen.blit(msg_s, (770, 54))

    def _draw_bar_fancy(self, x: int, y: int, w: int, h: int, value: float, color, label: str) -> None:
        label_s = self.small_font.render(label, True, (140, 110, 100))
        self.screen.blit(label_s, (x, y - 18))
        # Track
        pygame.draw.rect(self.screen, (25, 20, 20), (x, y, w, h), border_radius=4)
        # Fill
        filled = int(w * max(0.0, min(1.0, value)))
        if filled > 0:
            pygame.draw.rect(self.screen, color, (x, y, filled, h), border_radius=4)
        # Shine line
        pygame.draw.line(self.screen, (*[min(255, c+60) for c in color],),
                         (x+2, y+2), (x+filled-4, y+2), 1)
        # Border
        pygame.draw.rect(self.screen, (60, 25, 25), (x, y, w, h), 1, border_radius=4)

    def _draw_bar(self, x: int, y: int, w: int, h: int, value: float, color, label: str) -> None:
        pygame.draw.rect(self.screen, (35, 37, 43), (x, y, w, h))
        pygame.draw.rect(self.screen, color, (x, y, int(w * max(0, min(1, value))), h))
        self._draw_text(label, self.small_font, COLOR_TEXT, x, y - 21)

    def _draw_dialogue(self) -> None:
        if not self.dialogue:
            return
        box = pygame.Rect(18, 636, 870, 76)

        # Shadow behind box
        shadow = pygame.Surface((box.w + 6, box.h + 6), pygame.SRCALPHA)
        shadow.fill((0, 0, 0, 100))
        self.screen.blit(shadow, (box.x - 3, box.y + 3))

        # Box background
        bg_surf = pygame.Surface((box.w, box.h), pygame.SRCALPHA)
        bg_surf.fill((10, 7, 7, 235))
        self.screen.blit(bg_surf, box.topleft)

        # Red left accent bar
        pygame.draw.rect(self.screen, (160, 25, 30),
                         pygame.Rect(box.x, box.y, 4, box.h), border_radius=2)

        # Border
        pygame.draw.rect(self.screen, (90, 25, 25), box, 2, border_radius=6)

        # Text
        lines = wrap(self.dialogue[0], 90)[:2]
        for i, line in enumerate(lines):
            self._draw_text(line, self.font, (215, 205, 185),
                            box.x + 18, box.y + 10 + i * 26)

        # Continue prompt
        prompt = "E / Enter" if self.current_level.key == "final" and self.final_phase == "story" else "Space / Enter"
        tick = pygame.time.get_ticks()
        prompt_col = (140, 80, 80) if (tick // 600) % 2 == 0 else (100, 50, 50)
        p_s = self.small_font.render(f"▶  {prompt}", True, prompt_col)
        self.screen.blit(p_s, (box.right - p_s.get_width() - 12, box.bottom - 22))

    def _draw_inventory(self) -> None:
        panel = pygame.Rect(893, 88, 215, 548)

        # Shadow
        sh = pygame.Surface((panel.w+6, panel.h+6), pygame.SRCALPHA)
        sh.fill((0,0,0,120))
        self.screen.blit(sh, (panel.x-3, panel.y+4))

        # Background
        bg = pygame.Surface((panel.w, panel.h), pygame.SRCALPHA)
        bg.fill((10, 7, 7, 245))
        self.screen.blit(bg, panel.topleft)

        # Top accent
        pygame.draw.rect(self.screen, (140, 25, 30),
                         pygame.Rect(panel.x, panel.y, panel.w, 4), border_radius=2)
        pygame.draw.rect(self.screen, (80, 20, 20), panel, 2, border_radius=6)

        # Title
        title_bg = pygame.Rect(panel.x, panel.y, panel.w, 38)
        pygame.draw.rect(self.screen, (18, 10, 10), title_bg,
                         border_radius=6)
        inv_title = self.font.render("🎒  Inventory", True, (200, 170, 120))
        self.screen.blit(inv_title, (panel.x + 14, panel.y + 10))

        pygame.draw.line(self.screen, (70, 20, 20),
                         (panel.x + 8, panel.y + 42),
                         (panel.x + panel.w - 8, panel.y + 42), 1)

        names = self.player.inventory.names() or ["Empty"]
        for i, name in enumerate(names[:16]):
            y = panel.y + 52 + i * 26
            if self.player.inventory.items and i == self.player.inventory.selected_index:
                pygame.draw.rect(self.screen, (40, 18, 18),
                                 (panel.x + 8, y - 2, panel.w - 16, 22), border_radius=4)
                pygame.draw.rect(self.screen, (100, 30, 30),
                                 (panel.x + 8, y - 2, panel.w - 16, 22), 1, border_radius=4)
                col = (220, 185, 100)
            else:
                col = (160, 140, 120)
            bullet = "▶" if (self.player.inventory.items and i == self.player.inventory.selected_index) else "·"
            self._draw_text(f" {bullet}  {name}", self.small_font, col, panel.x + 14, y)

        # Bottom hints
        pygame.draw.line(self.screen, (50, 20, 20),
                         (panel.x + 8, panel.bottom - 90),
                         (panel.x + panel.w - 8, panel.bottom - 90), 1)
        for i, hint in enumerate(["↑↓  Select item", "U / Enter  Use", "H  Medkit    B  Battery"]):
            hs = self.small_font.render(hint, True, (90, 65, 65))
            self.screen.blit(hs, (panel.x + 14, panel.bottom - 82 + i * 22))

    def _draw_final_choice(self) -> None:
        if self.current_level.key != "final" or self.final_phase != "choice":
            return
        box = pygame.Rect(175, 118, 760, 410)
        pygame.draw.rect(self.screen, (18, 19, 25), box, border_radius=8)
        pygame.draw.rect(self.screen, (142, 118, 70), box, 2, border_radius=8)
        self._draw_text("Final Decision", self.title_font, COLOR_TEXT, box.x + 26, box.y + 22)
        warning = "This decision will determine the ending."
        self._draw_text(warning, self.font, (230, 190, 95), box.x + 26, box.y + 70)
        lines = [
            "Sam is trapped but alive. Dr. Voss says his experiment was never completed.",
            "He promises that finishing it will reveal every answer Alex came here seeking.",
            "Choose what Alex values more: friendship, or the dangerous hunger to know.",
        ]
        for i, line in enumerate(lines):
            self._draw_text(line, self.font, COLOR_TEXT, box.x + 26, box.y + 112 + i * 30)
        help_rect, experiment_rect = self._final_choice_option_rects()
        pygame.draw.rect(self.screen, (38, 58, 52) if self.final_choice_index == 0 else (30, 32, 38), help_rect, border_radius=6)
        pygame.draw.rect(self.screen, (72, 88, 82) if self.final_choice_index == 0 else COLOR_PANEL_EDGE, help_rect, 2, border_radius=6)
        pygame.draw.rect(self.screen, (60, 34, 40) if self.final_choice_index == 1 else (30, 32, 38), experiment_rect, border_radius=6)
        pygame.draw.rect(self.screen, (118, 70, 76) if self.final_choice_index == 1 else COLOR_PANEL_EDGE, experiment_rect, 2, border_radius=6)
        self._draw_text("1  HELP SAM ESCAPE", self.font, (155, 220, 185), help_rect.x + 18, help_rect.y + 13)
        self._draw_text("2  COMPLETE DR. VOSS'S EXPERIMENT", self.font, (220, 120, 120), experiment_rect.x + 18, experiment_rect.y + 13)
        self._draw_text("Use Arrow Keys or W/S, then press Enter or E. Mouse click also works.", self.small_font, COLOR_TEXT, box.x + 50, box.y + 350)
        self._draw_text("V  Review collected notes and journals", self.small_font, COLOR_MUTED, box.x + 50, box.y + 376)

    def _final_choice_option_rects(self) -> tuple[pygame.Rect, pygame.Rect]:
        return pygame.Rect(225, 355, 660, 48), pygame.Rect(225, 410, 660, 48)

    def _draw_final_review(self) -> None:
        box = pygame.Rect(130, 92, 850, 520)
        pygame.draw.rect(self.screen, (18, 19, 25), box, border_radius=8)
        pygame.draw.rect(self.screen, COLOR_PANEL_EDGE, box, 2, border_radius=8)
        self._draw_text("Review Evidence", self.title_font, COLOR_TEXT, box.x + 24, box.y + 20)
        wanted = {"Sam's Note 1", "Sam's Note 2", "Voss Journal", "Lab Journal"}
        notes = [item for item in self.player.inventory.story_items() if item.name in wanted]
        if not notes:
            self._draw_text("No key notes found yet.", self.font, COLOR_MUTED, box.x + 28, box.y + 88)
        y = box.y + 82
        for item in notes:
            self._draw_text(item.name, self.font, (230, 190, 95), box.x + 28, y)
            for line in wrap(item.description, 88)[:2]:
                y += 24
                self._draw_text(line, self.small_font, COLOR_TEXT, box.x + 44, y)
            y += 28
        self._draw_text("V  Return to final decision", self.small_font, COLOR_MUTED, box.x + 28, box.bottom - 34)

    def _draw_tutorial(self) -> None:
        tutorial = self.tutorials.current
        if tutorial is None:
            return
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 100))
        self.screen.blit(overlay, (0, 0))

        box = pygame.Rect(240, 155, 640, 270)

        # Shadow
        sh = pygame.Surface((box.w+8, box.h+8), pygame.SRCALPHA)
        sh.fill((0,0,0,140))
        self.screen.blit(sh, (box.x-4, box.y+6))

        # Background
        bg = pygame.Surface((box.w, box.h), pygame.SRCALPHA)
        bg.fill((8, 6, 6, 250))
        self.screen.blit(bg, box.topleft)

        # Top colored bar
        pygame.draw.rect(self.screen, (140, 25, 30),
                         pygame.Rect(box.x, box.y, box.w, 5), border_radius=2)
        pygame.draw.rect(self.screen, (90, 25, 25), box, 2, border_radius=8)

        # Title
        title_s = self.title_font.render(tutorial.title, True, (210, 170, 100))
        self.screen.blit(title_s, (box.x + 22, box.y + 18))

        pygame.draw.line(self.screen, (70, 25, 25),
                         (box.x + 14, box.y + 62),
                         (box.x + box.w - 14, box.y + 62), 1)

        for i, line in enumerate(tutorial.lines[:5]):
            self._draw_text(f"  {line}", self.font, (195, 175, 155),
                            box.x + 28, box.y + 76 + i * 30)

        # Dismiss prompt blinking
        tick = pygame.time.get_ticks()
        col = (130, 70, 70) if (tick // 600) % 2 == 0 else (80, 40, 40)
        p = self.small_font.render("▶  Press E to continue", True, col)
        self.screen.blit(p, (box.right - p.get_width() - 18, box.bottom - 28))

    def _draw_ending(self) -> None:
        self.screen.fill((6, 7, 10))
        is_good = self.game_state == "good_ending"
        is_dead = self.game_state == "dead"

        # Colored vignette
        vig_col = (0, 60, 40) if is_good else (80, 0, 0)
        for i in range(5):
            vig = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(vig, (*vig_col, 25 - i*4),
                             pygame.Rect(i*12, i*12,
                                         SCREEN_WIDTH - i*24,
                                         SCREEN_HEIGHT - i*24), 20)
            self.screen.blit(vig, (0, 0))

        # Big ending label
        if is_good:
            end_label = "✦  GOOD ENDING  ✦"
            end_color = (80, 210, 160)
        elif is_dead:
            end_label = "✦  YOU DIED  ✦"
            end_color = (190, 30, 40)
        else:
            end_label = "✦  BAD ENDING  ✦"
            end_color = (190, 30, 40)

        # Label shadow
        sh = self.title_font.render(end_label, True, (20, 20, 20))
        self.screen.blit(sh, (SCREEN_WIDTH//2 - sh.get_width()//2 + 3, 123))
        end_s = self.title_font.render(end_label, True, end_color)
        self.screen.blit(end_s, (SCREEN_WIDTH//2 - end_s.get_width()//2, 120))

        # Divider
        pygame.draw.line(self.screen, (*vig_col,),
                         (SCREEN_WIDTH//2 - 240, 168),
                         (SCREEN_WIDTH//2 + 240, 168), 1)

        # Ending text lines
        y = 184
        for line in self.ending_text:
            if any(kw in line for kw in ("ENDING", "UNLOCKED", "Voss", "Friendship", "Obsession", "Next")):
                col = end_color
                fnt = self.font
            elif "Press R" in line:
                tick = pygame.time.get_ticks()
                col = (160, 130, 80) if (tick // 600) % 2 == 0 else (100, 80, 50)
                fnt = self.font
            else:
                col = (195, 185, 170)
                fnt = self.font
            for wrapped in wrap(line, 80):
                s = fnt.render(wrapped, True, col)
                self.screen.blit(s, (SCREEN_WIDTH//2 - s.get_width()//2, y))
                y += 26
            y += 6

        # Bottom border
        pygame.draw.line(self.screen, (*vig_col,),
                         (SCREEN_WIDTH//2 - 140, SCREEN_HEIGHT - 50),
                         (SCREEN_WIDTH//2 + 140, SCREEN_HEIGHT - 50), 1)
        restart = self.small_font.render("R — Restart", True, (80, 60, 60))
        self.screen.blit(restart, (SCREEN_WIDTH//2 - restart.get_width()//2, SCREEN_HEIGHT - 40))

    def _draw_text(self, text: str, font: pygame.font.Font, color, x: int, y: int) -> None:
        self.screen.blit(font.render(text, True, color), (x, y))

    def _draw_text_on(self, surface: pygame.Surface, text: str, font: pygame.font.Font, color, x: int, y: int) -> None:
        surface.blit(font.render(text, True, color), (x, y))


def main() -> None:
    GameManager().run()


if __name__ == "__main__":
    main()
