"""DecaySystem — corpse decomposition and entity cleanup.

==========================================================================
TEACHING POINT: Entity lifecycle end — from alive to dead to gone.
==========================================================================

The full lifecycle of an entity in this simulation:

1. **Spawned**: Entity is created with components (e.g., via a prefab).
2. **Alive**: Systems process it normally each tick.
3. **Dead**: Some system adds ``Dead`` marker.  Most systems skip it
   (via ``excluded=[Dead]``).  CombatSystem may add ``Decaying``.
4. **Decaying**: DecaySystem counts down ``Decaying.ticks_remaining``.
5. **Destroyed**: When the counter hits 0, the entity is despawned.

This multi-stage death is deliberate.  A corpse that instantly vanishes
can't be eaten.  By adding Decaying(15), a dead creature remains on the
grid for 15 ticks as potential food before finally being cleaned up.
"""

from __future__ import annotations

from secs.core.system import System
from secs.core.query import Query
from secs.sim.components import Dead, Decaying

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from secs.core.world import World


class DecaySystem(System):
    """Count down decaying entities and despawn them when done."""

    priority = 80

    def process(self, world: World, dt: float) -> None:
        query = Query(required=[Decaying])
        for row in world.query(query):
            decaying = row[Decaying]
            decaying.ticks_remaining -= 1
            if decaying.ticks_remaining <= 0:
                world.destroy(row.entity)

        # Also clean up Dead entities that have no Decaying component
        # (e.g., entities that died of old age or starvation)
        dead_query = Query(required=[Dead], excluded=[Decaying])
        for row in world.query(dead_query):
            world.destroy(row.entity)
