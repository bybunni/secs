"""GrowthSystem — plants regrow on grass tiles.

==========================================================================
TEACHING POINT: Systems can spawn entities periodically.
==========================================================================

GrowthSystem demonstrates that entity creation isn't just an
initialization step — systems can create new entities during the
simulation.  Every few ticks, new plants sprout on grass tiles
(if the tile isn't already occupied by a plant).

This creates the food supply that drives the whole ecosystem.
Without plant regrowth, herbivores would eat everything and starve.
With it, you get a sustainable food chain.
"""

from __future__ import annotations

import random as _random_module

from secs.core.system import System
from secs.core.query import Query
from secs.sim.components import PlantGrowth, Position
from secs.sim.terrain import Grid, TerrainType

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from secs.core.world import World


class GrowthSystem(System):
    """Periodically spawn new plants on empty grass tiles."""

    priority = 90

    def __init__(self, seed: int | None = None, max_plants: int = 60) -> None:
        self._rng = _random_module.Random(seed)
        self._max_plants = max_plants

    def process(self, world: World, dt: float) -> None:
        from secs.sim.prefabs import PLANT

        grid = world.get_resource("grid") if world.has_resource("grid") else None
        if grid is None:
            return

        # Count existing plants
        plant_query = Query(required=[PlantGrowth, Position])
        current_plants = len(world.query(plant_query))
        if current_plants >= self._max_plants:
            return

        # Only grow plants every few ticks
        if world.tick % 5 != 0:
            return

        # Find positions occupied by plants
        occupied: set[tuple[int, int]] = set()
        for row in world.query(plant_query):
            pos = row[Position]
            occupied.add((pos.x, pos.y))

        # Find valid grass tiles for new plants
        candidates = []
        for y in range(grid.height):
            for x in range(grid.width):
                if grid.get(x, y) == TerrainType.GRASS and (x, y) not in occupied:
                    candidates.append((x, y))

        if not candidates:
            return

        # Spawn 1-3 new plants
        num_new = min(self._rng.randint(1, 3), self._max_plants - current_plants)
        num_new = min(num_new, len(candidates))
        chosen = self._rng.sample(candidates, num_new)
        for x, y in chosen:
            PLANT.spawn(world, Position=Position(x, y))
