"""Component storage — the "C" in ECS.

==========================================================================
KEY INSIGHT: Components are just data.  No methods, no logic.
==========================================================================

In OOP, a ``Creature`` class might have a ``take_damage(amount)`` method.
In ECS, the ``Health`` component is a plain dataclass with ``current`` and
``maximum`` fields — nothing else.  The ``CombatSystem`` is responsible for
modifying those fields.  This separation of data and behavior is
uncomfortable at first, but it's the core insight that makes ECS work:

- Data (components) can be freely composed.  Any entity can have any
  combination of components.
- Behavior (systems) can be freely added or removed without touching
  existing code.

Components should be defined as ``@dataclass`` classes::

    from dataclasses import dataclass

    @dataclass
    class Position:
        x: int = 0
        y: int = 0

    @dataclass
    class Velocity:
        dx: int = 0
        dy: int = 0

There is no ``Component`` base class to inherit from — any object works.
We identify component *types* by their Python class (``type(component)``).


How storage works
-----------------
Internally, ``ComponentStore`` uses a **dictionary of dictionaries**::

    {
        Position: {entity_0: Position(3, 7), entity_1: Position(0, 0)},
        Velocity: {entity_0: Velocity(1, 0)},
        Health:   {entity_1: Health(10, 10)},
    }

Think of it as a sparse table: rows are entities, columns are component
types, and most cells are empty.

**Why dictionaries instead of dense arrays?**
Production ECS engines (EnTT, Bevy, Flecs) use archetype tables or sparse
sets for cache-friendly iteration.  We use plain dicts because:

1. The data model is obvious when you inspect it in a debugger.
2. Add/remove is O(1) with no bookkeeping.
3. Python dict iteration is already quite fast for our scale.

The API would be identical with a fancier storage backend — that's the
beauty of encapsulation.
"""

from __future__ import annotations

from typing import Any, Iterator, TypeVar

from secs.core.entity import EntityId

T = TypeVar("T")


class ComponentStore:
    """Stores all component instances, indexed by component type and entity.

    Usage::

        store = ComponentStore()
        store.add(entity, Position(3, 7))
        store.add(entity, Health(10, 10))

        pos = store.get(entity, Position)   # Position(3, 7)
        store.has(entity, Velocity)         # False

        # Iterate all entities that have a Position:
        for eid, pos in store.get_all_of_type(Position):
            ...
    """

    def __init__(self) -> None:
        # type -> {entity_id -> component_instance}
        self._tables: dict[type, dict[EntityId, Any]] = {}

    # -- Single-entity operations -----------------------------------------

    def add(self, entity: EntityId, component: object) -> None:
        """Attach a component to an entity.

        If the entity already has a component of this type, it is replaced.
        """
        comp_type = type(component)
        table = self._tables.get(comp_type)
        if table is None:
            table = {}
            self._tables[comp_type] = table
        table[entity] = component

    def get(self, entity: EntityId, comp_type: type[T]) -> T | None:
        """Get an entity's component of the given type, or None."""
        table = self._tables.get(comp_type)
        if table is None:
            return None
        return table.get(entity)

    def has(self, entity: EntityId, comp_type: type) -> bool:
        """Check whether an entity has a component of the given type."""
        table = self._tables.get(comp_type)
        return table is not None and entity in table

    def remove(self, entity: EntityId, comp_type: type) -> None:
        """Remove a component type from an entity.  No-op if absent."""
        table = self._tables.get(comp_type)
        if table is not None:
            table.pop(entity, None)

    def remove_all(self, entity: EntityId) -> None:
        """Remove every component attached to an entity.

        Called during entity destruction to clean up all associated data.
        """
        for table in self._tables.values():
            table.pop(entity, None)

    # -- Bulk operations --------------------------------------------------

    def get_all_of_type(self, comp_type: type[T]) -> Iterator[tuple[EntityId, T]]:
        """Yield ``(entity_id, component)`` for every entity that has this type."""
        table = self._tables.get(comp_type)
        if table is not None:
            yield from table.items()

    def entities_with(self, comp_type: type) -> set[EntityId]:
        """Return the set of entity IDs that have the given component type.

        This is the building block for queries: to find entities with
        components A AND B, you intersect ``entities_with(A)`` and
        ``entities_with(B)``.
        """
        table = self._tables.get(comp_type)
        if table is None:
            return set()
        return set(table.keys())

    def get_entity_components(self, entity: EntityId) -> dict[type, Any]:
        """Return all components attached to an entity as a {type: instance} dict."""
        result: dict[type, Any] = {}
        for comp_type, table in self._tables.items():
            if entity in table:
                result[comp_type] = table[entity]
        return result
