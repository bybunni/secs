"""Simulation systems — one file per system, each a self-contained unit of behavior.

Systems are listed here in execution order (by priority).  Each system reads
certain components, writes others, and optionally emits events.  No system
ever imports or calls another system directly — they communicate through
components and events.
"""

from secs.sim.systems.aging import AgingSystem
from secs.sim.systems.energy import EnergySystem
from secs.sim.systems.perception import PerceptionSystem
from secs.sim.systems.decision import DecisionSystem
from secs.sim.systems.movement import MovementSystem
from secs.sim.systems.combat import CombatSystem
from secs.sim.systems.feeding import FeedingSystem
from secs.sim.systems.reproduction import ReproductionSystem
from secs.sim.systems.decay import DecaySystem
from secs.sim.systems.growth import GrowthSystem
from secs.sim.systems.stats import StatsSystem
from secs.sim.systems.render import RenderSystem

ALL_SYSTEMS = [
    AgingSystem(),          # priority  0
    EnergySystem(),         # priority 10
    PerceptionSystem(),     # priority 20
    DecisionSystem(),       # priority 30
    MovementSystem(),       # priority 40
    CombatSystem(),         # priority 50
    FeedingSystem(),        # priority 60
    ReproductionSystem(),   # priority 70
    DecaySystem(),          # priority 80
    GrowthSystem(),         # priority 90
    StatsSystem(),          # priority 100
    RenderSystem(),         # priority 110
]

__all__ = [
    "AgingSystem",
    "EnergySystem",
    "PerceptionSystem",
    "DecisionSystem",
    "MovementSystem",
    "CombatSystem",
    "FeedingSystem",
    "ReproductionSystem",
    "DecaySystem",
    "GrowthSystem",
    "StatsSystem",
    "RenderSystem",
    "ALL_SYSTEMS",
]
