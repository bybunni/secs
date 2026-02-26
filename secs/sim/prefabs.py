"""Entity prefabs — templates for the grid world's entity "types".

==========================================================================
THERE ARE NO CREATURE CLASSES.
==========================================================================

In OOP you'd write ``class Herbivore(Creature)``.  In ECS, a "herbivore"
is just a bundle of components.  These prefabs define those bundles so
you can spawn creatures consistently.

Look at HERBIVORE vs PREDATOR below.  They have the same *shape* (same
component types) but different *values*.  A predator has higher attack,
higher metabolism, better vision, and a CARNIVORE diet.  The systems
don't care — they process any entity with the right components.

You could even create a hybrid creature by spawning an entity with
Diet(HERBIVORE) and high attack stats.  No new classes needed.
"""

from __future__ import annotations

from secs.core.prefab import Prefab
from secs.sim.components import (
    Appearance,
    Age,
    BlocksMovement,
    Brain,
    BrainState,
    CombatStats,
    Dead,
    Decaying,
    Diet,
    DietType,
    Edible,
    Energy,
    FoodValue,
    Health,
    Hunger,
    Perception,
    PlantGrowth,
    Position,
    Reproductive,
    Speed,
    Velocity,
    Vision,
)


HERBIVORE = Prefab(
    "Herbivore",
    lambda: Position(0, 0),
    lambda: Velocity(0, 0),
    lambda: Health(current=20, maximum=20),
    lambda: Energy(current=100.0, maximum=100.0, metabolism=1.5),
    lambda: Age(current=0, max_lifespan=200),
    lambda: Vision(range=5),
    lambda: Speed(cooldown=2, ticks_until_move=0),
    lambda: Diet(type=DietType.HERBIVORE),
    lambda: Hunger(threshold=40.0),
    lambda: CombatStats(attack=2, defense=3),
    lambda: Reproductive(cooldown=30, ticks_until_ready=15, energy_cost=40.0),
    lambda: Brain(state=BrainState.IDLE, target=None),
    lambda: Perception(visible_entities=[]),
    lambda: Appearance(char="H", color="green"),
)

PREDATOR = Prefab(
    "Predator",
    lambda: Position(0, 0),
    lambda: Velocity(0, 0),
    lambda: Health(current=30, maximum=30),
    lambda: Energy(current=120.0, maximum=120.0, metabolism=2.5),
    lambda: Age(current=0, max_lifespan=150),
    lambda: Vision(range=7),
    lambda: Speed(cooldown=1, ticks_until_move=0),
    lambda: Diet(type=DietType.CARNIVORE),
    lambda: Hunger(threshold=50.0),
    lambda: CombatStats(attack=6, defense=2),
    lambda: Reproductive(cooldown=50, ticks_until_ready=25, energy_cost=60.0),
    lambda: Brain(state=BrainState.IDLE, target=None),
    lambda: Perception(visible_entities=[]),
    lambda: Appearance(char="P", color="red"),
)

PLANT = Prefab(
    "Plant",
    lambda: Position(0, 0),
    lambda: FoodValue(energy=25.0),
    lambda: Edible(by={DietType.HERBIVORE}),
    lambda: PlantGrowth(regrow_cooldown=15),
    lambda: Appearance(char="*", color="yellow"),
)

ROCK_OBSTACLE = Prefab(
    "Rock",
    lambda: Position(0, 0),
    lambda: BlocksMovement(),
    lambda: Appearance(char="#", color="bright_black"),
)
