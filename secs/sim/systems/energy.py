"""EnergySystem — metabolism and starvation.

==========================================================================
TEACHING POINT: Systems can "kill" entities by adding components.
==========================================================================

Instead of calling ``entity.die()`` (OOP style), the EnergySystem adds
a ``Dead`` component to starving entities.  Other systems use
``excluded=[Dead]`` in their queries to skip dead entities.  This is
the ECS way: death is a component, not a method call.

The EnergySystem also demonstrates terrain interaction: entities on
sand or forest tiles have modified metabolism rates, reading terrain
data from the Grid resource.
"""

from __future__ import annotations

from secs.core.system import System
from secs.core.query import Query
from secs.sim.components import Energy, Dead, Position
from secs.sim.events import EntityDied
from secs.sim.terrain import Grid, TerrainType

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from secs.core.world import World


class EnergySystem(System):
    """Drain energy each tick.  Starving entities die."""

    priority = 10

    def process(self, world: World, dt: float) -> None:
        grid = world.get_resource("grid") if world.has_resource("grid") else None
        query = Query(required=[Energy], excluded=[Dead])

        for row in world.query(query):
            energy = row[Energy]
            drain = energy.metabolism

            # Terrain modifier: sand and forest increase energy drain
            if grid is not None and world.has_component(row.entity, Position):
                pos = world.get_component(row.entity, Position)
                if grid.in_bounds(pos.x, pos.y):
                    terrain = grid.get(pos.x, pos.y)
                    if terrain == TerrainType.SAND:
                        drain *= 1.3  # Hotter — burns more energy
                    elif terrain == TerrainType.FOREST:
                        drain *= 0.8  # Shade — slightly less energy drain

            energy.current -= drain
            energy.current = min(energy.current, energy.maximum)

            if energy.current <= 0:
                energy.current = 0
                world.add_component(row.entity, Dead(cause="starvation"))
                world.events.emit(
                    EntityDied(entity=row.entity, cause="starvation")
                )
