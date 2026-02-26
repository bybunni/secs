"""PerceptionSystem — vision and awareness.

==========================================================================
TEACHING POINT: One system's output feeds another system's input.
==========================================================================

PerceptionSystem writes to the ``Perception`` component.  DecisionSystem
reads from it.  Neither system imports or knows about the other — they
communicate purely through shared component data.

This is the ECS data pipeline:
    PerceptionSystem → writes Perception.visible_entities
    DecisionSystem   → reads Perception.visible_entities, writes Velocity
    MovementSystem   → reads Velocity, writes Position

Each system is a self-contained stage in a pipeline, connected only
by the data they read and write.
"""

from __future__ import annotations

from secs.core.system import System
from secs.core.query import Query
from secs.sim.components import Position, Vision, Perception, Dead
from secs.sim.terrain import Grid, TerrainType

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from secs.core.world import World


class PerceptionSystem(System):
    """Populate each creature's visible entity list based on vision range."""

    priority = 20

    def process(self, world: World, dt: float) -> None:
        grid = world.get_resource("grid") if world.has_resource("grid") else None

        # Build a spatial index: position -> list of entity IDs
        # This is an optimization — without it we'd check every entity pair
        pos_index: dict[tuple[int, int], list[int]] = {}
        for row in world.query(Query(required=[Position], excluded=[Dead])):
            pos = row[Position]
            key = (pos.x, pos.y)
            if key not in pos_index:
                pos_index[key] = []
            pos_index[key].append(row.entity)

        # For each entity with vision, find what it can see
        query = Query(required=[Position, Vision, Perception], excluded=[Dead])
        for row in world.query(query):
            pos = row[Position]
            vision = row[Vision]
            perception = row[Perception]

            # Calculate effective vision range (forest reduces it)
            effective_range = vision.range
            if grid is not None and grid.in_bounds(pos.x, pos.y):
                if grid.get(pos.x, pos.y) == TerrainType.FOREST:
                    effective_range = max(1, effective_range - 2)

            # Scan nearby cells within Manhattan distance
            visible: list[int] = []
            for dy in range(-effective_range, effective_range + 1):
                for dx in range(-effective_range, effective_range + 1):
                    if abs(dx) + abs(dy) > effective_range:
                        continue
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = pos.x + dx, pos.y + dy
                    for entity_id in pos_index.get((nx, ny), ()):
                        visible.append(entity_id)

            perception.visible_entities = visible
