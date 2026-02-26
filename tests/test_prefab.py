"""Tests for Prefab — entity templates."""

from dataclasses import dataclass
from secs.core.prefab import Prefab
from secs.core.world import World


@dataclass
class Position:
    x: int = 0
    y: int = 0


@dataclass
class Health:
    current: int = 10
    maximum: int = 10


@dataclass
class Appearance:
    char: str = "?"
    color: str = "white"


class TestPrefab:
    def test_spawn_creates_entity_with_components(self):
        world = World()
        creature = Prefab("Creature",
            lambda: Position(0, 0),
            lambda: Health(10, 10),
            lambda: Appearance(char="C", color="blue"),
        )
        entity = creature.spawn(world)
        assert world.has_component(entity, Position)
        assert world.has_component(entity, Health)
        assert world.has_component(entity, Appearance)

    def test_spawn_with_override(self):
        world = World()
        creature = Prefab("Creature",
            lambda: Position(0, 0),
            lambda: Health(10, 10),
        )
        entity = creature.spawn(world, Position=Position(5, 3))
        pos = world.get_component(entity, Position)
        assert pos.x == 5
        assert pos.y == 3

    def test_each_spawn_gets_independent_components(self):
        world = World()
        creature = Prefab("Creature",
            lambda: Health(10, 10),
        )
        e1 = creature.spawn(world)
        e2 = creature.spawn(world)
        h1 = world.get_component(e1, Health)
        h2 = world.get_component(e2, Health)
        h1.current = 5
        assert h2.current == 10  # Independent instance

    def test_repr(self):
        p = Prefab("Test", lambda: Position(0, 0))
        assert "Test" in repr(p)
