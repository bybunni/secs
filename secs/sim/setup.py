"""World setup — wire everything together and spawn initial entities.

==========================================================================
TEACHING POINT: The complete ECS setup workflow.
==========================================================================

This module shows how to go from an empty World to a running simulation:

1. Create the World.
2. Register all systems (in any order — they sort by priority).
3. Generate terrain and store it as a resource.
4. Spawn initial entities using prefabs.

This is the "assembly" step.  Notice how each system is independent —
you can comment out any system registration and the rest still work.
Try removing CombatSystem: creatures will still move, eat, and
reproduce, they just won't fight.
"""

from __future__ import annotations

import random

from secs.core.world import World
from secs.sim.components import Position
from secs.sim.prefabs import HERBIVORE, PLANT, PREDATOR, ROCK_OBSTACLE
from secs.sim.systems.aging import AgingSystem
from secs.sim.systems.combat import CombatSystem
from secs.sim.systems.decay import DecaySystem
from secs.sim.systems.decision import DecisionSystem
from secs.sim.systems.energy import EnergySystem
from secs.sim.systems.feeding import FeedingSystem
from secs.sim.systems.growth import GrowthSystem
from secs.sim.systems.movement import MovementSystem
from secs.sim.systems.perception import PerceptionSystem
from secs.sim.systems.render import RenderSystem
from secs.sim.systems.reproduction import ReproductionSystem
from secs.sim.systems.stats import StatsSystem
from secs.sim.terrain import Grid, generate_terrain


def create_world(
    width: int = 40,
    height: int = 20,
    herbivores: int = 20,
    predators: int = 5,
    plants: int = 30,
    rocks: int = 15,
    seed: int | None = None,
    use_color: bool = True,
    render: bool = True,
    max_plants: int = 60,
) -> World:
    """Build a fully configured World with terrain and initial entities.

    Parameters
    ----------
    width, height : grid dimensions
    herbivores, predators, plants, rocks : initial entity counts
    seed : random seed for reproducibility
    use_color : enable ANSI color in rendering
    render : whether to add the RenderSystem
    max_plants : cap for plant population (GrowthSystem)

    Returns
    -------
    World
        Ready to run with ``world.process()`` calls.
    """
    rng = random.Random(seed)
    world = World()

    # -- Step 1: Register systems --
    # Order doesn't matter here — they auto-sort by priority.
    world.add_system(AgingSystem())
    world.add_system(EnergySystem())
    world.add_system(PerceptionSystem())
    world.add_system(DecisionSystem(seed=seed))
    world.add_system(MovementSystem())
    world.add_system(CombatSystem(seed=seed))
    world.add_system(FeedingSystem())
    world.add_system(ReproductionSystem())
    world.add_system(DecaySystem())
    world.add_system(GrowthSystem(seed=seed, max_plants=max_plants))
    world.add_system(StatsSystem())
    if render:
        world.add_system(RenderSystem(use_color=use_color))

    # -- Step 2: Generate terrain --
    grid = generate_terrain(width, height, rng)
    world.set_resource("grid", grid)
    world.set_resource("rng", rng)

    # -- Step 3: Spawn initial entities --
    # Get valid spawn positions (passable terrain)
    valid_positions = grid.all_passable()
    rng.shuffle(valid_positions)

    # We need enough positions for all entities
    needed = herbivores + predators + plants + rocks
    if needed > len(valid_positions):
        # Scale down if the grid is too small
        ratio = len(valid_positions) / needed
        herbivores = max(1, int(herbivores * ratio))
        predators = max(1, int(predators * ratio))
        plants = max(1, int(plants * ratio))
        rocks = max(0, int(rocks * ratio))

    idx = 0

    for _ in range(herbivores):
        x, y = valid_positions[idx]
        idx += 1
        HERBIVORE.spawn(world, Position=Position(x, y))

    for _ in range(predators):
        x, y = valid_positions[idx]
        idx += 1
        PREDATOR.spawn(world, Position=Position(x, y))

    for _ in range(plants):
        x, y = valid_positions[idx]
        idx += 1
        PLANT.spawn(world, Position=Position(x, y))

    for _ in range(rocks):
        x, y = valid_positions[idx]
        idx += 1
        ROCK_OBSTACLE.spawn(world, Position=Position(x, y))

    return world
