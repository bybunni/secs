"""ReproductionSystem — spawn offspring using prefabs.

==========================================================================
TEACHING POINT: Prefabs in action — spawning entities at runtime.
==========================================================================

When a creature has enough energy and its reproduction cooldown is ready,
this system spawns a child entity using the same prefab.  The child
appears on an adjacent cell with fresh components.

This demonstrates:
1. **Prefabs**: We don't manually construct 15 components — we use a
   template and override just the position.
2. **Runtime entity creation**: New entities are spawned by systems,
   not by some central game loop.  The world grows organically.
3. **Energy economics**: Reproduction costs energy, creating a natural
   population balance.  Too many creatures → food scarcity → starvation
   → population decline → food recovery → cycle repeats.
"""

from __future__ import annotations

from secs.core.system import System
from secs.core.query import Query
from secs.sim.components import (
    Dead, Diet, DietType, Energy, Position, Reproductive,
)
from secs.sim.events import EntityBorn
from secs.sim.terrain import Grid

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from secs.core.world import World


class ReproductionSystem(System):
    """Creatures with sufficient energy spawn offspring."""

    priority = 70

    def process(self, world: World, dt: float) -> None:
        from secs.sim.prefabs import HERBIVORE, PREDATOR

        grid = world.get_resource("grid") if world.has_resource("grid") else None

        query = Query(
            required=[Reproductive, Energy, Position, Diet],
            excluded=[Dead],
        )
        for row in world.query(query):
            repro = row[Reproductive]

            # Cooldown tick-down
            if repro.ticks_until_ready > 0:
                repro.ticks_until_ready -= 1
                continue

            energy = row[Energy]
            # Need enough energy to reproduce
            if energy.current < repro.energy_cost:
                continue

            pos = row[Position]
            diet = row[Diet]

            # Find an adjacent free cell
            spawn_pos = None
            if grid is not None:
                for nx, ny in grid.neighbors(pos.x, pos.y):
                    spawn_pos = (nx, ny)
                    break

            if spawn_pos is None:
                continue

            # Deduct energy cost
            energy.current -= repro.energy_cost
            repro.ticks_until_ready = repro.cooldown

            # Spawn offspring using the appropriate prefab
            prefab = PREDATOR if diet.type == DietType.CARNIVORE else HERBIVORE
            child = prefab.spawn(world, Position=Position(spawn_pos[0], spawn_pos[1]))

            world.events.emit(EntityBorn(parent=row.entity, child=child))
