"""Queries — finding entities by their component shape.

==========================================================================
KEY INSIGHT: Systems don't search for entities by name or type.  They ask
"give me every entity that has Position AND Velocity" and operate on those.
==========================================================================

A query is like a SQL SELECT statement::

    -- SQL analogy:
    SELECT entity_id, position, velocity
    FROM components
    WHERE entity HAS Position AND entity HAS Velocity

    -- ECS equivalent:
    for row in world.query(Query(required=[Position, Velocity])):
        pos = row[Position]
        vel = row[Velocity]
        pos.x += vel.dx

This is the heart of ECS data flow.  Systems declare what data they need
through queries, and the world provides matching entities.

The ``excluded`` parameter works like ``WHERE NOT``::

    # "All living entities with health" — skip anything marked Dead
    Query(required=[Health], excluded=[Dead])

This is why ECS enables composition: a "movable" entity isn't a class —
it's *any* entity that happens to have Position + Velocity.  A "mortal"
entity is any entity with Health.  A "visible mortal" is any entity with
Health + Position + Appearance.  No inheritance hierarchy needed.


How queries work internally
---------------------------
1. For each required component type, get the set of entity IDs that have it.
2. Intersect all those sets.  The result is entities that have ALL required.
3. For each excluded type, subtract entities that have it.
4. For each surviving entity, bundle its requested components into a QueryRow.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterator

from secs.core.entity import EntityId


@dataclass(frozen=True)
class Query:
    """Declares what components a system needs access to.

    Parameters
    ----------
    required : component types the entity MUST have (all of them)
    excluded : component types the entity must NOT have (any of them)

    Examples::

        Query(required=[Position, Velocity])
        Query(required=[Health], excluded=[Dead])
    """

    required: tuple[type, ...]
    excluded: tuple[type, ...] = ()

    def __init__(self, required: list[type] | tuple[type, ...],
                 excluded: list[type] | tuple[type, ...] = ()) -> None:
        # Accept lists for convenience, store as tuples for immutability
        object.__setattr__(self, "required", tuple(required))
        object.__setattr__(self, "excluded", tuple(excluded))


class QueryRow:
    """A single entity matched by a query, with easy component access.

    Use bracket syntax to get components::

        row = ...  # from a query result
        pos = row[Position]
        vel = row[Velocity]

    This is ergonomic: you don't need to call ``world.get_component()``
    repeatedly inside a system's inner loop.
    """

    __slots__ = ("entity", "_components")

    def __init__(self, entity: EntityId, components: dict[type, Any]) -> None:
        self.entity: EntityId = entity
        self._components: dict[type, Any] = components

    def __getitem__(self, comp_type: type) -> Any:
        """Get a component by type.  Raises KeyError if not present."""
        return self._components[comp_type]

    def __contains__(self, comp_type: type) -> bool:
        return comp_type in self._components

    def __repr__(self) -> str:
        types = ", ".join(t.__name__ for t in self._components)
        return f"QueryRow(entity={self.entity}, [{types}])"


class QueryResult:
    """Iterable result of executing a query against a world.

    Supports iteration and length::

        results = world.query(Query(required=[Position, Velocity]))
        for row in results:
            pos = row[Position]
            ...
        print(f"Found {len(results)} movable entities")

    QueryResult is lazy-ish: it computes the matching entity set up front
    (via set intersection) but builds QueryRow objects on demand during
    iteration.
    """

    def __init__(self, entities: list[EntityId],
                 components: dict[type, dict[EntityId, Any]],
                 required: tuple[type, ...]) -> None:
        self._entities = entities
        self._components = components
        self._required = required

    def __iter__(self) -> Iterator[QueryRow]:
        for entity in self._entities:
            row_components = {}
            for comp_type in self._required:
                table = self._components.get(comp_type)
                if table is not None and entity in table:
                    row_components[comp_type] = table[entity]
            yield QueryRow(entity, row_components)

    def __len__(self) -> int:
        return len(self._entities)

    def __bool__(self) -> bool:
        return len(self._entities) > 0

    @property
    def entities(self) -> list[EntityId]:
        """The raw list of matching entity IDs."""
        return self._entities
