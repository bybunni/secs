"""AgingSystem — the simplest possible system.

==========================================================================
TEACHING POINT: This is what a system looks like.
==========================================================================

Read this system first.  It's the simplest one: increment a counter,
check a condition, and react.  Every system follows this same pattern:

1. Query for entities with the right components.
2. For each matching entity, read/write component data.
3. Optionally emit events.

AgingSystem increments ``Age.current`` each tick.  When an entity
reaches its ``max_lifespan``, it dies of old age.

Notice: the system doesn't know what KIND of entity it's aging.  It
processes herbivores, predators, plants — anything with an Age component.
This generality is a core ECS benefit.
"""

from __future__ import annotations

from secs.core.system import System
from secs.core.query import Query
from secs.sim.components import Age, Dead
from secs.sim.events import EntityDied

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from secs.core.world import World


class AgingSystem(System):
    """Increment age and kill entities that exceed their lifespan."""

    priority = 0  # Runs first — aging happens before everything else

    def process(self, world: World, dt: float) -> None:
        query = Query(required=[Age], excluded=[Dead])
        for row in world.query(query):
            age = row[Age]
            age.current += 1
            if age.current >= age.max_lifespan:
                world.add_component(row.entity, Dead(cause="old_age"))
                world.events.emit(EntityDied(entity=row.entity, cause="old_age"))
