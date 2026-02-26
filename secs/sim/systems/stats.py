"""StatsSystem — population tracking via event subscriptions.

==========================================================================
TEACHING POINT: An event-driven system that doesn't query entities.
==========================================================================

Most systems follow the pattern: query entities → process components.
StatsSystem is different — it subscribes to events and counts them.
This demonstrates the "pull" consumption mode of the EventBus.

StatsSystem doesn't need to know about CombatSystem, AgingSystem,
or EnergySystem.  It just listens for ``EntityDied`` and ``EntityBorn``
events, regardless of who emitted them.  If you add a new system that
kills entities (e.g., a ``DisasterSystem``), StatsSystem automatically
tracks those deaths too — as long as the new system emits EntityDied.

The stats are stored as a World resource so RenderSystem can display them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from secs.core.system import System
from secs.core.query import Query
from secs.sim.components import Dead, Diet, DietType, Energy, PlantGrowth
from secs.sim.events import EntityBorn, EntityDied, EntityFed, CombatOccurred

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from secs.core.world import World


@dataclass
class SimStats:
    """Simulation statistics, stored as a World resource."""
    herbivore_count: int = 0
    predator_count: int = 0
    plant_count: int = 0
    total_births: int = 0
    total_deaths: int = 0
    deaths_by_cause: dict[str, int] = field(default_factory=dict)
    tick_births: int = 0
    tick_deaths: int = 0
    tick_feedings: int = 0
    tick_combats: int = 0


class StatsSystem(System):
    """Track population counts and event statistics."""

    priority = 100

    def process(self, world: World, dt: float) -> None:
        # Initialize stats resource if needed
        if not world.has_resource("stats"):
            world.set_resource("stats", SimStats())
        stats: SimStats = world.get_resource("stats")

        # Reset per-tick counters
        stats.tick_births = 0
        stats.tick_deaths = 0
        stats.tick_feedings = 0
        stats.tick_combats = 0

        # Process events (pull mode)
        for event in world.events.drain(EntityDied):
            stats.total_deaths += 1
            stats.tick_deaths += 1
            cause = event.cause
            stats.deaths_by_cause[cause] = stats.deaths_by_cause.get(cause, 0) + 1

        for _ in world.events.drain(EntityBorn):
            stats.total_births += 1
            stats.tick_births += 1

        for _ in world.events.drain(EntityFed):
            stats.tick_feedings += 1

        for _ in world.events.drain(CombatOccurred):
            stats.tick_combats += 1

        # Count current populations by querying
        stats.herbivore_count = 0
        stats.predator_count = 0
        stats.plant_count = 0

        diet_query = Query(required=[Diet], excluded=[Dead])
        for row in world.query(diet_query):
            diet = row[Diet]
            if diet.type == DietType.HERBIVORE:
                stats.herbivore_count += 1
            elif diet.type == DietType.CARNIVORE:
                stats.predator_count += 1

        plant_query = Query(required=[PlantGrowth], excluded=[Dead])
        stats.plant_count = len(world.query(plant_query))
