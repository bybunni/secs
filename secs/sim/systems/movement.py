"""MovementSystem — apply velocity to position.

==========================================================================
TEACHING POINT: Systems interact with World resources (the Grid).
==========================================================================

MovementSystem reads the Grid resource to check terrain passability
and collision with BlocksMovement entities.  This demonstrates how
systems combine component data with global resource data.

MovementSystem also demonstrates the "write-then-clear" pattern:
Velocity is set by DecisionSystem and consumed (zeroed) here.
This prevents entities from sliding forever — each tick starts fresh.

The Speed component controls movement rate: a creature with
``cooldown=2`` moves every other tick.  This adds tactical variety
without complex animation.
"""

from __future__ import annotations

from secs.core.system import System
from secs.core.query import Query
from secs.sim.components import (
    BlocksMovement, Dead, Position, Speed, Velocity,
)
from secs.sim.terrain import Grid, TerrainType

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from secs.core.world import World


class MovementSystem(System):
    """Apply velocity to position, respecting terrain and obstacles."""

    priority = 40

    def process(self, world: World, dt: float) -> None:
        grid = world.get_resource("grid") if world.has_resource("grid") else None

        # Build a set of blocked positions (from BlocksMovement entities)
        blocked: set[tuple[int, int]] = set()
        for row in world.query(Query(required=[Position, BlocksMovement])):
            pos = row[Position]
            blocked.add((pos.x, pos.y))

        query = Query(required=[Position, Velocity], excluded=[Dead])
        for row in world.query(query):
            pos = row[Position]
            vel = row[Velocity]

            # Skip if no movement intent
            if vel.dx == 0 and vel.dy == 0:
                continue

            # Check speed cooldown
            speed = world.get_component(row.entity, Speed)
            if speed is not None:
                if speed.ticks_until_move > 0:
                    speed.ticks_until_move -= 1
                    vel.dx, vel.dy = 0, 0
                    continue

                # Terrain affects movement speed
                extra_cooldown = 0
                if grid is not None and grid.in_bounds(pos.x, pos.y):
                    terrain = grid.get(pos.x, pos.y)
                    if terrain == TerrainType.FOREST:
                        extra_cooldown = 1
                    elif terrain == TerrainType.SAND:
                        extra_cooldown = 1

                speed.ticks_until_move = speed.cooldown + extra_cooldown

            # Calculate new position
            new_x = pos.x + vel.dx
            new_y = pos.y + vel.dy

            # Check bounds and passability
            can_move = True
            if grid is not None:
                if not grid.in_bounds(new_x, new_y) or not grid.passable(new_x, new_y):
                    can_move = False

            # Check for blocking entities
            if (new_x, new_y) in blocked:
                can_move = False

            # Apply movement
            if can_move:
                pos.x = new_x
                pos.y = new_y

            # Always clear velocity after processing (one-shot intent)
            vel.dx, vel.dy = 0, 0
