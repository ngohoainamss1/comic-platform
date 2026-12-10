"""
Snake Game Pro — Advanced UI-UX & 2.5D/3D Aesthetics Edition (`snake_game.py`).
Integrated with GraphicsAestheticsEngine for glassmorphism HUD, bloom lighting, glow effects,
smooth organic snake rendering, and gorgeous modern arcade UI.
"""

from __future__ import annotations

import sys
import random
import math
import pygame
from pathlib import Path

# Add root for core aesthetics engine
root_dir = Path(__file__).resolve().parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from core.graphics_aesthetics import GraphicsAestheticsEngine

# Initialize Pygame
pygame.init()

# Constants
WIDTH, HEIGHT = 800, 600
GRID_SIZE = 24
GRID_WIDTH = WIDTH // GRID_SIZE
GRID_HEIGHT = HEIGHT // GRID_SIZE
FPS = 60

# Modern Cyber-Garden / Glassmorphism Palette
BG_COLOR = (10, 12, 24)
GRASS_1 = (18, 32, 24)
GRASS_2 = (24, 44, 32)
SNAKE_HEAD = (0, 255, 130)
SNAKE_BODY = (0, 210, 100)
APPLE_RED = (255, 45, 85)
TEXT_COLOR = (240, 245, 255)
ACCENT_CYAN = (0, 229, 255)


class Particle:
    def __init__(self, x: float, y: float, color: tuple[int, int, int]):
        self.x = x
        self.y = y
        self.color = color
        angle = random.uniform(0, 6.28)
        speed = random.uniform(2, 8)
        self.vx = speed * math.cos(angle)
        self.vy = speed * math.sin(angle)
        self.life = 1.0
        self.decay = random.uniform(0.02, 0.05)

    def update(self) -> None:
        self.x += self.vx
        self.y += self.vy
        self.life -= self.decay

    def draw(self, surface: pygame.Surface, aesthetics: GraphicsAestheticsEngine) -> None:
        if self.life > 0:
            radius = int(5 * self.life)
            if radius > 0:
                aesthetics.draw_glowing_orb(surface, int(self.x), int(self.y), radius, self.color)


class SnakeGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Snake Game Pro — Ultimate Aesthetics Edition")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("arial", 22, bold=True)
        self.title_font = pygame.font.SysFont("arial", 44, bold=True)

        self.aesthetics = GraphicsAestheticsEngine(WIDTH, HEIGHT)

        self.reset_game()

    def reset_game(self) -> None:
        initial_segments = [
            {"x": GRID_WIDTH // 2, "y": GRID_HEIGHT // 2},
            {"x": GRID_WIDTH // 2 - 1, "y": GRID_HEIGHT // 2},
            {"x": GRID_WIDTH // 2 - 2, "y": GRID_HEIGHT // 2},
        ]
        self.snake = []
        for seg in initial_segments:
            self.snake.append({
                "x": float(seg["x"]),
                "y": float(seg["y"]),
                "target_x": float(seg["x"]),
                "target_y": float(seg["y"])
            })

        self.direction = "RIGHT"
        self.next_direction = "RIGHT"
        self.score = 0
        self.high_score = getattr(self, "high_score", 0)
        self.game_over = False
        self.paused = False

        self.spawn_apple()
        self.particles: list[Particle] = []
        self.move_timer = 0
        self.move_delay = 120
        self.tongue_timer = 0

    def spawn_apple(self) -> None:
        while True:
            ax = random.randint(1, GRID_WIDTH - 2)
            ay = random.randint(3, GRID_HEIGHT - 2)
            if not any(int(seg["target_x"]) == ax and int(seg["target_y"]) == ay for seg in self.snake):
                self.apple = {"x": float(ax), "y": float(ay)}
                break

    def create_particles(self, gx: float, gy: float, color: tuple[int, int, int]) -> None:
        px = gx * GRID_SIZE + GRID_SIZE // 2
        py = gy * GRID_SIZE + GRID_SIZE // 2
        for _ in range(45):
            self.particles.append(Particle(px, py, color))

    def handle_input(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
                elif event.key == pygame.K_r and self.game_over:
                    self.reset_game()
                elif event.key == pygame.K_p:
                    self.paused = not self.paused
                elif not self.paused and not self.game_over:
                    if event.key in (pygame.K_UP, pygame.K_w) and self.direction != "DOWN":
                        self.next_direction = "UP"
                    elif event.key in (pygame.K_DOWN, pygame.K_s) and self.direction != "UP":
                        self.next_direction = "DOWN"
                    elif event.key in (pygame.K_LEFT, pygame.K_a) and self.direction != "RIGHT":
                        self.next_direction = "LEFT"
                    elif event.key in (pygame.K_RIGHT, pygame.K_d) and self.direction != "LEFT":
                        self.next_direction = "RIGHT"

    def update(self, dt: int) -> None:
        if self.game_over or self.paused:
            return

        self.move_timer += dt
        self.tongue_timer += dt

        lerp_speed = 0.3
        for seg in self.snake:
            seg["x"] += (seg["target_x"] - seg["x"]) * lerp_speed
            seg["y"] += (seg["target_y"] - seg["y"]) * lerp_speed

        if self.move_timer >= self.move_delay:
            self.move_timer = 0
            self.direction = self.next_direction

            head_target = {"target_x": self.snake[0]["target_x"], "target_y": self.snake[0]["target_y"]}
            if self.direction == "UP":
                head_target["target_y"] -= 1
            elif self.direction == "DOWN":
                head_target["target_y"] += 1
            elif self.direction == "LEFT":
                head_target["target_x"] -= 1
            elif self.direction == "RIGHT":
                head_target["target_x"] += 1

            if head_target["target_x"] < 0 or head_target["target_x"] >= GRID_WIDTH or head_target["target_y"] < 2 or head_target["target_y"] >= GRID_HEIGHT:
                self.game_over = True
                return

            if any(seg["target_x"] == head_target["target_x"] and seg["target_y"] == head_target["target_y"] for seg in self.snake):
                self.game_over = True
                return

            new_head = {
                "x": self.snake[0]["target_x"],
                "y": self.snake[0]["target_y"],
                "target_x": head_target["target_x"],
                "target_y": head_target["target_y"]
            }
            self.snake.insert(0, new_head)

            if int(head_target["target_x"]) == int(self.apple["x"]) and int(head_target["target_y"]) == int(self.apple["y"]):
                self.score += 15
                if self.score > self.high_score:
                    self.high_score = self.score

                self.create_particles(self.apple["x"], self.apple["y"], APPLE_RED)
                self.spawn_apple()
                self.move_delay = max(55, 120 - (self.score // 100) * 5)
            else:
                self.snake.pop()

        for p in self.particles[:]:
            p.update()
            if p.life <= 0:
                self.particles.remove(p)

    def draw(self) -> None:
        self.screen.fill(BG_COLOR)

        # Draw smooth stylized cyber-garden checkerboard (subtle aesthetics)
        for x in range(0, WIDTH, GRID_SIZE * 2):
            for y in range(50, HEIGHT, GRID_SIZE * 2):
                pygame.draw.rect(self.screen, GRASS_1, (x, y, GRID_SIZE, GRID_SIZE))
                pygame.draw.rect(self.screen, GRASS_2, (x + GRID_SIZE, y + GRID_SIZE, GRID_SIZE, GRID_SIZE))

        # Modern Glassmorphism Top HUD Bar
        hud_rect = pygame.Rect(15, 12, WIDTH - 30, 42)
        self.aesthetics.draw_glassmorphism_panel(self.screen, hud_rect, ACCENT_CYAN)

        score_surface = self.font.render(f"SCORE: {self.score}", True, TEXT_COLOR)
        high_surface = self.font.render(f"HIGH SCORE: {self.high_score}", True, ACCENT_CYAN)
        self.screen.blit(score_surface, (hud_rect.x + 20, hud_rect.y + 10))
        self.screen.blit(high_surface, (hud_rect.right - high_surface.get_width() - 20, hud_rect.y + 10))

        # Draw Glowing 3D Apple Food
        ax = int(self.apple["x"] * GRID_SIZE + GRID_SIZE // 2)
        ay = int(self.apple["y"] * GRID_SIZE + GRID_SIZE // 2)
        self.aesthetics.draw_glowing_orb(self.screen, ax, ay, 12, APPLE_RED)
        pygame.draw.circle(self.screen, (255, 255, 255), (ax - 3, ay - 3), 3)

        # Draw Smooth Organic Snake with Glow & Spline Interpolation
        for i, seg in enumerate(self.snake):
            px = int(seg["x"] * GRID_SIZE + GRID_SIZE // 2)
            py = int(seg["y"] * GRID_SIZE + GRID_SIZE // 2)
            radius = int((GRID_SIZE // 2 - 1) * (1.0 - 0.35 * (i / max(1, len(self.snake) - 1))))
            color = SNAKE_HEAD if i == 0 else SNAKE_BODY
            
            # Glow effect for snake
            self.aesthetics.draw_glowing_orb(self.screen, px, py, radius, color)

            if i == 0:
                # Glowing eyes
                pygame.draw.circle(self.screen, (255, 255, 255), (px - 4, py - 4), 3)
                pygame.draw.circle(self.screen, (255, 255, 255), (px + 4, py - 4), 3)

        # Draw particles with bloom
        for p in self.particles:
            p.draw(self.screen, self.aesthetics)

        # Apply cinematic lighting vignette
        self.aesthetics.apply_vignette(self.screen)

        # Overlays
        if self.paused:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            self.screen.blit(overlay, (0, 0))
            pause_text = self.title_font.render("PAUSED", True, TEXT_COLOR)
            self.screen.blit(pause_text, (WIDTH // 2 - pause_text.get_width() // 2, HEIGHT // 2 - 30))

        if self.game_over:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((10, 5, 20, 220))
            self.screen.blit(overlay, (0, 0))

            go_text = self.title_font.render("GAME OVER", True, APPLE_RED)
            restart_text = self.font.render("Press 'R' to Restart or 'ESC' to Quit", True, TEXT_COLOR)
            self.screen.blit(go_text, (WIDTH // 2 - go_text.get_width() // 2, HEIGHT // 2 - 50))
            self.screen.blit(restart_text, (WIDTH // 2 - restart_text.get_width() // 2, HEIGHT // 2 + 20))

        pygame.display.flip()

    def run(self) -> None:
        last_time = pygame.time.get_ticks()
        while True:
            current_time = pygame.time.get_ticks()
            dt = current_time - last_time
            last_time = current_time

            self.handle_input()
            self.update(dt)
            self.draw()
            self.clock.tick(FPS)


if __name__ == "__main__":
    game = SnakeGame()
    game.run()
