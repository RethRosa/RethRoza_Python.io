import random

import pygame

from .settings import COLOR_GHOST, COLOR_SHADOW


class Enemy:
    def __init__(
        self,
        name: str,
        pos: tuple[int, int],
        patrol_points: list[tuple[int, int]],
        speed: float,
        damage_per_sec: float,
        hp: int,
        color=COLOR_SHADOW,
        behavior: str = "patrol",
        drop: str | None = None,
        can_be_killed: bool = True,
        chase_radius: int = 180,
        attack_interval: float = 1.35,
    ) -> None:
        self.name = name
        self.rect = pygame.Rect(pos[0], pos[1], 34, 34)
        self.patrol_points = [pygame.Vector2(p) for p in patrol_points]
        self.speed = speed
        self.damage_per_sec = damage_per_sec
        self.max_hp = hp
        self.hp = hp
        self.color = color
        self.behavior = behavior
        self.drop = drop
        self.can_be_killed = can_be_killed
        self.chase_radius = chase_radius
        self.target_index = 0
        self.is_chasing = False
        self.teleport_timer = random.uniform(2.5, 4.0)
        self.attack_cooldown = 0.0
        self.attack_interval = attack_interval
        # This constructor initializes an enemy object by setting its position, health, movement speed, attack damage, and behavior.

    def tick_combat(self, dt: float) -> None:
        self.attack_cooldown = max(0.0, self.attack_cooldown - dt)
    # This function decreases the attack cooldown timer every frame.
    def can_attack(self) -> bool:
        return self.attack_cooldown <= 0
    #This function checks whether the enemy is ready to attack.

    def mark_attacked(self) -> None:
        self.attack_cooldown = self.attack_interval
      #  This function resets the cooldown after the enemy attacks so it cannot attack continuously.

    def update(self, dt: float, player_rect: pygame.Rect, walls: list[pygame.Rect]) -> None:
        if self.behavior == "chase":
            self._chase_or_patrol(dt, player_rect, walls)
        elif self.behavior == "wander":
            self._wander(dt, player_rect, walls)
        elif self.behavior == "boss":
            self._boss_update(dt, player_rect, walls)
        else:
            self._patrol(dt, walls)
            # This function controls the enemy's behavior and chooses how the enemy moves.

    def _patrol(self, dt: float, walls: list[pygame.Rect]) -> None:
        self.is_chasing = False
        if not self.patrol_points:
            return
        target = self.patrol_points[self.target_index]
        self._move_toward(target, dt, walls)
        if pygame.Vector2(self.rect.center).distance_to(target) < 10:
            self.target_index = (self.target_index + 1) % len(self.patrol_points)
    #This function makes the enemy move repeatedly between predefined patrol points.
    def _chase_or_patrol(self, dt: float, player_rect: pygame.Rect, walls: list[pygame.Rect]) -> None:
        player_pos = pygame.Vector2(player_rect.center)
        self_pos = pygame.Vector2(self.rect.center)
        self.is_chasing = self_pos.distance_to(player_pos) < self.chase_radius
        if self.is_chasing:
            self._move_toward(player_pos, dt, walls)
        else:
            self._patrol(dt, walls)
    # This function makes the enemy chase the player when within detection range; otherwise, it continues patrolling.
    def _wander(self, dt: float, player_rect: pygame.Rect, walls: list[pygame.Rect]) -> None:
        if not self.patrol_points:
            self.patrol_points = [pygame.Vector2(self.rect.center)]
        self._chase_or_patrol(dt, player_rect, walls)
# This function controls enemies that wander around and chase the player when nearby.
    def _boss_update(self, dt: float, player_rect: pygame.Rect, walls: list[pygame.Rect]) -> None:
        self.is_chasing = True
        self.teleport_timer -= dt
        if self.teleport_timer <= 0:
            px, py = player_rect.center
            offset = random.choice([(190, 0), (-190, 0), (0, 150), (0, -150)])
            self.rect.center = (max(60, min(800, px + offset[0])), max(60, min(480, py + offset[1])))
            self.teleport_timer = random.uniform(4.5, 7.0)
        self._move_toward(pygame.Vector2(player_rect.center), dt, walls)
