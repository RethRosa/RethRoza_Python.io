import pygame

from .inventory import Inventory
from .settings import (
    PLAYER_MAX_HP,
    PLAYER_RUN_SPEED,
    PLAYER_SIZE,
    PLAYER_WALK_SPEED,
    FLASHLIGHT_MAX_BATTERY,
)


class Player:
    def __init__(self, pos: tuple[int, int]) -> None:
        self.rect = pygame.Rect(pos[0], pos[1], PLAYER_SIZE, PLAYER_SIZE)
        self.health = PLAYER_MAX_HP
        self.inventory = Inventory()
        self.flashlight_battery = float(FLASHLIGHT_MAX_BATTERY)
        self.facing = pygame.Vector2(1, 0)
        self.attack_cooldown = 0.0
        self.invincibility_timer = 0.0
        # Animation state
        self.anim_direction = "down"   # "down","up","left","right"
        self.anim_frame     = 0
        self.anim_timer     = 0.0
        self.anim_moving    = False

    def update(self, dt: float) -> None:
        self.attack_cooldown = max(0.0, self.attack_cooldown - dt)
        self.invincibility_timer = max(0.0, self.invincibility_timer - dt)
        # This function decreases timers every frame, such as attack cooldown and damage protection time.

    def move(self, dt: float, keys, walls: list[pygame.Rect]) -> bool:
        direction = pygame.Vector2(0, 0)
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            direction.y -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            direction.y += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            direction.x -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            direction.x += 1

        if direction.length_squared() == 0:
            self.anim_moving = False
            return False

        direction = direction.normalize()
        self.facing = direction

        # Determine animation direction
        if abs(direction.x) >= abs(direction.y):
            self.anim_direction = "right" if direction.x > 0 else "left"
        else:
            self.anim_direction = "down" if direction.y > 0 else "up"

        self.anim_moving = True
        speed = PLAYER_RUN_SPEED if keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT] else PLAYER_WALK_SPEED
        movement = direction * speed * dt

        self.rect.x += round(movement.x)
        self._collide_axis(walls, "x")
        self.rect.y += round(movement.y)
        self._collide_axis(walls, "y")
        return True
    def _collide_axis(self, walls: list[pygame.Rect], axis: str) -> None:
        for wall in walls:
            if not self.rect.colliderect(wall):
                continue
            if axis == "x":
                if self.rect.centerx < wall.centerx:
                    self.rect.right = wall.left
                else:
                    self.rect.left = wall.right
            else:
                if self.rect.centery < wall.centery:
                    self.rect.bottom = wall.top
                else:
                    self.rect.top = wall.bottom
        # This function checks and resolves collisions between the player and walls.
    def damage(self, amount: float) -> bool:
        if self.invincibility_timer > 0:
            return False
        self.health = max(0, self.health - amount)
        self.invincibility_timer = 0.85
        return True
# This function reduces the player's health when hit and gives temporary protection so the player cannot be damaged repeatedly in a short time.
    def heal(self, amount: int) -> None:
        self.health = min(PLAYER_MAX_HP, self.health + amount)
    # This function heals the player and ensures the health does not go above the maximum limit.
    def attack_rect(self) -> pygame.Rect:
        reach = 54
        hitbox = self.rect.copy()
        if abs(self.facing.x) > abs(self.facing.y):
            hitbox.width += reach
            if self.facing.x < 0:
                hitbox.right = self.rect.left
            else:
                hitbox.left = self.rect.right
        else:
            hitbox.height += reach
            if self.facing.y < 0:
                hitbox.bottom = self.rect.top
            else:
                hitbox.top = self.rect.bottom
        return hitbox
    # This function creates the player's attack area and is used to check if an enemy is within attack range.
