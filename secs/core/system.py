"""Systems and scheduling — the "S" in ECS.

==========================================================================
KEY INSIGHT: Behavior lives in systems, not in entities or components.
==========================================================================

In OOP, each object updates itself: ``creature.update()``.  In ECS, ONE
system updates ALL creatures.  The ``MovementSystem`` moves every entity
that has Position + Velocity.  The ``CombatSystem`` resolves fights for
every pair of combatants.  This is a fundamentally different way of
thinking about game logic:

- **OOP**: each object is responsible for its own behavior.
- **ECS**: each system is responsible for one *kind* of behavior across
  ALL objects.

This has profound benefits:

1. **Adding new behavior = adding a new system.**  Want weather effects?
   Write a ``WeatherSystem``.  Existing systems don't change at all.

2. **Removing behavior = removing a system.**  Disable combat by
   removing ``CombatSystem``.  Nothing breaks — creatures just stop
   fighting.

3. **Systems are independent.**  The ``MovementSystem`` doesn't know
   the ``CombatSystem`` exists.  They communicate through components
   (shared data) and events (messages), never through direct calls.

Systems are classes with a ``process()`` method.  We use classes (not
plain functions) so that:

- Each system can declare a ``priority`` for execution ordering.
- Systems can subscribe to events in their ``__init__``.
- The class name is useful for debugging and logging.


System ordering
---------------
Systems run every tick in **priority order** (lowest number first).
This ordering matters: ``PerceptionSystem`` must run before
``DecisionSystem`` (so creatures can see before they decide), and
``DecisionSystem`` must run before ``MovementSystem`` (so decisions
become movement).

The ``SystemScheduler`` manages this ordering automatically.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from secs.core.world import World


class System(ABC):
    """Base class for all systems.

    Subclass and implement ``process()``::

        class MovementSystem(System):
            priority = 40  # runs after decisions (30), before combat (50)

            def process(self, world: World, dt: float) -> None:
                query = Query(required=[Position, Velocity])
                for row in world.query(query):
                    pos = row[Position]
                    vel = row[Velocity]
                    pos.x += vel.dx
                    pos.y += vel.dy

    Attributes
    ----------
    priority : int
        Lower values run first.  Systems with equal priority run in the
        order they were registered.  Convention:

        - 0-20: lifecycle (aging, energy)
        - 20-40: perception and decisions
        - 40-60: actions (movement, combat)
        - 60-80: consequences (feeding, reproduction)
        - 80-100: cleanup (decay)
        - 100+: output (stats, rendering)
    """

    priority: int = 0

    @abstractmethod
    def process(self, world: World, dt: float) -> None:
        """Run this system for one tick.

        Parameters
        ----------
        world : World
            The ECS world — use it to query entities, get/set components,
            emit events, and access resources.
        dt : float
            Time delta for this tick (usually 1.0 for turn-based sims).
        """
        ...


class SystemScheduler:
    """Manages system execution order.

    Systems are sorted by priority (lowest first).  Systems with equal
    priority run in the order they were added.  The scheduler is owned
    by the ``World`` and called once per tick.
    """

    def __init__(self) -> None:
        self._systems: list[System] = []

    def add(self, system: System) -> None:
        """Register a system and re-sort by priority."""
        self._systems.append(system)
        # Stable sort: equal-priority systems keep insertion order
        self._systems.sort(key=lambda s: s.priority)

    def remove(self, system_type: type) -> None:
        """Remove all systems of the given type."""
        self._systems = [s for s in self._systems if type(s) is not system_type]

    def process_all(self, world: World, dt: float) -> None:
        """Run every system in priority order."""
        for system in self._systems:
            system.process(world, dt)

    @property
    def systems(self) -> list[System]:
        """The current system list, in execution order."""
        return list(self._systems)
