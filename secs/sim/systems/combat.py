"""CombatSystem — predator-prey combat resolution.

==========================================================================
TEACHING POINT: Adding components dynamically changes what an entity "is".
==========================================================================

When a creature dies in combat, the CombatSystem adds ``FoodValue``,
``Edible``, and ``Decaying`` components to the corpse.  The dead creature
is now also food — without changing any class, without inheritance,
without a single if-statement elsewhere.

The FeedingSystem will find the corpse because it now has ``Edible``.
The DecaySystem will find it because it now has ``Decaying``.
Neither system was modified — they just query for their components
and the dead creature now matches.

This is one of ECS's most powerful patterns: an entity's "type" is
fluid.  A living predator and a dead corpse are the same entity —
the only difference is which components are attached.
"""

from __future__ import annotations

import random as _random_module

from secs.core.system import System
from secs.core.query import Query
from secs.sim.components import (
    Appearance, CombatStats, Dead, Decaying, Diet, DietType,
    Edible, FoodValue, Health, Position,
)
from secs.sim.events import CombatOccurred, EntityDied

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from secs.core.world import World


class CombatSystem(System):
    """Resolve combat when predator and prey share a cell."""

    priority = 50

    def __init__(self, seed: int | None = None) -> None:
        self._rng = _random_module.Random(seed)

    def process(self, world: World, dt: float) -> None:
        # Build spatial index of combatants
        combatants_at: dict[tuple[int, int], list[int]] = {}
        query = Query(required=[Position, CombatStats, Diet, Health], excluded=[Dead])
        for row in world.query(query):
            pos = row[Position]
            key = (pos.x, pos.y)
            if key not in combatants_at:
                combatants_at[key] = []
            combatants_at[key].append(row.entity)

        # Resolve combat at each cell with multiple combatants
        for cell_entities in combatants_at.values():
            if len(cell_entities) < 2:
                continue

            # Separate predators and prey
            predators = []
            prey = []
            for eid in cell_entities:
                diet = world.get_component(eid, Diet)
                if diet is not None and diet.type == DietType.CARNIVORE:
                    predators.append(eid)
                elif diet is not None and diet.type == DietType.HERBIVORE:
                    prey.append(eid)

            # Each predator attacks one prey
            for predator in predators:
                if not prey:
                    break
                if world.has_component(predator, Dead):
                    continue

                target = prey[0]
                if world.has_component(target, Dead):
                    prey.pop(0)
                    continue

                attacker_stats = world.get_component(predator, CombatStats)
                defender_stats = world.get_component(target, CombatStats)
                defender_health = world.get_component(target, Health)

                # Combat roll: attack + random vs defense + random
                attack_roll = attacker_stats.attack + self._rng.randint(0, 3)
                defense_roll = defender_stats.defense + self._rng.randint(0, 2)
                damage = max(0, attack_roll - defense_roll)

                defender_health.current -= damage

                if defender_health.current <= 0:
                    defender_health.current = 0
                    # Kill the prey — add Dead marker
                    world.add_component(target, Dead(cause="combat"))
                    # Turn corpse into food — this is the key ECS moment!
                    world.add_component(target, FoodValue(energy=35.0))
                    world.add_component(target, Edible(by={DietType.CARNIVORE}))
                    world.add_component(target, Decaying(ticks_remaining=15))
                    # Change appearance to show it's a corpse
                    appearance = world.get_component(target, Appearance)
                    if appearance is not None:
                        appearance.char = "x"
                        appearance.color = "bright_black"

                    world.events.emit(EntityDied(entity=target, cause="combat"))
                    prey.pop(0)

                world.events.emit(CombatOccurred(
                    attacker=predator, defender=target,
                    winner=predator if defender_health.current <= 0 else target,
                ))
