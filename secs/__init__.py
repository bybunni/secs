"""Simple Entity Component System (secs).

A full-featured ECS framework and grid world simulation in pure Python,
designed to teach you ECS by building one from scratch.

    >>> from secs import World, System, Query, Prefab
    >>> world = World()
    >>> entity = world.spawn(Position(0, 0), Velocity(1, 0))
    >>> world.process()

See secs.core for the ECS framework, secs.sim for the grid world simulation.
"""

from secs.core import (
    ComponentStore,
    EntityId,
    EntityManager,
    Event,
    EventBus,
    Prefab,
    Query,
    QueryResult,
    QueryRow,
    System,
    SystemScheduler,
    World,
)

__all__ = [
    "EntityId",
    "EntityManager",
    "ComponentStore",
    "Query",
    "QueryResult",
    "QueryRow",
    "Event",
    "EventBus",
    "System",
    "SystemScheduler",
    "Prefab",
    "World",
]
