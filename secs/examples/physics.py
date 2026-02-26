"""Physics example — gravity, movement, and bouncing.

Run with: python -m secs.examples.physics

Demonstrates multiple systems working together:
1. GravitySystem applies downward acceleration (modifies Velocity).
2. MovementSystem applies velocity to position.
3. BounceSystem reverses velocity when hitting the ground.

Notice how each system is independent.  You could remove Gravity and
entities would move in straight lines.  You could remove Bounce and
they'd fall through the floor.  This is the composability of ECS.
"""

from dataclasses import dataclass
from secs import World, System, Query


@dataclass
class Position:
    x: float = 0.0
    y: float = 0.0


@dataclass
class Velocity:
    dx: float = 0.0
    dy: float = 0.0


@dataclass
class Gravity:
    """Marker: this entity is affected by gravity."""
    strength: float = -9.8


class GravitySystem(System):
    """Apply gravitational acceleration to velocity."""
    priority = 0

    def process(self, world: World, dt: float) -> None:
        for row in world.query(Query(required=[Velocity, Gravity])):
            vel = row[Velocity]
            grav = row[Gravity]
            vel.dy += grav.strength * dt


class MovementSystem(System):
    """Apply velocity to position."""
    priority = 10

    def process(self, world: World, dt: float) -> None:
        for row in world.query(Query(required=[Position, Velocity])):
            pos = row[Position]
            vel = row[Velocity]
            pos.x += vel.dx * dt
            pos.y += vel.dy * dt


class BounceSystem(System):
    """Reverse vertical velocity when hitting the ground (y <= 0)."""
    priority = 20

    def process(self, world: World, dt: float) -> None:
        for row in world.query(Query(required=[Position, Velocity])):
            pos = row[Position]
            vel = row[Velocity]
            if pos.y <= 0 and vel.dy < 0:
                pos.y = 0
                vel.dy = -vel.dy * 0.8  # Lose 20% energy on bounce


def main():
    world = World()
    world.add_system(GravitySystem())
    world.add_system(MovementSystem())
    world.add_system(BounceSystem())

    ball = world.spawn(
        Position(0, 10),     # Start 10 units high
        Velocity(2, 0),      # Moving right
        Gravity(-9.8),       # Affected by gravity
    )

    print("Simulating a bouncing ball:")
    print(f"{'Tick':>4}  {'X':>8}  {'Y':>8}  {'VY':>8}")
    print("-" * 36)

    for tick in range(30):
        world.process(dt=0.1)
        pos = world.get_component(ball, Position)
        vel = world.get_component(ball, Velocity)
        bar = " " * int(max(0, pos.y) * 3) + "o"
        print(f"{tick + 1:4d}  {pos.x:8.2f}  {pos.y:8.2f}  {vel.dy:8.2f}  {bar}")


if __name__ == "__main__":
    main()
