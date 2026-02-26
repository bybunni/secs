"""Simulation components — pure data describing the grid world.

==========================================================================
EVERY component here is a @dataclass with ZERO methods.
==========================================================================

Notice there's no ``Creature`` class, no ``Plant`` class, no inheritance.
A "herbivore" is just an entity that has Position + Health + Energy +
Diet(HERBIVORE) + Brain + ... components.  A "plant" is just an entity
with Position + FoodValue + Edible + Appearance.

The entity's "type" is defined entirely by which components it has.
This is composition over inheritance in action.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto


# ---------------------------------------------------------------------------
# Enums used by multiple components
# ---------------------------------------------------------------------------

class DietType(Enum):
    """What kind of food a creature eats."""
    HERBIVORE = auto()  # Eats plants
    CARNIVORE = auto()  # Eats meat (other creatures)


class BrainState(Enum):
    """States for the creature AI finite-state machine."""
    IDLE = auto()       # Default — wander randomly
    FORAGING = auto()   # Seeking food
    FLEEING = auto()    # Running from a threat
    HUNTING = auto()    # Chasing prey (carnivores)


# ---------------------------------------------------------------------------
# Spatial components
# ---------------------------------------------------------------------------

@dataclass
class Position:
    """Grid coordinates.  The most fundamental component — almost every
    entity in the simulation has one."""
    x: int = 0
    y: int = 0


@dataclass
class Velocity:
    """Movement intent for this tick.  Set by DecisionSystem, consumed
    and zeroed by MovementSystem.

    This is a great example of inter-system communication through data:
    the DecisionSystem writes Velocity, the MovementSystem reads it.
    Neither system knows the other exists.
    """
    dx: int = 0
    dy: int = 0


@dataclass
class BlocksMovement:
    """Marker component: this entity cannot be walked through.

    Marker components have no fields — their mere presence on an entity
    conveys meaning.  This is a common ECS pattern: instead of a boolean
    ``is_blocking`` field, you add or remove the component entirely.

    Why?  Because queries can filter on component presence.  A movement
    system can query for all BlocksMovement entities without checking a
    field on every entity in the world.
    """
    pass


# ---------------------------------------------------------------------------
# Creature stats
# ---------------------------------------------------------------------------

@dataclass
class Health:
    """Hit points.  When current <= 0, the entity dies."""
    current: int = 10
    maximum: int = 10


@dataclass
class Energy:
    """Energy / hunger.  Metabolism drains energy each tick.  Eating
    replenishes it.  When energy hits 0, the creature starves.

    This is separate from Health on purpose: a creature can be full
    health but starving (energy = 0), or injured but well-fed.
    Keeping them as separate components means systems can operate
    on them independently.
    """
    current: float = 100.0
    maximum: float = 100.0
    metabolism: float = 1.5  # Energy drained per tick


@dataclass
class Age:
    """How old the entity is (in ticks) and its natural lifespan."""
    current: int = 0
    max_lifespan: int = 200


@dataclass
class Vision:
    """How far the creature can see (in grid cells, Manhattan distance)."""
    range: int = 5


@dataclass
class Speed:
    """Movement rate — the creature can move once every ``cooldown`` ticks.

    ``ticks_until_move`` counts down each tick.  When it reaches 0, the
    entity is allowed to move, and it resets to ``cooldown``.
    """
    cooldown: int = 2
    ticks_until_move: int = 0


# ---------------------------------------------------------------------------
# Diet and feeding
# ---------------------------------------------------------------------------

@dataclass
class Diet:
    """What this creature eats."""
    type: DietType = DietType.HERBIVORE


@dataclass
class Hunger:
    """Energy threshold below which the creature actively seeks food."""
    threshold: float = 40.0


@dataclass
class FoodValue:
    """How much energy this entity provides when eaten."""
    energy: float = 25.0


@dataclass
class Edible:
    """Marker: this entity can be eaten.  ``by`` specifies which diet
    types can eat it.

    When a creature dies in combat, the CombatSystem adds FoodValue +
    Edible to its corpse — dynamically changing what the entity "is"
    by adding components.  This is a powerful ECS pattern.
    """
    by: set[DietType] = field(default_factory=lambda: {DietType.HERBIVORE})


# ---------------------------------------------------------------------------
# Combat
# ---------------------------------------------------------------------------

@dataclass
class CombatStats:
    """Attack and defense values for combat resolution."""
    attack: int = 2
    defense: int = 2


@dataclass
class Dead:
    """Marker component added when an entity dies.

    Instead of removing the entity immediately, we add this marker.
    Systems use ``excluded=[Dead]`` in their queries to skip dead
    entities.  The DecaySystem eventually cleans them up.

    This is safer than immediate destruction because other systems
    might still need to reference the dead entity during this tick
    (e.g., to create a corpse, emit an event, log stats).
    """
    cause: str = ""


# ---------------------------------------------------------------------------
# Reproduction
# ---------------------------------------------------------------------------

@dataclass
class Reproductive:
    """Parameters controlling reproduction.

    ``ticks_until_ready`` counts down.  When 0 and energy is sufficient,
    the creature can reproduce.
    """
    cooldown: int = 30
    ticks_until_ready: int = 0
    energy_cost: float = 40.0


# ---------------------------------------------------------------------------
# AI / Behavior
# ---------------------------------------------------------------------------

@dataclass
class Brain:
    """Simple finite-state machine for creature AI.

    ``state`` determines what the creature is trying to do this tick.
    ``target`` optionally holds the entity ID the creature is focused on
    (e.g., a food source it's moving toward, or a predator it's fleeing).

    The DecisionSystem reads the Brain and writes new state + target.
    This is the creature's "mind" — but it's just data, not behavior.
    """
    state: BrainState = BrainState.IDLE
    target: int | None = None


@dataclass
class Perception:
    """List of entity IDs visible to this creature.

    Populated by PerceptionSystem each tick, then read by DecisionSystem.
    This is a beautiful example of the ECS data pipeline: one system's
    output becomes another system's input, without either knowing about
    the other.
    """
    visible_entities: list[int] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Plant-specific
# ---------------------------------------------------------------------------

@dataclass
class PlantGrowth:
    """Controls how plants regrow.  Used by GrowthSystem to periodically
    spawn new plants on valid terrain."""
    regrow_cooldown: int = 15


# ---------------------------------------------------------------------------
# Decay
# ---------------------------------------------------------------------------

@dataclass
class Decaying:
    """Countdown to entity removal.  Added to corpses and consumed food.
    When ticks_remaining hits 0, DecaySystem despawns the entity."""
    ticks_remaining: int = 10


# ---------------------------------------------------------------------------
# Visual
# ---------------------------------------------------------------------------

@dataclass
class Appearance:
    """How this entity looks in the terminal renderer.

    ``char`` is a single character displayed on the grid.
    ``color`` is an ANSI color name used by RenderSystem.
    """
    char: str = "?"
    color: str = "white"
