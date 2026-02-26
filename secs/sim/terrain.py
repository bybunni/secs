"""Terrain — the grid world itself.

==========================================================================
NOT EVERYTHING NEEDS TO BE AN ENTITY.
==========================================================================

The grid is stored as a **resource** on the World, not as entities.
Why?  A 40x25 grid has 1,000 tiles.  Making each tile an entity with
components would mean 1,000 entities that never move, never change,
and never interact — just wasted overhead.

Resources are for data that is truly global and singular: there's exactly
one grid, shared by all systems.  Systems access it via::

    grid = world.get_resource("grid")

This is an important design decision.  The rule of thumb:

- **Entity + Components**: for things that are dynamic, composed, and
  varied (creatures, food, obstacles).
- **Resource**: for global singletons that don't benefit from ECS
  composition (the grid, the random number generator, config settings).
"""

from __future__ import annotations

import random
from enum import StrEnum


class TerrainType(StrEnum):
    """Terrain types that affect movement and visibility."""
    GRASS = "grass"    # Normal terrain — plants grow here
    WATER = "water"    # Impassable to all creatures
    SAND = "sand"      # Slower movement, no plant growth
    FOREST = "forest"  # Slower movement, reduces vision range
    ROCK = "rock"      # Impassable


# Terrain rendering: (character, ANSI color name)
TERRAIN_DISPLAY = {
    TerrainType.GRASS:  (".", "green"),
    TerrainType.WATER:  ("~", "blue"),
    TerrainType.SAND:   (":", "yellow"),
    TerrainType.FOREST: ("^", "bright_green"),
    TerrainType.ROCK:   ("#", "white"),
}


class Grid:
    """A 2D grid of terrain tiles, stored as a World resource.

    Usage::

        grid = Grid(40, 25)
        grid.tiles[y][x]          # TerrainType at (x, y)
        grid.passable(5, 3)       # Can entities walk here?
        grid.neighbors(5, 3)      # Adjacent passable cells

    Note: tiles are accessed as ``tiles[y][x]`` (row-major) but the
    public API uses ``(x, y)`` — x is column, y is row.
    """

    def __init__(self, width: int = 40, height: int = 25) -> None:
        self.width = width
        self.height = height
        # Initialize all grass
        self.tiles: list[list[TerrainType]] = [
            [TerrainType.GRASS for _ in range(width)]
            for _ in range(height)
        ]

    def get(self, x: int, y: int) -> TerrainType:
        """Get the terrain type at (x, y)."""
        return self.tiles[y][x]

    def set(self, x: int, y: int, terrain: TerrainType) -> None:
        """Set the terrain type at (x, y)."""
        self.tiles[y][x] = terrain

    def in_bounds(self, x: int, y: int) -> bool:
        """Check if coordinates are within the grid."""
        return 0 <= x < self.width and 0 <= y < self.height

    def passable(self, x: int, y: int) -> bool:
        """Check if a cell can be walked through."""
        if not self.in_bounds(x, y):
            return False
        terrain = self.tiles[y][x]
        return terrain not in (TerrainType.WATER, TerrainType.ROCK)

    def neighbors(self, x: int, y: int) -> list[tuple[int, int]]:
        """Return passable cardinal neighbors of (x, y)."""
        result = []
        for dx, dy in [(0, -1), (0, 1), (-1, 0), (1, 0)]:
            nx, ny = x + dx, y + dy
            if self.passable(nx, ny):
                result.append((nx, ny))
        return result

    def all_passable(self) -> list[tuple[int, int]]:
        """Return all passable (x, y) positions."""
        result = []
        for y in range(self.height):
            for x in range(self.width):
                if self.passable(x, y):
                    result.append((x, y))
        return result


def generate_terrain(width: int, height: int, rng: random.Random) -> Grid:
    """Generate a grid with varied terrain using simple cluster placement.

    The algorithm:
    1. Start with all grass.
    2. Place a river (connected strip of water).
    3. Scatter forest clusters.
    4. Scatter sand patches.
    5. Place a few rock formations.

    This isn't Perlin noise — it's simple enough to understand and debug,
    while still producing interesting maps.
    """
    grid = Grid(width, height)

    # -- River: a vertical-ish strip of water ---
    river_x = rng.randint(width // 4, 3 * width // 4)
    for y in range(height):
        river_x += rng.randint(-1, 1)
        river_x = max(1, min(width - 2, river_x))
        for dx in range(rng.randint(1, 3)):
            if grid.in_bounds(river_x + dx, y):
                grid.set(river_x + dx, y, TerrainType.WATER)

    # -- Forest clusters ---
    num_forests = rng.randint(3, 6)
    for _ in range(num_forests):
        cx = rng.randint(0, width - 1)
        cy = rng.randint(0, height - 1)
        radius = rng.randint(2, 4)
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                fx, fy = cx + dx, cy + dy
                if (grid.in_bounds(fx, fy)
                        and abs(dx) + abs(dy) <= radius
                        and grid.get(fx, fy) == TerrainType.GRASS
                        and rng.random() < 0.7):
                    grid.set(fx, fy, TerrainType.FOREST)

    # -- Sand patches ---
    num_sand = rng.randint(2, 4)
    for _ in range(num_sand):
        cx = rng.randint(0, width - 1)
        cy = rng.randint(0, height - 1)
        radius = rng.randint(1, 3)
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                sx, sy = cx + dx, cy + dy
                if (grid.in_bounds(sx, sy)
                        and abs(dx) + abs(dy) <= radius
                        and grid.get(sx, sy) == TerrainType.GRASS
                        and rng.random() < 0.6):
                    grid.set(sx, sy, TerrainType.SAND)

    # -- Rock formations ---
    num_rocks = rng.randint(2, 5)
    for _ in range(num_rocks):
        rx = rng.randint(0, width - 1)
        ry = rng.randint(0, height - 1)
        for dy in range(-1, 2):
            for dx in range(-1, 2):
                bx, by = rx + dx, ry + dy
                if (grid.in_bounds(bx, by)
                        and grid.get(bx, by) not in (TerrainType.WATER,)
                        and rng.random() < 0.5):
                    grid.set(bx, by, TerrainType.ROCK)

    return grid
