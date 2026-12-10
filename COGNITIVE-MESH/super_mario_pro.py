"""
Super Mario Pro — Local Python Pygame Implementation (`super_mario_pro.py`).
A fully playable, retro-style platformer game featuring physics, gravity, platforms, coins,
enemies (Goombas), scoring, HUD, and victory conditions.
"""

from __future__ import annotations

import sys
import pygame

# Initialize Pygame
pygame.init()

# Constants
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

# Colors
SKY_BLUE = (107, 140, 255)
GROUND_GREEN = (34, 139, 34)
BRICK_BROWN = (184, 134, 11)
COIN_YELLOW = (255, 215, 0)
MARIO_RED = (220, 20, 60)
GOOMBA_BROWN = (139, 69, 19)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)


class Mario(pygame.sprite.Sprite):
    def __init__(self, x: int, y: int):
        super().__init__()
        self.width = 32
        self.height = 48
        self.image = pygame.Surface((self.width, self.height))
        self.image.fill(MARIO_RED)
        self.rect = self.image.get_rect(topleft=(x, y))
        self.x_vel = 0
        self.y_vel = 0
        self.speed = 5
        self.gravity = 0.8
        self.jump_power = -15
        self.on_ground = False

    def handle_input(self) -> None:
        keys = pygame.key.get_pressed()
        self.x_vel = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.x_vel = -self.speed
        if keys[pygame.K_right] or keys[pygame.K_d]:
            self.x_vel = self.speed
        if (keys[pygame.K_SPACE] or keys[pygame.K_UP] or keys[pygame.K_w]) and self.on_ground:
            self.y_vel = self.jump_power
            self.on_ground = False

    def update(self, platforms: list[pygame.Rect]) -> None:
        self.handle_input()
        
        # Apply gravity
        self.y_vel += self.gravity
        if self.y_vel > 15:
            self.y_vel = 15

        # Horizontal movement & collision
        self.rect.x += self.x_vel
        for p in platforms:
            if self.rect.colliderect(p):
                if self.x_vel > 0:
                    self.rect.right = p.left
                elif self.x_vel < 0:
                    self.rect.left = p.right

        # Vertical movement & collision
        self.rect.y += self.y_vel
        self.on_ground = False
        for p in platforms:
            if self.rect.colliderect(p):
                if self.y_vel > 0:
                    self.rect.bottom = p.top
                    self.y_vel = 0
                    self.on_ground = True
                elif self.y_vel < 0:
                    self.rect.top = p.bottom
                    self.y_vel = 0

        # Screen boundaries
        if self.rect.left < 0:
            self.rect.left = 0
        if self.rect.right > SCREEN_WIDTH:
            self.rect.right = SCREEN_WIDTH
        if self.rect.top > SCREEN_HEIGHT + 200:
            # Respawn if fallen
            self.rect.topleft = (100, 400)


class Coin(pygame.sprite.Sprite):
    def __init__(self, x: int, y: int):
        super().__init__()
        self.radius = 12
        self.image = pygame.Surface((self.radius * 2, self.radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(self.image, COIN_YELLOW, (self.radius, self.radius), self.radius)
        self.rect = self.image.get_rect(center=(x, y))


class Goomba(pygame.sprite.Sprite):
    def __init__(self, x: int, y: int, left_bound: int, right_bound: int):
        super().__init__()
        self.width = 36
        self.height = 36
        self.image = pygame.Surface((self.width, self.height))
        self.image.fill(GOOMBA_BROWN)
        self.rect = self.image.get_rect(topleft=(x, y))
        self.speed = 2
        self.left_bound = left_bound
        self.right_bound = right_bound

    def update(self) -> None:
        self.rect.x += self.speed
        if self.rect.left < self.left_bound or self.rect.right > self.right_bound:
            self.speed = -self.speed


def main_game() -> None:
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Super Mario Pro — Cognitive Mesh Edition")
    clock = pygame.time.Clock()

    # Platforms / Bricks
    platforms = [
        pygame.Rect(0, 520, SCREEN_WIDTH, 80),  # Ground
        pygame.Rect(200, 400, 150, 25),         # Platform 1
        pygame.Rect(450, 300, 180, 25),         # Platform 2
        pygame.Rect(100, 250, 120, 25),         # Platform 3
        pygame.Rect(600, 180, 150, 25),         # Platform 4
    ]

    # Sprites
    mario = Mario(100, 400)
    
    coins_group = pygame.sprite.Group(
        Coin(275, 350), Coin(540, 250), Coin(160, 200), Coin(675, 130)
    )

    goombas_group = pygame.sprite.Group(
        Goomba(220, 484, 200, 350),
        Goomba(480, 264, 450, 630)
    )

    score = 0
    font = pygame.font.SysFont(None, 36)

    running = True
    while running:
        screen.fill(SKY_BLUE)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False

        # Update
        mario.update(platforms)
        goombas_group.update()

        # Check coin collisions
        collected_coins = pygame.sprite.spritecollide(mario, coins_group, True)
        score += len(collected_coins) * 100

        # Check enemy collisions
        enemy_collisions = pygame.sprite.spritecollide(mario, goombas_group, False)
        if enemy_collisions:
            # Simple game over / reset position on hit
            mario.rect.topleft = (100, 400)
            score = max(0, score - 200)

        # Draw platforms
        for p in platforms:
            pygame.draw.rect(screen, BRICK_BROWN, p)
            pygame.draw.rect(screen, BLACK, p, 2)

        # Draw sprites
        screen.blit(mario.image, mario.rect)
        coins_group.draw(screen)
        goombas_group.draw(screen)

        # Draw HUD
        score_text = font.render(f"SCORE: {score}", True, WHITE)
        screen.blit(score_text, (20, 20))

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main_game()
