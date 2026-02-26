"""DecisionSystem — creature AI via a finite-state machine.

==========================================================================
TEACHING POINT: Complex behavior emerges from reading other systems' data.
==========================================================================

The DecisionSystem is the most complex system in the simulation, but it
follows the exact same pattern as every other system: query entities,
read components, write components.

It reads:
  - ``Perception.visible_entities`` (written by PerceptionSystem)
  - ``Energy.current`` and ``Hunger.threshold`` (written by EnergySystem)
  - ``Diet.type`` (static data from the prefab)
  - ``Brain.state`` (its own previous output)

It writes:
  - ``Brain.state`` and ``Brain.target`` (AI state)
  - ``Velocity.dx/dy`` (movement intent, consumed by MovementSystem)

The FSM states:
  - IDLE:     Low energy? → FORAGING. Predator nearby? → FLEEING. Else wander.
  - FORAGING: Move toward nearest visible food.
  - FLEEING:  Move away from nearest visible threat.
  - HUNTING:  (Carnivores) Move toward nearest visible prey.

This beautifully demonstrates how systems compose.  DecisionSystem has
NO IDEA how vision works — it just reads a list of visible entity IDs.
You could completely rewrite PerceptionSystem (e.g., add line-of-sight
checks, thermal vision, echolocation) and DecisionSystem would keep
working without changes.
"""

from __future__ import annotations

import random as _random_module

from secs.core.system import System
from secs.core.query import Query
from secs.sim.components import (
    Brain, BrainState, CombatStats, Dead, Diet, DietType, Edible,
    Energy, FoodValue, Hunger, Perception, Position, Reproductive,
    Velocity,
)

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from secs.core.world import World


def _manhattan(x1: int, y1: int, x2: int, y2: int) -> int:
    return abs(x1 - x2) + abs(y1 - y2)


def _direction_toward(x1: int, y1: int, x2: int, y2: int) -> tuple[int, int]:
    """Return a (dx, dy) unit step from (x1,y1) toward (x2,y2)."""
    dx = 0 if x2 == x1 else (1 if x2 > x1 else -1)
    dy = 0 if y2 == y1 else (1 if y2 > y1 else -1)
    # Move in the axis with greater distance (no diagonal movement)
    if abs(x2 - x1) >= abs(y2 - y1):
        return (dx, 0)
    return (0, dy)


def _direction_away(x1: int, y1: int, x2: int, y2: int) -> tuple[int, int]:
    """Return a (dx, dy) unit step from (x1,y1) away from (x2,y2)."""
    dx, dy = _direction_toward(x1, y1, x2, y2)
    return (-dx, -dy)


class DecisionSystem(System):
    """Simple AI: examines perception and decides movement each tick."""

    priority = 30

    def __init__(self, seed: int | None = None) -> None:
        self._rng = _random_module.Random(seed)

    def process(self, world: World, dt: float) -> None:
        query = Query(
            required=[Brain, Perception, Position, Velocity, Energy, Diet],
            excluded=[Dead],
        )
        for row in world.query(query):
            brain = row[Brain]
            perception = row[Perception]
            pos = row[Position]
            vel = row[Velocity]
            energy = row[Energy]
            diet = row[Diet]

            # Classify visible entities
            food_targets: list[tuple[int, int, int]] = []    # (entity, x, y)
            threat_targets: list[tuple[int, int, int]] = []  # (entity, x, y)
            prey_targets: list[tuple[int, int, int]] = []    # (entity, x, y)

            for vis_id in perception.visible_entities:
                if not world.is_alive(vis_id):
                    continue
                vis_pos = world.get_component(vis_id, Position)
                if vis_pos is None:
                    continue

                # Is it food?
                edible = world.get_component(vis_id, Edible)
                if edible is not None and diet.type in edible.by:
                    food_targets.append((vis_id, vis_pos.x, vis_pos.y))

                # Is it a threat? (entity with combat stats and different diet)
                vis_diet = world.get_component(vis_id, Diet)
                vis_combat = world.get_component(vis_id, CombatStats)
                if vis_combat is not None and vis_diet is not None:
                    if vis_diet.type == DietType.CARNIVORE and diet.type == DietType.HERBIVORE:
                        threat_targets.append((vis_id, vis_pos.x, vis_pos.y))
                    elif vis_diet.type == DietType.HERBIVORE and diet.type == DietType.CARNIVORE:
                        prey_targets.append((vis_id, vis_pos.x, vis_pos.y))

            # Determine hunger level
            hunger = world.get_component(row.entity, Hunger)
            is_hungry = hunger is not None and energy.current < hunger.threshold

            # --- FSM transitions ---

            # Priority 1: Flee from threats if we're a herbivore
            if threat_targets and diet.type == DietType.HERBIVORE:
                # Flee from nearest threat
                nearest = min(threat_targets, key=lambda t: _manhattan(pos.x, pos.y, t[1], t[2]))
                brain.state = BrainState.FLEEING
                brain.target = nearest[0]
                vel.dx, vel.dy = _direction_away(pos.x, pos.y, nearest[1], nearest[2])
                continue

            # Priority 2: Hunt prey if we're a carnivore and hungry
            if prey_targets and diet.type == DietType.CARNIVORE and is_hungry:
                nearest = min(prey_targets, key=lambda t: _manhattan(pos.x, pos.y, t[1], t[2]))
                brain.state = BrainState.HUNTING
                brain.target = nearest[0]
                vel.dx, vel.dy = _direction_toward(pos.x, pos.y, nearest[1], nearest[2])
                continue

            # Priority 3: Forage for food if hungry
            if food_targets and is_hungry:
                nearest = min(food_targets, key=lambda t: _manhattan(pos.x, pos.y, t[1], t[2]))
                brain.state = BrainState.FORAGING
                brain.target = nearest[0]
                # If adjacent (distance 0 means same cell), don't move — FeedingSystem handles it
                dist = _manhattan(pos.x, pos.y, nearest[1], nearest[2])
                if dist <= 0:
                    vel.dx, vel.dy = 0, 0
                else:
                    vel.dx, vel.dy = _direction_toward(pos.x, pos.y, nearest[1], nearest[2])
                continue

            # Priority 4: Hunt even if not hungry (carnivores always chase if they see prey)
            if prey_targets and diet.type == DietType.CARNIVORE:
                nearest = min(prey_targets, key=lambda t: _manhattan(pos.x, pos.y, t[1], t[2]))
                brain.state = BrainState.HUNTING
                brain.target = nearest[0]
                vel.dx, vel.dy = _direction_toward(pos.x, pos.y, nearest[1], nearest[2])
                continue

            # Default: Idle — wander randomly
            brain.state = BrainState.IDLE
            brain.target = None
            dx = self._rng.choice([-1, 0, 0, 1])  # Bias toward staying still
            dy = self._rng.choice([-1, 0, 0, 1]) if dx == 0 else 0
            vel.dx, vel.dy = dx, dy
