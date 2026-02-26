"""Tests for ComponentStore — sparse component storage."""

from dataclasses import dataclass
from secs.core.component import ComponentStore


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


class TestAddAndGet:
    def test_add_and_get(self):
        store = ComponentStore()
        store.add(1, Position(3, 7))
        pos = store.get(1, Position)
        assert pos is not None
        assert pos.x == 3 and pos.y == 7

    def test_get_missing_returns_none(self):
        store = ComponentStore()
        assert store.get(1, Position) is None

    def test_get_wrong_type_returns_none(self):
        store = ComponentStore()
        store.add(1, Position(3, 7))
        assert store.get(1, Velocity) is None

    def test_add_replaces_existing(self):
        store = ComponentStore()
        store.add(1, Position(0, 0))
        store.add(1, Position(5, 5))
        pos = store.get(1, Position)
        assert pos.x == 5 and pos.y == 5

    def test_multiple_components_same_entity(self):
        store = ComponentStore()
        store.add(1, Position(1, 2))
        store.add(1, Health(10, 10))
        assert store.get(1, Position).x == 1
        assert store.get(1, Health).current == 10

    def test_same_type_different_entities(self):
        store = ComponentStore()
        store.add(1, Position(1, 1))
        store.add(2, Position(2, 2))
        assert store.get(1, Position).x == 1
        assert store.get(2, Position).x == 2


class TestHas:
    def test_has_true(self):
        store = ComponentStore()
        store.add(1, Position(0, 0))
        assert store.has(1, Position) is True

    def test_has_false(self):
        store = ComponentStore()
        assert store.has(1, Position) is False


class TestRemove:
    def test_remove(self):
        store = ComponentStore()
        store.add(1, Position(0, 0))
        store.remove(1, Position)
        assert store.has(1, Position) is False

    def test_remove_missing_is_noop(self):
        store = ComponentStore()
        store.remove(1, Position)  # Doesn't crash

    def test_remove_all(self):
        store = ComponentStore()
        store.add(1, Position(0, 0))
        store.add(1, Health(10, 10))
        store.add(1, Velocity(1, 0))
        store.remove_all(1)
        assert store.has(1, Position) is False
        assert store.has(1, Health) is False
        assert store.has(1, Velocity) is False


class TestBulkOperations:
    def test_get_all_of_type(self):
        store = ComponentStore()
        store.add(1, Position(1, 1))
        store.add(2, Position(2, 2))
        store.add(3, Health(10, 10))
        results = dict(store.get_all_of_type(Position))
        assert len(results) == 2
        assert results[1].x == 1
        assert results[2].x == 2

    def test_entities_with(self):
        store = ComponentStore()
        store.add(1, Position(0, 0))
        store.add(2, Position(0, 0))
        store.add(3, Health(10, 10))
        assert store.entities_with(Position) == {1, 2}
        assert store.entities_with(Health) == {3}
        assert store.entities_with(Velocity) == set()

    def test_get_entity_components(self):
        store = ComponentStore()
        store.add(1, Position(3, 7))
        store.add(1, Health(5, 10))
        comps = store.get_entity_components(1)
        assert Position in comps
        assert Health in comps
        assert len(comps) == 2
