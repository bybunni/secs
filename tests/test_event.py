"""Tests for EventBus — publish-subscribe and drain."""

from dataclasses import dataclass
from secs.core.event import Event, EventBus


@dataclass
class DamageEvent(Event):
    entity: int = 0
    amount: int = 0


@dataclass
class DeathEvent(Event):
    entity: int = 0
    cause: str = ""


class TestSubscribeAndEmit:
    def test_subscriber_receives_event(self):
        bus = EventBus()
        received = []
        bus.subscribe(DamageEvent, lambda e: received.append(e))
        bus.emit(DamageEvent(entity=1, amount=5))
        assert len(received) == 1
        assert received[0].amount == 5

    def test_multiple_subscribers(self):
        bus = EventBus()
        log1, log2 = [], []
        bus.subscribe(DamageEvent, lambda e: log1.append(e))
        bus.subscribe(DamageEvent, lambda e: log2.append(e))
        bus.emit(DamageEvent(entity=1, amount=3))
        assert len(log1) == 1
        assert len(log2) == 1

    def test_subscriber_only_receives_matching_type(self):
        bus = EventBus()
        damage_log = []
        bus.subscribe(DamageEvent, lambda e: damage_log.append(e))
        bus.emit(DeathEvent(entity=1, cause="combat"))
        assert len(damage_log) == 0


class TestDrain:
    def test_drain_returns_buffered_events(self):
        bus = EventBus()
        bus.emit(DamageEvent(entity=1, amount=5))
        bus.emit(DamageEvent(entity=2, amount=3))
        events = bus.drain(DamageEvent)
        assert len(events) == 2

    def test_drain_clears_buffer(self):
        bus = EventBus()
        bus.emit(DamageEvent(entity=1, amount=5))
        bus.drain(DamageEvent)
        assert bus.drain(DamageEvent) == []

    def test_drain_only_returns_matching_type(self):
        bus = EventBus()
        bus.emit(DamageEvent(entity=1, amount=5))
        bus.emit(DeathEvent(entity=2, cause="old_age"))
        damage_events = bus.drain(DamageEvent)
        assert len(damage_events) == 1
        death_events = bus.drain(DeathEvent)
        assert len(death_events) == 1


class TestClear:
    def test_clear_removes_all_buffered_events(self):
        bus = EventBus()
        bus.emit(DamageEvent(entity=1, amount=5))
        bus.emit(DeathEvent(entity=2, cause="old_age"))
        bus.clear()
        assert bus.drain(DamageEvent) == []
        assert bus.drain(DeathEvent) == []

    def test_clear_preserves_subscribers(self):
        bus = EventBus()
        received = []
        bus.subscribe(DamageEvent, lambda e: received.append(e))
        bus.clear()
        bus.emit(DamageEvent(entity=1, amount=5))
        assert len(received) == 1  # Subscriber still works
