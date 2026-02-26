# Simple Entity Component System (secs)

A full-featured ECS framework and grid world simulation in pure Python, designed to teach you ECS by building one from scratch.

```
 Tick: 47  |  H: 14  P: 3  *: 28
 -----------------------------------------------
 . . . . * . . . . . ~ ~ . . . * . . . .
 . . H . . . . * . . ~ ~ . . . . . . . .
 . . . ^ ^ . . . . . . . . . . * . . . .
 . # . ^ ^ H . . . P . . . . . . . . . .
 . . . . * . . . . . . . # . . . . H . .
 . . . . . . . . H . . . . . . . . . . .
 -----------------------------------------------
 Births: 8  Deaths: 5  (starvation: 2, combat: 2, old_age: 1)
 .=Grass ~=Water #=Rock ^=Forest :=Sand  H=Herbivore P=Predator *=Plant x=Corpse
```

## What is ECS?

**Entity Component System** is an architectural pattern that separates data from behavior using three concepts:

- **Entity**: Just a number (an ID). No data, no methods. An entity's "type" is defined entirely by which components are attached to it.
- **Component**: Pure data. A `@dataclass` with fields, nothing else. No methods, no logic. `Position(x=3, y=7)` is a component.
- **System**: Pure behavior. A function that runs every tick, queries for entities with specific components, and transforms their data. `MovementSystem` moves every entity that has both `Position` and `Velocity`.

In traditional OOP, you'd write `class Creature(Animal)` with methods like `move()` and `eat()`. In ECS, a "creature" is entity #42 with `Position`, `Health`, `Energy`, `Vision`, and `Diet` components attached. The `MovementSystem` handles moving, the `FeedingSystem` handles eating — and neither knows or cares what "kind" of entity it's processing.

## Why ECS?

**Composition over inheritance.** Want a creature that can fly AND swim? In OOP, you need multiple inheritance or awkward mixins. In ECS, just add `CanFly` and `CanSwim` components. Done.

**Easy extensibility.** Want to add a weather system? Write a `WeatherSystem`, maybe add a `Temperature` component. Zero changes to existing code.

**Emergent complexity.** Simple systems + simple components = complex behavior. In the grid world simulation, creatures forage, flee, hunt, reproduce, and starve — all from 12 independent systems that each do one simple thing.

**Decoupled systems.** The `CombatSystem` doesn't import `StatsSystem`. It emits a `CombatOccurred` event. Any system can subscribe. Remove `StatsSystem`? Nothing breaks.

## Quick Start

```bash
pip install -e .
python -m secs              # Run the grid world simulation
python -m secs --help       # See all options
python -m secs --seed 42    # Reproducible run
```

## The Core Concepts

### 1. Entities Are Just IDs

```python
from secs.core.entity import EntityManager

em = EntityManager()
creature = em.create()  # Returns an integer, e.g. 0
tree = em.create()      # Returns 1

em.is_alive(creature)   # True
em.destroy(creature)
em.is_alive(creature)   # False
```

Entity IDs use a **generational index** scheme. When an entity is destroyed and its ID slot is recycled, the generation counter increments — so stale references are detected automatically. See `secs/core/entity.py` for the full explanation.

### 2. Components Are Just Data

```python
from dataclasses import dataclass

@dataclass
class Position:
    x: int = 0
    y: int = 0

@dataclass
class Health:
    current: int = 10
    maximum: int = 10
```

No base class needed. No methods. Just fields. A component's job is to hold data for ONE aspect of an entity.

### 3. Systems Are Just Behavior

```python
from secs import System, Query

class MovementSystem(System):
    priority = 40  # Lower = runs first

    def process(self, world, dt):
        for row in world.query(Query(required=[Position, Velocity])):
            pos = row[Position]
            vel = row[Velocity]
            pos.x += vel.dx
            pos.y += vel.dy
```

One system processes ALL matching entities. This is the key difference from OOP, where each object updates itself.

### 4. Queries Find Entities by Shape

```python
# "Give me every entity with Position AND Velocity"
Query(required=[Position, Velocity])

# "Give me every entity with Health, but NOT Dead"
Query(required=[Health], excluded=[Dead])
```

Think of it like SQL: `SELECT * WHERE entity HAS Position AND entity HAS Velocity`. An entity's "type" is emergent from its component combination.

### 5. Events Decouple Systems

```python
from secs import Event
from dataclasses import dataclass

@dataclass
class EntityDied(Event):
    entity: int
    cause: str

# In CombatSystem:
world.events.emit(EntityDied(entity=target, cause="combat"))

# In StatsSystem:
for event in world.events.drain(EntityDied):
    death_count += 1
```

### 6. Prefabs Are Entity Templates

```python
from secs import Prefab

HERBIVORE = Prefab("Herbivore",
    lambda: Position(0, 0),
    lambda: Health(20, 20),
    lambda: Energy(100, 100, 1.5),
    lambda: Diet(DietType.HERBIVORE),
)

entity = HERBIVORE.spawn(world, Position=Position(5, 3))
```

In OOP you'd write `class Herbivore(Creature)`. In ECS, a herbivore is a component bundle.

### 7. The World Ties It Together

```python
from secs import World

world = World()
world.add_system(MovementSystem())
world.add_system(RenderSystem())
entity = world.spawn(Position(0, 0), Velocity(1, 0))
world.process()  # One tick: runs all systems, flushes events, cleans up
```

