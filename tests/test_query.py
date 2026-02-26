"""Tests for Query, QueryResult, and QueryRow."""

from dataclasses import dataclass
from secs.core.entity import EntityManager
from secs.core.component import ComponentStore
from secs.core.query import Query, QueryResult, QueryRow
from secs.core.world import World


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


class TestQuery:
    def test_query_accepts_list(self):
        q = Query(required=[Position, Velocity])
        assert q.required == (Position, Velocity)

    def test_query_accepts_tuple(self):
        q = Query(required=(Position,), excluded=(Dead,))
        assert q.excluded == (Dead,)

    def test_query_is_frozen(self):
        q = Query(required=[Position])
        try:
            q.required = (Velocity,)
            assert False, "Should have raised"
        except AttributeError:
            pass


class TestQueryExecution:
    def test_basic_query(self):
        world = World()
        e1 = world.spawn(Position(1, 1), Velocity(1, 0))
        e2 = world.spawn(Position(2, 2))  # No velocity
        e3 = world.spawn(Position(3, 3), Velocity(0, 1))

        result = world.query(Query(required=[Position, Velocity]))
        ids = [row.entity for row in result]
        assert e1 in ids
        assert e2 not in ids
        assert e3 in ids

    def test_excluded_components(self):
        world = World()
        e1 = world.spawn(Health(10, 10))
        e2 = world.spawn(Health(5, 10), Dead("combat"))

        result = world.query(Query(required=[Health], excluded=[Dead]))
        ids = [row.entity for row in result]
        assert e1 in ids
        assert e2 not in ids

    def test_query_len(self):
        world = World()
        world.spawn(Position(0, 0))
        world.spawn(Position(1, 1))
        world.spawn(Velocity(1, 0))  # No position

        result = world.query(Query(required=[Position]))
        assert len(result) == 2

    def test_empty_query(self):
        world = World()
        result = world.query(Query(required=[Position]))
        assert len(result) == 0

    def test_query_with_no_required(self):
        world = World()
        world.spawn(Position(0, 0))
        result = world.query(Query(required=[]))
        assert len(result) == 0


class TestQueryRow:
    def test_bracket_access(self):
        world = World()
        e = world.spawn(Position(3, 7), Velocity(1, 0))
        result = world.query(Query(required=[Position, Velocity]))
        for row in result:
            assert row[Position].x == 3
            assert row[Velocity].dx == 1

    def test_contains(self):
        world = World()
        e = world.spawn(Position(0, 0), Velocity(1, 0))
        result = world.query(Query(required=[Position, Velocity]))
        for row in result:
            assert Position in row
            assert Velocity in row
            assert Health not in row

    def test_mutating_components_through_row(self):
        """Components accessed via QueryRow are mutable references."""
        world = World()
        e = world.spawn(Position(0, 0), Velocity(1, 0))
        for row in world.query(Query(required=[Position, Velocity])):
            pos = row[Position]
            vel = row[Velocity]
            pos.x += vel.dx
            pos.y += vel.dy
        # Verify the mutation persisted
        assert world.get_component(e, Position).x == 1