#         Always chases player
# Can teleport near player
# Continues attacking

    def _move_toward(self, target: pygame.Vector2, dt: float, walls: list[pygame.Rect]) -> None:
        current = pygame.Vector2(self.rect.center)
        delta = target - current
        if delta.length_squared() == 0:
            return
        move = delta.normalize() * self.speed * dt
        old = self.rect.copy()
        self.rect.centerx += round(move.x)
        self.rect.centery += round(move.y)
        if any(self.rect.colliderect(wall) for wall in walls):
            self.rect = old
    # This function moves the enemy toward a specified target position while checking for wall collisions.
    def take_damage(self, amount: int) -> bool:
        if not self.can_be_killed:
            return False
        self.hp = max(0, self.hp - amount)
        return self.hp <= 0
# This function reduces the enemy's health when attacked and determines whether the enemy has been defeated.
    def draw(self, surface: pygame.Surface) -> None:
        if self.name == "Mutated Laboratory Spider":
            pygame.draw.ellipse(surface, self.color, self.rect)
            for dx in (-10, 0, 10):
                pygame.draw.line(surface, self.color, (self.rect.centerx, self.rect.centery), (self.rect.x + dx, self.rect.y - 8), 2)
                pygame.draw.line(surface, self.color, (self.rect.centerx, self.rect.centery), (self.rect.x + dx, self.rect.bottom + 8), 2)
        elif "Ghost" in self.name or "Voss" in self.name:
            pygame.draw.ellipse(surface, self.color, self.rect)
            pygame.draw.rect(surface, self.color, self.rect.inflate(-12, 10), border_radius=8)
        elif "Rat" in self.name:
            pygame.draw.ellipse(surface, self.color, self.rect)
            pygame.draw.circle(surface, (235, 240, 170), (self.rect.right - 7, self.rect.y + 9), 4)
        elif "Phantom" in self.name:
            pygame.draw.ellipse(surface, self.color, self.rect.inflate(18, -10))
            pygame.draw.circle(surface, (210, 215, 230), (self.rect.centerx + 8, self.rect.centery - 3), 3)
        elif "Stalker" in self.name:
            pygame.draw.polygon(surface, self.color, [(self.rect.centerx, self.rect.y - 10), (self.rect.right + 7, self.rect.bottom), (self.rect.x - 7, self.rect.bottom)])
            pygame.draw.circle(surface, (130, 20, 30), self.rect.center, 4)
        elif "Experiment" in self.name:
            pygame.draw.circle(surface, self.color, self.rect.center, 24)
            pygame.draw.circle(surface, (80, 180, 120), (self.rect.centerx - 10, self.rect.centery - 8), 7)
            pygame.draw.circle(surface, (210, 70, 85), (self.rect.centerx + 12, self.rect.centery + 9), 8)
        else:
            pygame.draw.polygon(
                surface,
                self.color,
                [(self.rect.centerx, self.rect.y), (self.rect.right, self.rect.centery), (self.rect.centerx, self.rect.bottom), (self.rect.x, self.rect.centery)],
            )
        if self.can_be_killed:
            self._draw_health(surface)
    # This function renders the enemy on the game screen using different visual designs based on enemy type.
    def _draw_health(self, surface: pygame.Surface) -> None:
        width = self.rect.width
        y = self.rect.y - 8
        pygame.draw.rect(surface, (40, 12, 16), (self.rect.x, y, width, 4))
        pygame.draw.rect(surface, (190, 52, 60), (self.rect.x, y, int(width * (self.hp / self.max_hp)), 4))
# This function displays the enemy's health bar above the enemy.

class Ghost(Enemy):
    def __init__(
        self,
        pos: tuple[int, int],
        patrol_points: list[tuple[int, int]],
        name: str = "Dr. Voss Ghost",
        hp: int = 999,
        damage: int = 22,
        speed: int = 170,
        behavior: str = "chase",
        can_be_killed: bool = False,
        attack_interval: float = 1.7,
    ) -> None:
        super().__init__(
            name,
            pos,
            patrol_points,
            speed=speed,
            damage_per_sec=damage,
            hp=hp,
            color=COLOR_GHOST,
            behavior=behavior,
            can_be_killed=can_be_killed,
            chase_radius=245,
            attack_interval=attack_interval,
        )
# The Ghost class inherits from the Enemy class and creates a special enemy with ghost-specific attributes such as chasing behavior and immunity to damage.