"""RenderSystem — terminal visualization with ANSI colors.

==========================================================================
TEACHING POINT: A read-only system with side effects (screen output).
==========================================================================

RenderSystem doesn't modify any components.  It only reads Position,
Appearance, and the Grid resource, then produces a visual representation
on the terminal.  This is a common pattern for "output" systems: they
consume data without changing it.

The system builds the entire frame as a string buffer, then writes it
in a single ``sys.stdout.write()`` call.  This prevents flicker that
would occur if we printed line by line.

This system is optional — you can remove it entirely (or replace it
with a GUI renderer) and the simulation keeps running.  That's the
beauty of ECS: systems are pluggable.
"""

from __future__ import annotations

import shutil
import sys
from secs.core.system import System
from secs.core.query import Query
from secs.sim.components import Appearance, Dead, Position
from secs.sim.terrain import Grid, TERRAIN_DISPLAY
from secs.sim.systems.stats import SimStats

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from secs.core.world import World


# ANSI color codes
COLORS = {
    "black": "\033[30m",
    "red": "\033[31m",
    "green": "\033[32m",
    "yellow": "\033[33m",
    "blue": "\033[34m",
    "magenta": "\033[35m",
    "cyan": "\033[36m",
    "white": "\033[37m",
    "bright_black": "\033[90m",
    "bright_red": "\033[91m",
    "bright_green": "\033[92m",
    "bright_yellow": "\033[93m",
    "bright_blue": "\033[94m",
    "bright_magenta": "\033[95m",
    "bright_cyan": "\033[96m",
    "bright_white": "\033[97m",
}
RESET = "\033[0m"
CLEAR_SCREEN = "\033[2J"
CURSOR_HOME = "\033[H"


class RenderSystem(System):
    """Draw the grid world to the terminal."""

    priority = 110

    def __init__(self, use_color: bool = True) -> None:
        self._use_color = use_color

    def process(self, world: World, dt: float) -> None:
        grid: Grid | None = world.get_resource("grid") if world.has_resource("grid") else None
        if grid is None:
            return

        stats: SimStats | None = (
            world.get_resource("stats") if world.has_resource("stats") else None
        )

        # Build entity overlay: position -> (char, color)
        overlay: dict[tuple[int, int], tuple[str, str]] = {}
        entity_query = Query(required=[Position, Appearance], excluded=[Dead])
        for row in world.query(entity_query):
            pos = row[Position]
            app = row[Appearance]
            key = (pos.x, pos.y)
            # Later entities overwrite earlier ones (predators over plants, etc.)
            # Prioritize by char: creatures over plants over terrain
            existing = overlay.get(key)
            if existing is None or _render_priority(app.char) > _render_priority(existing[0]):
                overlay[key] = (app.char, app.color)

        # Also show dead entities (corpses) with Dead marker
        dead_query = Query(required=[Position, Appearance, Dead])
        for row in world.query(dead_query):
            pos = row[Position]
            app = row[Appearance]
            key = (pos.x, pos.y)
            if key not in overlay:
                overlay[key] = (app.char, app.color)

        # Build the frame
        buf: list[str] = []
        buf.append(CURSOR_HOME)

        # Header
        header = f" Tick: {world.tick}"
        if stats is not None:
            header += (
                f"  |  H: {stats.herbivore_count}"
                f"  P: {stats.predator_count}"
                f"  *: {stats.plant_count}"
            )
        buf.append(header + "\n")
        buf.append(" " + "-" * (grid.width * 2 - 1) + "\n")

        # Grid rows
        for y in range(grid.height):
            buf.append(" ")
            for x in range(grid.width):
                key = (x, y)
                if key in overlay:
                    char, color = overlay[key]
                    if self._use_color:
                        buf.append(f"{COLORS.get(color, '')}{char}{RESET}")
                    else:
                        buf.append(char)
                else:
                    terrain = grid.get(x, y)
                    char, color = TERRAIN_DISPLAY.get(terrain, ("?", "white"))
                    if self._use_color:
                        buf.append(f"{COLORS.get(color, '')}{char}{RESET}")
                    else:
                        buf.append(char)
                if x < grid.width - 1:
                    buf.append(" ")
            buf.append("\n")

        buf.append(" " + "-" * (grid.width * 2 - 1) + "\n")

        # Stats footer
        if stats is not None:
            buf.append(
                f" Births: {stats.total_births}"
                f"  Deaths: {stats.total_deaths}"
            )
            causes = ", ".join(f"{k}: {v}" for k, v in sorted(stats.deaths_by_cause.items()))
            if causes:
                buf.append(f"  ({causes})")
            buf.append("\n")

        # Legend
        buf.append(" .=Grass ~=Water #=Rock ^=Forest :=Sand")
        buf.append("  H=Herbivore P=Predator *=Plant x=Corpse\n")
        buf.append(" Ctrl+C to quit\n")

        # Write in one shot to prevent flicker
        sys.stdout.write("".join(buf))
        sys.stdout.flush()


def _render_priority(char: str) -> int:
    """Higher priority chars render on top."""
    if char in ("P",):
        return 3
    if char in ("H",):
        return 2
    if char in ("x",):
        return 1
    if char in ("*",):
        return 0
    return -1
