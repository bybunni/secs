"""FeedingSystem — eat food, gain energy.

==========================================================================
TEACHING POINT: Cross-entity interaction on the same grid cell.
==========================================================================

FeedingSystem shows how ECS handles entity-to-entity interaction.
When a hungry creature is on the same cell as an Edible entity with
a matching diet, the creature gains energy and the food is despawned.

Notice the system doesn't care whether the "food" is a plant, a corpse,
or anything else.  It only checks: does this entity have ``Edible``
and ``FoodValue``?  If yes, it's food.  This is why adding FoodValue
to a dead creature in CombatSystem "just works" — FeedingSystem picks
it up automatically.
"""

from __future__ import annotations

from secs.core.system import System
from secs.core.query import Query
from secs.sim.components import (
    Dead, Diet, Edible, Energy, FoodValue, Hunger, Position,
)
from secs.sim.events import EntityFed

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from secs.core.world import World


class FeedingSystem(System):
    """Hungry creatures eat food on their cell."""

    priority = 60

    def process(self, world: World, dt: float) -> None:
        # Build spatial index of food
        food_at: dict[tuple[int, int], list[int]] = {}
        food_query = Query(required=[Position, Edible, FoodValue])
        for row in world.query(food_query):
            pos = row[Position]
            key = (pos.x, pos.y)
            if key not in food_at:
                food_at[key] = []
            food_at[key].append(row.entity)

        # Each hungry creature tries to eat
        creature_query = Query(
            required=[Position, Diet, Energy, Hunger],
            excluded=[Dead],
        )
        for row in world.query(creature_query):
            energy = row[Energy]
            hunger = row[Hunger]

            # Only eat when hungry
            if energy.current >= hunger.threshold:
                continue

            pos = row[Position]
            diet = row[Diet]
            key = (pos.x, pos.y)

            foods = food_at.get(key, [])
            for food_id in foods:
                if not world.is_alive(food_id):
                    continue

                edible = world.get_component(food_id, Edible)
                food_value = world.get_component(food_id, FoodValue)
                if edible is None or food_value is None:
                    continue
                if diet.type not in edible.by:
                    continue

                # Eat it!
                gained = food_value.energy
                energy.current = min(energy.current + gained, energy.maximum)
                world.destroy(food_id)

                world.events.emit(EntityFed(
                    eater=row.entity,
                    food=food_id,
                    energy_gained=gained,
                ))
                break  # One food per tick
