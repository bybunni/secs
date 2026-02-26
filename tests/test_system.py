"""Tests for System and SystemScheduler."""

from dataclasses import dataclass
from secs.core.system import System, SystemScheduler
from secs.core.world import World
from secs.core.query import Query


@dataclass
class Position:
    x: int = 0
    y: int = 0


@dataclass
class Velocity:
    dx: int = 0
    dy: int = 0


class MovementSystem(System):
    priority = 10

    def process(self, world: World, dt: float) -> None:
        for row in world.query(Query(required=[Position, Velocity])):
            pos = row[Position]
            vel = row[Velocity]
            pos.x += vel.dx
            pos.y += vel.dy


class GravitySystem(System):
    priority = 5  # Runs before movement

    def process(self, world: World, dt: float) -> None:
        for row in world.query(Query(required=[Velocity])):
            vel = row[Velocity]
            vel.dy -= 1


class TestSystemPriority:
    def test_systems_run_in_priority_order(self):
        scheduler = SystemScheduler()
        order = []

        class First(System):
            priority = 1
            def process(self, world, dt):
                order.append("first")

        class Second(System):
            priority = 2
            def process(self, world, dt):
                order.append("second")

        class Third(System):
            priority = 3
            def process(self, world, dt):
                order.append("third")

        # Add in reverse order — should still run in priority order
        scheduler.add(Third())
        scheduler.add(First())
        scheduler.add(Second())

        world = World()
        scheduler.process_all(world, 1.0)
        assert order == ["first", "second", "third"]

    def test_equal_priority_preserves_insertion_order(self):
        scheduler = SystemScheduler()
        order = []

        class A(System):
            priority = 0
            def process(self, world, dt):
                order.append("A")

        class B(System):
            priority = 0
            def process(self, world, dt):
                order.append("B")

        scheduler.add(A())
        scheduler.add(B())
        world = World()
        scheduler.process_all(world, 1.0)
        assert order == ["A", "B"]


class TestSystemRemoval:
    def test_remove_system(self):
        scheduler = SystemScheduler()
        scheduler.add(MovementSystem())
        scheduler.add(GravitySystem())
        scheduler.remove(GravitySystem)
        assert len(scheduler.systems) == 1
        assert isinstance(scheduler.systems[0], MovementSystem)


class TestSystemIntegration:
    def test_movement_system_moves_entities(self):
        world = World()
        world.add_system(MovementSystem())
        e = world.spawn(Position(0, 0), Velocity(3, 2))
        world.process()
        pos = world.get_component(e, Position)
        assert pos.x == 3
        assert pos.y == 2

    def test_gravity_then_movement(self):
        world = World()
        world.add_system(GravitySystem())   # priority 5
        world.add_system(MovementSystem())  # priority 10
        e = world.spawn(Position(0, 0), Velocity(1, 0))
        world.process()
        # Gravity runs first: vel.dy becomes -1
        # Then movement: pos += vel → (1, -1)
        pos = world.get_component(e, Position)
        assert pos.x == 1
        assert pos.y == -1
