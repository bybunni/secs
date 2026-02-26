"""The World — the container that ties everything together.

==========================================================================
KEY INSIGHT: The World IS the database.  Systems are queries that run
against it each tick.
==========================================================================

The World is the single source of truth for your entire simulation.
It owns:

- All entities (via ``EntityManager``)
- All component data (via ``ComponentStore``)
- All systems (via ``SystemScheduler``)
- The event bus (via ``EventBus``)
- Global resources (like the terrain grid)

Everything goes through the World.  Systems receive it as their first
argument and use it to query entities, read/write components, emit
events, and access shared resources.


Deferred entity destruction
---------------------------
When you call ``world.destroy(entity)``, the entity is NOT removed
immediately.  Instead, it's added to a pending-destruction list and
actually removed at the **end of the current tick**.

Why?  Consider what happens without deferred destruction:

1. ``CombatSystem`` iterates entities with [Position, Health].
2. Entity #7 takes lethal damage.  We destroy it immediately.
3. Entity #7's components are removed from storage.
4. But ``CombatSystem`` is still iterating the same collection!
   Depending on the iteration order, we might skip entities or crash.

Deferred destruction solves this: systems can safely mark entities for
destruction during iteration, and the actual cleanup happens after ALL
systems have finished for this tick.


Resources
---------
Resources are global singletons that don't belong to any entity.  The
terrain grid is a perfect example: it's one big shared data structure,
not something you'd attach to an entity.  Resources are stored by
string key::

    world.set_resource("grid", Grid(40, 25))
    grid = world.get_resource("grid")

Not everything needs to be an entity — resources exist for data that is
truly global and singular.
"""

from __future__ import annotations

from typing import Any, TypeVar

from secs.core.entity import EntityId, EntityManager
from secs.core.component import ComponentStore
from secs.core.query import Query, QueryResult, QueryRow
from secs.core.event import Event, EventBus
from secs.core.system import System, SystemScheduler

T = TypeVar("T")


class World:
    """The ECS universe.  Owns all state and runs the simulation loop.

    Usage::

        world = World()

        # Register systems
        world.add_system(MovementSystem())
        world.add_system(RenderSystem())

        # Create entities
        player = world.spawn(Position(0, 0), Velocity(1, 0), Health(100, 100))

        # Run one tick
        world.process(dt=1.0)

        # Run many ticks
        for _ in range(100):
            world.process()
    """

    def __init__(self) -> None:
        self.entities = EntityManager()
        self.components = ComponentStore()
        self.events = EventBus()
        self._scheduler = SystemScheduler()
        self._resources: dict[str, Any] = {}
        self._pending_destroy: list[EntityId] = []
        self._tick: int = 0

    # -- Entity lifecycle -------------------------------------------------

    def spawn(self, *components: Any) -> EntityId:
        """Create a new entity and attach the given components.

        Returns the entity ID.  Example::

            entity = world.spawn(
                Position(0, 0),
                Velocity(1, 0),
                Health(current=10, maximum=10),
            )
        """
        entity = self.entities.create()
        for component in components:
            self.components.add(entity, component)
        return entity

    def destroy(self, entity: EntityId) -> None:
        """Mark an entity for destruction at the end of this tick.

        The entity remains alive and queryable until all systems have
        finished processing.  This prevents iterator invalidation —
        see the module docstring for details.
        """
        self._pending_destroy.append(entity)

    def is_alive(self, entity: EntityId) -> bool:
        """Check whether an entity is currently alive."""
        return self.entities.is_alive(entity)

    # -- Component access -------------------------------------------------

    def add_component(self, entity: EntityId, component: Any) -> None:
        """Attach a component to an existing entity."""
        self.components.add(entity, component)

    def get_component(self, entity: EntityId, comp_type: type[T]) -> T | None:
        """Get a component by type from an entity, or None."""
        return self.components.get(entity, comp_type)

    def has_component(self, entity: EntityId, comp_type: type) -> bool:
        """Check if an entity has a component of the given type."""
        return self.components.has(entity, comp_type)

    def remove_component(self, entity: EntityId, comp_type: type) -> None:
        """Remove a component type from an entity."""
        self.components.remove(entity, comp_type)

    # -- Queries ----------------------------------------------------------

    def query(self, query: Query) -> QueryResult:
        """Execute a query and return matching entities with their components.

        This is the primary way systems access data.  Example::

            q = Query(required=[Position, Velocity], excluded=[Dead])
            for row in world.query(q):
                pos = row[Position]
                vel = row[Velocity]
                pos.x += vel.dx
        """
        if not query.required:
            return QueryResult([], {}, query.required)

        # Start with the smallest set (optimization: reduces intersections)
        sets = []
        for comp_type in query.required:
            s = self.components.entities_with(comp_type)
            sets.append(s)

        # Sort by size so we intersect smallest first
        sets.sort(key=len)
        result = set(sets[0])
        for s in sets[1:]:
            result &= s

        # Subtract excluded types
        for comp_type in query.excluded:
            excluded_set = self.components.entities_with(comp_type)
            result -= excluded_set

        # Filter to only alive entities (in case of stale data)
        entity_list = [e for e in result if self.entities.is_alive(e)]

        return QueryResult(entity_list, self.components._tables, query.required)

    # -- Resources --------------------------------------------------------

    def set_resource(self, key: str, resource: Any) -> None:
        """Store a global resource (like the terrain grid)."""
        self._resources[key] = resource

    def get_resource(self, key: str) -> Any:
        """Retrieve a global resource by key.  Raises KeyError if absent."""
        return self._resources[key]

    def has_resource(self, key: str) -> bool:
        """Check if a resource exists."""
        return key in self._resources

    # -- System management ------------------------------------------------

    def add_system(self, system: System) -> None:
        """Register a system.  Systems run in priority order each tick."""
        self._scheduler.add(system)

    def remove_system(self, system_type: type) -> None:
        """Remove all systems of the given type."""
        self._scheduler.remove(system_type)

    # -- Simulation loop --------------------------------------------------

    def process(self, dt: float = 1.0) -> None:
        """Run one tick: execute all systems, then flush deferred destroys.

        This is the heartbeat of the simulation.  Each call:
        1. Runs every system in priority order.
        2. Destroys any entities marked for destruction during the tick.
        3. Clears the event buffer.
        4. Increments the tick counter.
        """
        self._scheduler.process_all(self, dt)
        self._flush_destroyed()
        self.events.clear()
        self._tick += 1

    @property
    def tick(self) -> int:
        """The current tick number (0-based, incremented after each process())."""
        return self._tick

    # -- Internal ---------------------------------------------------------

    def _flush_destroyed(self) -> None:
        """Actually destroy entities that were marked during this tick."""
        for entity in self._pending_destroy:
            if self.entities.is_alive(entity):
                self.components.remove_all(entity)
                self.entities.destroy(entity)
        self._pending_destroy.clear()
