"""Integration tests — run the full simulation and check invariants."""

from secs.sim.setup import create_world
from secs.sim.components import (
    Age, Dead, Diet, DietType, Energy, Health, Position, PlantGrowth,
)
from secs.sim.systems.stats import SimStats
from secs.core.query import Query


class TestSimulationRuns:
    def test_simulation_runs_without_crash(self):
        """The most basic test: can we run 50 ticks without errors?"""
        world = create_world(
            width=20, height=15, herbivores=10, predators=3,
            plants=15, rocks=5, seed=42, render=False,
        )
        for _ in range(50):
            world.process()

    def test_tick_counter_advances(self):
        world = create_world(
            width=10, height=10, herbivores=5, predators=2,
            plants=10, rocks=3, seed=1, render=False,
        )
        for _ in range(10):
            world.process()
        assert world.tick == 10

    def test_stats_resource_populated(self):
        world = create_world(
            width=20, height=15, herbivores=10, predators=3,
            plants=15, rocks=5, seed=42, render=False,
        )
        world.process()
        stats: SimStats = world.get_resource("stats")
        # Should have counted initial populations
        assert stats.herbivore_count + stats.predator_count > 0

    def test_entities_have_valid_positions(self):
        world = create_world(
            width=20, height=15, herbivores=10, predators=3,
            plants=15, rocks=5, seed=42, render=False,
        )
        grid = world.get_resource("grid")
        for _ in range(20):
            world.process()

        # All living entities should have positions within bounds
        for row in world.query(Query(required=[Position], excluded=[Dead])):
            pos = row[Position]
            assert 0 <= pos.x < grid.width, f"x={pos.x} out of bounds"
            assert 0 <= pos.y < grid.height, f"y={pos.y} out of bounds"


class TestPopulationDynamics:
    def test_herbivores_exist_initially(self):
        world = create_world(
            width=20, height=15, herbivores=10, predators=0,
            plants=20, rocks=0, seed=42, render=False,
        )
        world.process()
        stats: SimStats = world.get_resource("stats")
        assert stats.herbivore_count > 0

    def test_plants_regrow(self):
        """Plants should regrow over time (GrowthSystem)."""
        world = create_world(
            width=20, height=15, herbivores=0, predators=0,
            plants=5, rocks=0, seed=42, render=False, max_plants=30,
        )
        # Count initial plants
        initial = len(world.query(Query(required=[PlantGrowth])))
        # Run enough ticks for growth
        for _ in range(30):
            world.process()
        final = len(world.query(Query(required=[PlantGrowth])))
        assert final > initial, "Plants should have regrown"

    def test_creatures_age_and_die(self):
        """Entities should eventually die of old age."""
        world = create_world(
            width=20, height=15, herbivores=5, predators=0,
            plants=50, rocks=0, seed=42, render=False,
        )
        # Run for many ticks (past max herbivore lifespan of 200)
        for _ in range(250):
            world.process()
        stats: SimStats = world.get_resource("stats")
        assert stats.total_deaths > 0, "Some entities should have died"

    def test_energy_drains_over_time(self):
        """Energy should decrease each tick."""
        world = create_world(
            width=20, height=15, herbivores=1, predators=0,
            plants=0, rocks=0, seed=42, render=False,
        )
        # Find the herbivore
        query = Query(required=[Energy, Diet])
        rows = list(world.query(query))
        assert len(rows) == 1
        initial_energy = rows[0][Energy].current

        world.process()

        rows = list(world.query(Query(required=[Energy, Diet], excluded=[Dead])))
        if rows:  # Might have died
            assert rows[0][Energy].current < initial_energy


class TestDeathAndDecay:
    def test_dead_entities_get_cleaned_up(self):
        """Dead entities should eventually be removed by DecaySystem."""
        world = create_world(
            width=20, height=15, herbivores=5, predators=0,
            plants=0, rocks=0, seed=42, render=False,
        )
        # Run until some die of starvation (no food!)
        for _ in range(100):
            world.process()
        stats = world.get_resource("stats")
        # With no food, creatures should have died of starvation
        assert stats.total_deaths > 0, "Some entities should have died"
        # Dead entities without Decaying should be cleaned up immediately,
        # so the dead count from Dead query should be 0 (all cleaned up)
        dead_query = Query(required=[Dead])
        dead_count = len(world.query(dead_query))
        assert dead_count == 0, "All dead entities should have been cleaned up"


class TestExamples:
    def test_minimal_example_runs(self):
        """The minimal example should run without errors."""
        from secs.examples.minimal import main
        main()

    def test_physics_example_runs(self):
        """The physics example should run without errors."""
        from secs.examples.physics import main
        main()

    def test_events_example_runs(self):
        """The events example should run without errors."""
        from secs.examples.events_demo import main
        main()
