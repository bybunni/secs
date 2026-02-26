"""ECS core framework.

This package contains the fundamental building blocks of an Entity Component
System.  Read the modules in this order to learn ECS from the ground up:

1. entity.py    — Entities are just IDs
2. component.py — Components are just data
3. query.py     — Queries find entities by their component shape
4. event.py     — Events decouple systems from each other
5. system.py    — Systems contain all the behavior
6. prefab.py    — Prefabs are entity templates
7. world.py     — The World ties everything together
"""

from secs.core.entity import EntityId, EntityManager
from secs.core.component import ComponentStore
from secs.core.query import Query, QueryResult, QueryRow
from secs.core.event import Event, EventBus
from secs.core.system import System, SystemScheduler
from secs.core.prefab import Prefab
from secs.core.world import World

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
