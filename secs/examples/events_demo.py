"""Events example — decoupled communication between systems.

Run with: python -m secs.examples.events_demo

Demonstrates the EventBus:
- DamageSystem deals damage and emits DamageEvent.
- DeathSystem listens for entities with 0 health and emits DeathEvent.
- LogSystem subscribes to both events and prints them.

No system imports or calls another.  They communicate entirely through
events.  You could remove LogSystem and the simulation would still work.
You could add a SoundSystem that subscribes to DeathEvent without
touching any existing code.
"""

from dataclasses import dataclass
from secs import World, System, Query, Event


# -- Components --

@dataclass
class Health:
    current: int = 10
    maximum: int = 10


@dataclass
class Name:
    value: str = "Unknown"


@dataclass
class Dead:
    pass


# -- Events --

@dataclass
class DamageEvent(Event):
    target: int = 0
    amount: int = 0


@dataclass
class DeathEvent(Event):
    entity: int = 0
    name: str = ""


# -- Systems --

class DamageSystem(System):
    """Deal 3 damage to every living entity each tick.  Emits DamageEvent."""
    priority = 0

    def process(self, world: World, dt: float) -> None:
        for row in world.query(Query(required=[Health, Name], excluded=[Dead])):
            health = row[Health]
            damage = 3
            health.current -= damage
            world.events.emit(DamageEvent(target=row.entity, amount=damage))


class DeathSystem(System):
    """Mark entities with 0 health as Dead.  Emits DeathEvent."""
    priority = 10

    def process(self, world: World, dt: float) -> None:
        for row in world.query(Query(required=[Health, Name], excluded=[Dead])):
            if row[Health].current <= 0:
                world.add_component(row.entity, Dead())
                name = row[Name].value
                world.events.emit(DeathEvent(entity=row.entity, name=name))


class LogSystem(System):
    """Subscribe to events and print them.  Pure output, no data changes."""
    priority = 100

    def process(self, world: World, dt: float) -> None:
        # Pull mode: drain all events of each type
        for event in world.events.drain(DamageEvent):
            name_comp = world.get_component(event.target, Name)
            name = name_comp.value if name_comp else "???"
            print(f"  [LOG] {name} took {event.amount} damage")

        for event in world.events.drain(DeathEvent):
            print(f"  [LOG] {event.name} has died!")


def main():
    world = World()
    world.add_system(DamageSystem())
    world.add_system(DeathSystem())
    world.add_system(LogSystem())

    world.spawn(Health(10, 10), Name("Alice"))
    world.spawn(Health(7, 10), Name("Bob"))
    world.spawn(Health(4, 10), Name("Charlie"))

    for tick in range(5):
        print(f"\n--- Tick {tick + 1} ---")
        world.process()


if __name__ == "__main__":
    main()
