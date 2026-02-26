"""Entity management — the "E" in ECS.

==========================================================================
KEY INSIGHT: An entity is just a number.
==========================================================================

In object-oriented programming, you might create ``class Creature(Animal)``.
In ECS, a creature is entity #42 — just an integer.  What *makes* it a
creature is the components attached to it: Position, Health, Energy, Vision.
The entity itself knows nothing about what it is.

This module manages entity lifecycles: creation, destruction, and ID
recycling.  It uses a **generational index** scheme so that destroyed
entity IDs can be safely reused without stale references accidentally
pointing to the wrong entity.


Why generational IDs?
---------------------
Imagine entity #5 is a goblin.  You store a reference to #5 in a "target"
component.  The goblin dies and is destroyed.  Later, a tree is created and
gets ID #5 (recycled).  Without generations, your "target" component still
says #5 — but now it points to a tree instead of a goblin!

With generations, the goblin was #5-gen0.  When the tree reuses slot 5,
it becomes #5-gen1.  The stale reference #5-gen0 no longer matches, so
``is_alive()`` correctly returns False.

We pack the slot index and generation into a single integer:
    - Lower 20 bits = slot index (supports ~1 million concurrent entities)
    - Upper bits = generation counter

This is the same approach used by production ECS engines like EnTT (C++)
and Bevy (Rust).
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Iterator

# ---------------------------------------------------------------------------
# Type alias — an EntityId is an opaque integer.  Users should never unpack
# it themselves; they just pass it to World methods.
# ---------------------------------------------------------------------------
EntityId = int

# Bit-packing constants
_SLOT_BITS = 20
_SLOT_MASK = (1 << _SLOT_BITS) - 1


def _pack(slot: int, generation: int) -> EntityId:
    """Combine a slot index and generation counter into one integer."""
    return (generation << _SLOT_BITS) | slot


def _unpack(entity_id: EntityId) -> tuple[int, int]:
    """Split an EntityId back into (slot, generation)."""
    return entity_id & _SLOT_MASK, entity_id >> _SLOT_BITS


# ---------------------------------------------------------------------------
# Internal record — one per slot
# ---------------------------------------------------------------------------
@dataclass
class _SlotRecord:
    """Tracks whether a slot is alive and which generation it's on."""
    generation: int = 0
    alive: bool = False


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
class EntityManager:
    """Manages entity lifecycles with generational ID recycling.

    Usage::

        em = EntityManager()
        e1 = em.create()          # e.g. EntityId 0
        e2 = em.create()          # e.g. EntityId 1
        em.destroy(e1)            # e1 is now dead
        e3 = em.create()          # reuses slot 0 but with generation 1
        em.is_alive(e1)           # False — stale reference
        em.is_alive(e3)           # True

    Entities are created with ``create()`` and removed with ``destroy()``.
    Destroyed slots go into a free-list and are reused with a bumped
    generation counter.  This means ``is_alive()`` reliably detects stale
    entity IDs even after the slot has been recycled.
    """

    def __init__(self) -> None:
        self._slots: list[_SlotRecord] = []
        self._free: deque[int] = deque()
        self._alive_count: int = 0

    # -- Creation / destruction -------------------------------------------

    def create(self) -> EntityId:
        """Allocate a new entity and return its ID."""
        if self._free:
            slot = self._free.popleft()
            record = self._slots[slot]
            record.generation += 1
            record.alive = True
        else:
            slot = len(self._slots)
            record = _SlotRecord(generation=0, alive=True)
            self._slots.append(record)
        self._alive_count += 1
        return _pack(slot, record.generation)

    def destroy(self, entity: EntityId) -> None:
        """Mark an entity as dead and recycle its slot.

        If the entity is already dead or the ID is stale, this is a no-op.
        """
        slot, gen = _unpack(entity)
        if slot >= len(self._slots):
            return
        record = self._slots[slot]
        if not record.alive or record.generation != gen:
            return  # Already dead or stale — silently ignore
        record.alive = False
        self._free.append(slot)
        self._alive_count -= 1

    # -- Queries ----------------------------------------------------------

    def is_alive(self, entity: EntityId) -> bool:
        """Check whether an entity ID refers to a currently living entity.

        Returns False for stale IDs whose slot has been recycled with a
        newer generation.
        """
        slot, gen = _unpack(entity)
        if slot >= len(self._slots):
            return False
        record = self._slots[slot]
        return record.alive and record.generation == gen

    def __len__(self) -> int:
        """Return the number of currently alive entities."""
        return self._alive_count

    def __iter__(self) -> Iterator[EntityId]:
        """Iterate over all currently alive entity IDs."""
        for slot, record in enumerate(self._slots):
            if record.alive:
                yield _pack(slot, record.generation)

    def __contains__(self, entity: EntityId) -> bool:
        """Support ``entity in manager`` syntax."""
        return self.is_alive(entity)
