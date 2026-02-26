"""Minimal ECS example — the bare essentials in ~20 lines.

Run with: python -m secs.examples.minimal

This is the simplest possible ECS program.  It creates a world with
one system (Movement) and a few entities with Position + Velocity,
then runs 5 ticks.

Read this first if you've never seen ECS before.
"""

from dataclasses import dataclass
from secs import World, System, Query


# --- Components: pure data, no behavior ---

@dataclass
class Position:
    x: float = 0.0
    y: float = 0.0


@dataclass
class Velocity:
    dx: float = 0.0
    dy: float = 0.0


# --- System: pure behavior, no data ---

class MovementSystem(System):
    """Move every entity that has both Position and Velocity."""
    priority = 0

    def process(self, world: World, dt: float) -> None:
        for row in world.query(Query(required=[Position, Velocity])):
            pos = row[Position]
            vel = row[Velocity]
            pos.x += vel.dx * dt
            pos.y += vel.dy * dt


# --- Main: create world, spawn entities, run ---

def main():
    world = World()
    world.add_system(MovementSystem())

    # Spawn 3 entities — each is just an ID with components attached
    a = world.spawn(Position(0, 0), Velocity(1, 0))
    b = world.spawn(Position(5, 5), Velocity(0, -1))
    c = world.spawn(Position(0, 0))  # No velocity — won't move

    for tick in range(5):
        world.process(dt=1.0)
        pos_a = world.get_component(a, Position)
        pos_b = world.get_component(b, Position)
        pos_c = world.get_component(c, Position)
        print(f"Tick {tick + 1}: A={pos_a}  B={pos_b}  C={pos_c}")


if __name__ == "__main__":
    main()
