"""Simulation runner — CLI argument parsing and the main loop.

Run with::

    python -m secs
    python -m secs --help
    python -m secs --width 60 --height 30 --seed 42 --speed 10
"""

from __future__ import annotations

import argparse
import sys
import time

from secs.sim.setup import create_world
from secs.sim.systems.render import CLEAR_SCREEN


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="secs",
        description="Simple Entity Component System — Grid World Simulation",
    )
    p.add_argument("--width", type=int, default=40, help="Grid width (default: 40)")
    p.add_argument("--height", type=int, default=20, help="Grid height (default: 20)")
    p.add_argument("--herbivores", type=int, default=20, help="Starting herbivore count (default: 20)")
    p.add_argument("--predators", type=int, default=5, help="Starting predator count (default: 5)")
    p.add_argument("--plants", type=int, default=30, help="Starting plant count (default: 30)")
    p.add_argument("--rocks", type=int, default=15, help="Rock obstacles (default: 15)")
    p.add_argument("--ticks", type=int, default=0, help="Max ticks, 0=infinite (default: 0)")
    p.add_argument("--speed", type=float, default=5.0, help="Ticks per second (default: 5)")
    p.add_argument("--seed", type=int, default=None, help="Random seed for reproducibility")
    p.add_argument("--no-color", action="store_true", help="Disable ANSI colors")
    p.add_argument("--no-render", action="store_true", help="Run headless (for benchmarking)")
    p.add_argument("--max-plants", type=int, default=60, help="Max plant population (default: 60)")
    return p


def main(argv: list[str] | None = None) -> None:
    """Entry point for the simulation."""
    args = build_parser().parse_args(argv)

    world = create_world(
        width=args.width,
        height=args.height,
        herbivores=args.herbivores,
        predators=args.predators,
        plants=args.plants,
        rocks=args.rocks,
        seed=args.seed,
        use_color=not args.no_color,
        render=not args.no_render,
        max_plants=args.max_plants,
    )

    tick_duration = 1.0 / args.speed if args.speed > 0 else 0

    # Clear screen once at start
    if not args.no_render:
        sys.stdout.write(CLEAR_SCREEN)
        sys.stdout.flush()

    tick = 0
    try:
        while True:
            start = time.monotonic()
            world.process(dt=1.0)
            tick += 1

            if args.ticks > 0 and tick >= args.ticks:
                break

            # Check if all creatures are dead (simulation over)
            stats = world.get_resource("stats") if world.has_resource("stats") else None
            if stats is not None and stats.herbivore_count == 0 and stats.predator_count == 0:
                if not args.no_render:
                    print("\n All creatures have died. Simulation over.")
                break

            # Maintain tick rate
            elapsed = time.monotonic() - start
            sleep_time = tick_duration - elapsed
            if sleep_time > 0:
                time.sleep(sleep_time)

    except KeyboardInterrupt:
        pass

    if not args.no_render:
        print(f"\n Simulation ended after {tick} ticks.")


if __name__ == "__main__":
    main()