## The Grid World Simulation

The simulation is a 2D ecosystem demonstrating every ECS concept:

**Entities**: Herbivores (H), Predators (P), Plants (*), Rocks (#)

**Terrain**: Grass, Water (impassable), Sand (slow), Forest (slow + reduced vision), Rock (impassable)

### System Execution Order

Each tick, systems run in this order:

| Priority | System | What it does | Key ECS Concept |
|----------|--------|--------------|-----------------|
| 0 | AgingSystem | Increment age, kill old entities | Simplest system pattern |
| 10 | EnergySystem | Drain metabolism, starve at 0 | Death via component addition |
| 20 | PerceptionSystem | Populate visible entity lists | System-to-system data pipeline |
| 30 | DecisionSystem | AI: forage/flee/hunt/wander | Reads what PerceptionSystem wrote |
| 40 | MovementSystem | Apply velocity, check collisions | Grid resource interaction |
| 50 | CombatSystem | Predator vs prey resolution | Dynamic component addition (corpse → food) |
| 60 | FeedingSystem | Eat food, gain energy | Cross-entity interaction |
| 70 | ReproductionSystem | Spawn offspring via prefabs | Runtime entity creation |
| 80 | DecaySystem | Corpse countdown + cleanup | Entity lifecycle end |
| 90 | GrowthSystem | Regrow plants on grass | Periodic entity spawning |
| 100 | StatsSystem | Track populations via events | Event-driven system |
| 110 | RenderSystem | Terminal ANSI visualization | Read-only output system |

### Emergent Behavior

The simulation naturally produces predator-prey population dynamics:

1. Plants grow → Herbivores eat and reproduce → Herbivore population booms
2. More herbivores → Predators eat and reproduce → Predator population booms
3. Too many predators → Herbivores decline → Predators starve
4. Fewer predators → Herbivores recover → Cycle repeats

No system was designed for this — it emerges from simple rules interacting.

### Configuration

```
python -m secs [options]

--width 40          Grid width
--height 20         Grid height
--herbivores 20     Starting herbivore count
--predators 5       Starting predator count
--plants 30         Starting plant count
--rocks 15          Rock obstacles
--ticks 0           Max ticks (0 = infinite)
--speed 5           Ticks per second
--seed 42           Random seed
--no-color          Disable ANSI colors
--no-render         Run headless
--max-plants 60     Plant population cap
```

## Reading Guide

Read the source files in this order to learn ECS from the ground up:

1. **`secs/core/entity.py`** — Entities are just IDs (generational recycling)
2. **`secs/core/component.py`** — Components are just data (dict-of-dicts storage)
3. **`secs/core/query.py`** — Queries find entities by their component shape
4. **`secs/core/event.py`** — Events decouple systems (pub/sub + drain)
5. **`secs/core/system.py`** — Systems are behavior (priority-ordered processing)
6. **`secs/core/prefab.py`** — Prefabs are entity templates
7. **`secs/core/world.py`** — The World ties it all together (deferred destruction)
8. **`secs/examples/minimal.py`** — See the core in 20 lines
9. **`secs/examples/physics.py`** — Gravity + bouncing with 3 systems
10. **`secs/examples/events_demo.py`** — Event pub/sub in action
11. **`secs/sim/components.py`** — Real-world components for an ecosystem
12. **`secs/sim/events.py`** — Simulation events
13. **`secs/sim/prefabs.py`** — Entity templates (Herbivore, Predator, Plant, Rock)
14. **`secs/sim/terrain.py`** — Grid as a World resource (not everything is an entity)
15. **`secs/sim/systems/`** — Read each system file in priority order
16. **`secs/sim/setup.py`** — How the world is assembled
17. **`secs/sim/runner.py`** — The main loop

## Design Decisions

**Why dict-of-dicts for storage?** Production engines use archetype tables or sparse sets for cache performance. We use plain Python dicts because the data model is visible in a debugger, add/remove is trivial, and it's fast enough for teaching. The API would be identical with a fancier backend.

**Why generational entity IDs?** Without them, a destroyed entity's ID could be recycled and a stale reference would silently point to the wrong entity. Generational IDs detect this. See `secs/core/entity.py` for the full explanation.

**Why deferred entity destruction?** If a system destroys an entity while iterating, the collection changes mid-iteration — causing bugs. Deferred destruction queues removals until after all systems finish. See `secs/core/world.py`.

**Why is terrain a resource instead of entities?** A 40x25 grid is 1,000 tiles that never change. Making each tile an entity would waste overhead. Resources are for global singletons. See `secs/sim/terrain.py`.

**Why are events both push and pull?** Push (subscribe) is good for immediate side-effects like logging. Pull (drain) is good for batch processing. Both are useful in practice.

## Running Tests

```bash
pip install pytest
python -m pytest tests/ -v
```

## Project Structure

```
secs/
├── secs/
│   ├── core/           # ECS framework (entity, component, query, event, system, prefab, world)
│   ├── sim/            # Grid world simulation
│   │   ├── systems/    # 12 independent systems
│   │   ├── components.py, events.py, prefabs.py, terrain.py
│   │   ├── setup.py    # World assembly
│   │   └── runner.py   # CLI + main loop
│   └── examples/       # Standalone learning examples
├── tests/              # Unit + integration tests
├── pyproject.toml
└── README.md
```

## License

MIT
