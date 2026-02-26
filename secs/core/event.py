"""Event bus — decoupled communication between systems.

==========================================================================
KEY INSIGHT: Systems don't call each other.  They communicate through events.
==========================================================================

Without events, imagine the CombatSystem needs to tell the StatsSystem
that a creature died.  CombatSystem would have to import StatsSystem and
call it directly — creating a hard dependency.  If you later add a
SoundSystem that plays a death sound, you'd have to modify CombatSystem
again.

With events, CombatSystem publishes an ``EntityDied`` event and has no
idea who (if anyone) is listening.  StatsSystem subscribes to
``EntityDied`` independently.  SoundSystem can subscribe too — without
touching CombatSystem at all.

This is the **publish-subscribe** pattern, and it's essential for keeping
systems composable.  You can add or remove systems without breaking others.


Two consumption modes
---------------------
The event bus supports two ways to consume events:

1. **Push (subscribe):** Register a callback.  It's called immediately
   when the event is emitted.  Good for side-effects like logging::

       def on_death(event: EntityDied):
           print(f"Entity {event.entity} died!")

       bus.subscribe(EntityDied, on_death)

2. **Pull (drain):** Events accumulate in a per-type queue.  A system
   calls ``drain()`` to consume all pending events of a type.  Good for
   batch processing::

       for event in bus.drain(EntityDied):
           death_count += 1

Both modes can be used simultaneously for the same event type.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Callable


@dataclass
class Event:
    """Base class for all events.

    Events are pure data, just like components.  Subclass with your
    event-specific fields::

        @dataclass
        class EntityDied(Event):
            entity: int
            cause: str

    There's no behavior on events — they're just messages.
    """
    pass


class EventBus:
    """Publish-subscribe event bus for inter-system communication.

    Usage::

        bus = EventBus()

        # Push mode: subscribe a callback
        bus.subscribe(EntityDied, lambda e: print(f"Died: {e.entity}"))

        # Emit an event — calls subscribers AND buffers for drain
        bus.emit(EntityDied(entity=42, cause="starvation"))

        # Pull mode: drain all buffered events of a type
        for event in bus.drain(EntityDied):
            process(event)
    """

    def __init__(self) -> None:
        # type -> list of callback functions
        self._subscribers: dict[type, list[Callable[[Any], None]]] = defaultdict(list)
        # type -> list of buffered event instances
        self._queues: dict[type, list[Any]] = defaultdict(list)

    def subscribe(self, event_type: type, handler: Callable[[Any], None]) -> None:
        """Register a callback for events of the given type.

        The handler is called synchronously each time an event of this
        type is emitted.  Multiple handlers can subscribe to the same type.
        """
        self._subscribers[event_type].append(handler)

    def emit(self, event: Event) -> None:
        """Emit an event: buffer it AND call any registered subscribers.

        The event is added to the internal queue (for ``drain()``) and
        all subscribers for this event type are called immediately.
        """
        event_type = type(event)
        self._queues[event_type].append(event)
        for handler in self._subscribers.get(event_type, ()):
            handler(event)

    def drain(self, event_type: type) -> list[Any]:
        """Consume and return all buffered events of the given type.

        After draining, the buffer for this type is cleared.  This is
        the "pull" consumption mode — useful when a system wants to
        process all events of a type in one batch at the start of its tick.
        """
        events = self._queues.pop(event_type, [])
        return events

    def clear(self) -> None:
        """Clear all buffered events.

        Called at the end of each tick to prevent events from accumulating
        indefinitely.  Subscribers are NOT removed — only the queues.
        """
        self._queues.clear()
