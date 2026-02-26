"""Prefabs — entity templates for composition over inheritance.

==========================================================================
KEY INSIGHT: Entity "types" are just component bundles, not classes.
==========================================================================

In OOP you might define ``class Herbivore(Creature)``.  In ECS, a
herbivore is just an entity with a specific combination of components:
Position + Health + Energy + Vision + Diet(HERBIVORE) + ...

A ``Prefab`` bundles those components into a reusable template so you
can spawn herbivores consistently without manually attaching 12
components every time::

    HERBIVORE = Prefab("Herbivore",
        lambda: Position(0, 0),
        lambda: Health(current=20, maximum=20),
        lambda: Energy(current=100, maximum=100, metabolism=1.5),
        lambda: Diet(type=DietType.HERBIVORE),
        ...
    )

    # Spawn one at a specific position:
    entity = HERBIVORE.spawn(world, Position=Position(5, 3))

**Why factories (lambdas) instead of instances?**

Each spawned entity needs its *own* component instances.  If we stored
a single ``Health(20, 20)`` object, every entity would share it — changing
one creature's health would change them all!  Factories create fresh
instances each time.

The ``overrides`` parameter lets you customize specific components at
spawn time (most commonly Position) while keeping defaults for everything
else.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Callable, TYPE_CHECKING

if TYPE_CHECKING:
    from secs.core.world import World
    from secs.core.entity import EntityId


class Prefab:
    """A reusable template for spawning entities with preset components.

    Parameters
    ----------
    name : str
        Human-readable name for debugging (e.g., "Herbivore").
    *component_factories : callables that return component instances
        Each factory is called with no arguments to produce a fresh
        component.  Use lambdas: ``lambda: Position(0, 0)``

    Usage::

        PLANT = Prefab("Plant",
            lambda: Position(0, 0),
            lambda: FoodValue(energy=25.0),
            lambda: Appearance(char="*", color="yellow"),
        )

        entity = PLANT.spawn(world, Position=Position(10, 5))
    """

    def __init__(self, name: str, *component_factories: Callable[[], Any]) -> None:
        self.name = name
        self._factories = list(component_factories)

    def spawn(self, world: World, **overrides: Any) -> EntityId:
        """Create an entity from this template.

        Parameters
        ----------
        world : World
            The ECS world to create the entity in.
        **overrides : component instances keyed by component type name
            Replace default components.  The key should be the component
            class name (e.g., ``Position=Position(5, 3)``).

        Returns
        -------
        EntityId
            The newly created entity.
        """
        # Build override lookup: class name -> instance
        override_by_name = {type(v).__name__: v for v in overrides.values()} \
            if overrides else {}

        # Also support passing component type names as keys
        for key, value in overrides.items():
            if isinstance(key, str):
                override_by_name[key] = value

        # Create entity and attach components
        components = []
        for factory in self._factories:
            component = factory()
            comp_name = type(component).__name__
            if comp_name in override_by_name:
                component = override_by_name.pop(comp_name)
            components.append(component)

        # Any remaining overrides are additional components
        components.extend(override_by_name.values())

        return world.spawn(*components)

    def __repr__(self) -> str:
        return f"Prefab({self.name!r}, {len(self._factories)} components)"
