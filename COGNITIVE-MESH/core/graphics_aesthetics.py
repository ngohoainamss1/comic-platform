"""
Advanced Game Graphics & Aesthetics Engine (`graphics_aesthetics.py`).
Provides safe lighting vignettes, bloom/glow effects, smooth rendering, and modern UI glassmorphism.
"""

from __future__ import annotations

import pygame
import math

class GraphicsAestheticsEngine:
    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.vignette = pygame.Surface((width, height), pygame.SRCALPHA)
        self._build_vignette()

    def _build_vignette(self) -> None:
        # Fill with fully transparent white first to avoid BLEND_RGBA_MULT blackouts
        self.vignette.fill((255, 255, 255, 0))
        center_x, center_y = self.width // 2, self.height // 2
        max_radius = math.hypot(center_x, center_y)
        # Draw subtle dark gradient at corners using normal alpha blend
        for r in range(int(max_radius), int(max_radius * 0.4), -8):
            alpha = int(80 * ((r - max_radius * 0.4) / (max_radius * 0.6)))
            pygame.draw.circle(self.vignette, (0, 0, 0, max(0, min(255, alpha))), (center_x, center_y), r)

    def draw_glowing_orb(self, surface: pygame.Surface, x: int, y: int, radius: int, color: tuple[int, int, int]) -> None:
        glow_surf = pygame.Surface((radius * 6, radius * 6), pygame.SRCALPHA)
        center = radius * 3
        pygame.draw.circle(glow_surf, (*color, 30), (center, center), radius * 2.5)
        pygame.draw.circle(glow_surf, (*color, 70), (center, center), radius * 1.5)
        pygame.draw.circle(glow_surf, (*color, 200), (center, center), radius)
        surface.blit(glow_surf, (x - center, y - center), special_flags=pygame.BLEND_ADD)

    def draw_glassmorphism_panel(self, surface: pygame.Surface, rect: pygame.Rect, border_color: tuple[int, int, int]) -> None:
        panel_surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        panel_surf.fill((15, 15, 30, 220))
        pygame.draw.rect(panel_surf, (*border_color, 200), panel_surf.get_rect(), 2, border_radius=12)
        surface.blit(panel_surf, rect.topleft)

    def apply_vignette(self, surface: pygame.Surface) -> None:
        # Use standard alpha blit instead of BLEND_RGBA_MULT to prevent black screen
        surface.blit(self.vignette, (0, 0))
