"""Tests for World — the ECS orchestrator."""

from dataclasses import dataclass
from secs.core.world import World
from secs.core.query import Query
from secs.core.system import System
from secs.core.event import Event


@dataclass
class Position:
    x: int = 0
    y: int = 0


@dataclass
class Velocity:
    dx: int = 0
    dy: int = 0


@dataclass
class Health:
    current: int = 10
    maximum: int = 10


@dataclass
class Dead:
    cause: str = ""


@dataclass
class DeathEvent(Event):
    entity: int = 0


class TestSpawnAndDestroy:
    def test_spawn_returns_alive_entity(self):
        world = World()
        e = world.spawn(Position(0, 0))
        assert world.is_alive(e)

    def test_spawn_attaches_components(self):
        world = World()
        e = world.spawn(Position(3, 7), Health(10, 10))
        assert world.get_component(e, Position).x == 3
        assert world.get_component(e, Health).current == 10

    def test_destroy_is_deferred(self):
        world = World()
        e = world.spawn(Position(0, 0))
        world.destroy(e)
        # Entity is still alive within this tick!
        assert world.is_alive(e)

    def test_destroy_takes_effect_after_process(self):
        world = World()
        e = world.spawn(Position(0, 0))
        world.destroy(e)
        world.process()
        assert not world.is_alive(e)

    def test_destroyed_entity_components_cleaned_up(self):
        world = World()
        e = world.spawn(Position(0, 0), Health(10, 10))
        world.destroy(e)
        world.process()
        assert world.get_component(e, Position) is None


class TestComponentAccess:
    def test_add_component_after_spawn(self):
        world = World()
        e = world.spawn()
        world.add_component(e, Position(1, 1))
        assert world.has_component(e, Position)

    def test_remove_component(self):
        world = World()
        e = world.spawn(Position(0, 0), Health(10, 10))
        world.remove_component(e, Health)
        assert not world.has_component(e, Health)
        assert world.has_component(e, Position)


class TestResources:
    def test_set_and_get_resource(self):
        world = World()
        world.set_resource("grid", {"width": 40, "height": 25})
        grid = world.get_resource("grid")
        assert grid["width"] == 40

    def test_has_resource(self):
        world = World()
        assert not world.has_resource("grid")
        world.set_resource("grid", {})
        assert world.has_resource("grid")

    def test_missing_resource_raises(self):
        world = World()
        try:
            world.get_resource("nonexistent")
            assert False, "Should have raised KeyError"
        except KeyError:
            pass


class TestTickCounter:
    def test_tick_starts_at_zero(self):
        world = World()
        assert world.tick == 0

    def test_tick_increments(self):
        world = World()
        world.process()
        assert world.tick == 1
        world.process()
        assert world.tick == 2


class TestDeferredDestruction:
    def test_system_can_destroy_during_iteration(self):
        """Systems can mark entities for destruction while iterating."""

        class KillLowHealth(System):
            priority = 0
            def process(self, world, dt):
                for row in world.query(Query(required=[Health], excluded=[Dead])):
                    if row[Health].current <= 0:
                        world.destroy(row.entity)

        world = World()
        world.add_system(KillLowHealth())
        e1 = world.spawn(Health(0, 10))   # Should be destroyed
        e2 = world.spawn(Health(5, 10))   # Should survive
        world.process()
        assert not world.is_alive(e1)
        assert world.is_alive(e2)

    def test_destroyed_entities_not_in_next_query(self):
        world = World()
        e1 = world.spawn(Position(0, 0))
        e2 = world.spawn(Position(1, 1))
        world.destroy(e1)
        world.process()
        result = world.query(Query(required=[Position]))
        ids = [row.entity for row in result]
        assert e1 not in ids
        assert e2 in ids


class TestEventClearingPerTick:
    def test_events_cleared_after_process(self):
        world = World()
        world.events.emit(DeathEvent(entity=1))
        world.process()
        # Events should be cleared after the tick
        assert world.events.drain(DeathEvent) == []
