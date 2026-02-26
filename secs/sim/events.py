"""Simulation events — messages emitted by systems.

Events are how systems communicate without coupling.  The CombatSystem
emits ``EntityDied`` — it doesn't know or care that StatsSystem is
listening.  You could remove StatsSystem entirely and CombatSystem
would keep working.

Each event is a @dataclass (pure data, like components).
"""

from __future__ import annotations

from dataclasses import dataclass
from secs.core.event import Event


@dataclass
class EntityDied(Event):
    """Emitted when an entity dies for any reason."""
    entity: int = 0
    cause: str = ""  # "starvation", "old_age", "combat"


@dataclass
class EntityBorn(Event):
    """Emitted when a new creature is spawned via reproduction."""
    parent: int = 0
    child: int = 0


@dataclass
class CombatOccurred(Event):
    """Emitted when two entities fight."""
    attacker: int = 0
    defender: int = 0
    winner: int = 0


@dataclass
class EntityFed(Event):
    """Emitted when an entity consumes food."""
    eater: int = 0
    food: int = 0
    energy_gained: float = 0.0
