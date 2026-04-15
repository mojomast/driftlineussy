"""Curses-based display for DRIFTLINE."""

from __future__ import annotations

import curses
from typing import Optional

from driftline.archipelago import Archipelago, Island
from driftline.phylogeny import Phylogeny
from driftline.species import Species, TRAIT_NAMES, TRAIT_SHORT, TRAIT_DISPLAY
from driftline.scoring import calculate_score


# Color pair constants
COLOR_TITLE = 1
COLOR_HEADER = 2
COLOR_ISLAND = 3
COLOR_SPECIES = 4
COLOR_EVENT = 5
COLOR_HIGHLIGHT = 6
COLOR_DIM = 7
COLOR_GOOD = 8
COLOR_BAD = 9


def init_colors():
    """Initialize color pairs for curses."""
    curses.init_pair(COLOR_TITLE, curses.COLOR_CYAN, curses.COLOR_BLACK)
    curses.init_pair(COLOR_HEADER, curses.COLOR_YELLOW, curses.COLOR_BLACK)
    curses.init_pair(COLOR_ISLAND, curses.COLOR_GREEN, curses.COLOR_BLACK)
    curses.init_pair(COLOR_SPECIES, curses.COLOR_WHITE, curses.COLOR_BLACK)
    curses.init_pair(COLOR_EVENT, curses.COLOR_RED, curses.COLOR_BLACK)
    curses.init_pair(COLOR_HIGHLIGHT, curses.COLOR_BLACK, curses.COLOR_CYAN)
    curses.init_pair(COLOR_DIM, curses.COLOR_BLACK, curses.COLOR_WHITE)
    curses.init_pair(COLOR_GOOD, curses.COLOR_GREEN, curses.COLOR_BLACK)
    curses.init_pair(COLOR_BAD, curses.COLOR_RED, curses.COLOR_BLACK)


class Display:
    """Manages the curses display for DRIFTLINE."""

    def __init__(self, stdscr):
        self.stdscr = stdscr
        self.height = 0
        self.width = 0
        self.scroll_offset = 0
        self.messages: list[str] = []

    def setup(self):
        """Initialize display."""
        curses.curs_set(0)  # Hide cursor
        self.stdscr.clear()
        self.stdscr.keypad(True)
        curses.noecho()
        try:
            init_colors()
        except curses.error:
            pass  # Color might not be available
        self.refresh_size()

    def refresh_size(self):
        self.height, self.width = self.stdscr.getmaxyx()

    def add_message(self, msg: str):
        """Add a message to the message log."""
        self.messages.append(msg)
        if len(self.messages) > 200:
            self.messages = self.messages[-200:]

    def clear(self):
        self.stdscr.clear()

    def refresh(self):
        self.stdscr.refresh()

    def draw_main(self, phylogeny: Phylogeny, archipelago: Archipelago, generation: int, score: int):
        """Draw the main game view."""
        self.refresh_size()
        self.clear()

        y = 0

        # Title bar
        title = f" DRIFTLINE — Generation {generation} — Score: {score} "
        try:
            self.stdscr.addstr(y, 0, title.ljust(self.width), curses.color_pair(COLOR_TITLE) | curses.A_BOLD)
        except curses.error:
            pass
        y += 1

        # Separator
        try:
            self.stdscr.addstr(y, 0, "─" * self.width)
        except curses.error:
            pass
        y += 1

        # Archipelago map
        try:
            self.stdscr.addstr(y, 0, "ARCHIPELAGO MAP", curses.color_pair(COLOR_HEADER) | curses.A_BOLD)
        except curses.error:
            pass
        y += 1

        y = self._draw_map(y, archipelago, phylogeny)

        y += 1

        # Species list
        try:
            self.stdscr.addstr(y, 0, "SPECIES TREE", curses.color_pair(COLOR_HEADER) | curses.A_BOLD)
        except curses.error:
            pass
        y += 1

        tree_lines = phylogeny.tree_string().split("\n")
        for line in tree_lines:
            if y >= self.height - 6:
                break
            try:
                if "★" in line:
                    self.stdscr.addstr(y, 0, line[:self.width - 1])
                elif "✗" in line:
                    self.stdscr.addstr(y, 0, line[:self.width - 1], curses.color_pair(COLOR_BAD))
                else:
                    self.stdscr.addstr(y, 0, line[:self.width - 1], curses.color_pair(COLOR_DIM))
            except curses.error:
                pass
            y += 1

        # Trait display for living species
        y += 1
        if y < self.height - 6:
            try:
                self.stdscr.addstr(y, 0, "SPECIES DETAILS", curses.color_pair(COLOR_HEADER) | curses.A_BOLD)
            except curses.error:
                pass
            y += 1
            for sp in phylogeny.living_species()[:8]:
                if y >= self.height - 6:
                    break
                island = archipelago.get(sp.island_id) if sp.island_id is not None else None
                island_name = island.name if island else "???"
                trait_str = " ".join(
                    f"{TRAIT_SHORT[t]}:{sp.traits.get(t):.1f}" for t in TRAIT_NAMES
                )
                line = f"  {sp.name:12s} [{island_name:12s}] pop:{sp.population:4d} MP:{sp.mutation_points:.0f} | {trait_str}"
                try:
                    self.stdscr.addstr(y, 0, line[:self.width - 1])
                except curses.error:
                    pass
                y += 1

        # Message log at bottom
        self._draw_messages()

        # Controls bar
        self._draw_controls()

        self.refresh()

    def _draw_map(self, start_y: int, archipelago: Archipelago, phylogeny: Phylogeny) -> int:
        """Draw the ASCII archipelago map."""
        y = start_y
        islands = archipelago.all_islands()

        if not islands:
            return y

        # Normalize positions to fit display
        min_x = min(i.x for i in islands)
        max_x = max(i.x for i in islands)
        min_y_pos = min(i.y for i in islands)
        max_y_pos = max(i.y for i in islands)

        x_range = max(max_x - min_x, 1.0)
        y_range = max(max_y_pos - min_y_pos, 1.0)

        map_width = min(self.width - 20, 60)
        map_height = min(8, self.height - y - 10)

        # Draw connections first
        drawn_connections = set()
        for island in islands:
            for conn_id in island.connections:
                key = (min(island.id, conn_id), max(island.id, conn_id))
                if key in drawn_connections:
                    continue
                drawn_connections.add(key)

                other = archipelago.get(conn_id)
                if other is None:
                    continue

                ax = int((island.x - min_x) / x_range * map_width) + 5
                ay = int((island.y - min_y_pos) / y_range * map_height)
                bx = int((other.x - min_x) / x_range * map_width) + 5
                by = int((other.y - min_y_pos) / y_range * map_height)

                # Simple line: just draw -- between approximate positions
                line_y = y + (ay + by) // 2
                start_x = min(ax, bx)
                end_x = max(ax, bx)
                if start_x != end_x and 0 <= line_y < self.height:
                    try:
                        self.stdscr.addstr(line_y, start_x, "-" * (end_x - start_x), curses.color_pair(COLOR_DIM))
                    except curses.error:
                        pass

        # Draw island labels
        positions = {}
        for island in islands:
            px = int((island.x - min_x) / x_range * map_width) + 2
            py = int((island.y - min_y_pos) / y_range * map_height)

            # Count species on this island
            alive_count = len([
                sid for sid in island.species_ids
                if phylogeny.get(sid) and phylogeny.get(sid).alive
            ])
            label = f"[{island.name} ({alive_count})]"

            actual_y = y + py
            if 0 <= actual_y < self.height and 0 <= px < self.width - len(label):
                try:
                    self.stdscr.addstr(actual_y, px, label, curses.color_pair(COLOR_ISLAND))
                except curses.error:
                    pass
            positions[island.id] = (px, actual_y)

        # Return Y after map
        return y + map_height + 1

    def _draw_messages(self):
        """Draw recent messages at the bottom of the screen."""
        msg_height = min(4, len(self.messages))
        if msg_height == 0:
            return

        start_y = self.height - 5 - msg_height
        recent = self.messages[-msg_height:]

        for i, msg in enumerate(recent):
            try:
                if "☠" in msg or "EXTINCT" in msg:
                    self.stdscr.addstr(start_y + i, 0, msg[:self.width - 1], curses.color_pair(COLOR_BAD))
                elif "🌊" in msg or "CONVERGENCE" in msg or "🌸" in msg:
                    self.stdscr.addstr(start_y + i, 0, msg[:self.width - 1], curses.color_pair(COLOR_GOOD))
                elif "⚡" in msg or "EVENT" in msg:
                    self.stdscr.addstr(start_y + i, 0, msg[:self.width - 1], curses.color_pair(COLOR_EVENT))
                else:
                    self.stdscr.addstr(start_y + i, 0, msg[:self.width - 1])
            except curses.error:
                pass

    def _draw_controls(self):
        """Draw the controls bar at the very bottom."""
        controls = "[1-9]Select [A]llocate [C]olonize [V]Island [T]ree [S]ave [N]extGen [Q]uit"
        try:
            self.stdscr.addstr(self.height - 1, 0, controls[:self.width - 1], curses.color_pair(COLOR_TITLE))
        except curses.error:
            pass

    def draw_trait_allocation(self, species: Species) -> str:
        """Interactive trait allocation screen. Returns the trait name selected or ''."""
        self.refresh_size()
        self.clear()

        y = 0
        try:
            self.stdscr.addstr(y, 0, f"ALLOCATE MUTATION POINTS — {species.name}", curses.color_pair(COLOR_TITLE) | curses.A_BOLD)
        except curses.error:
            pass
        y += 1
        try:
            self.stdscr.addstr(y, 0, f"Available MP: {species.mutation_points:.1f}  (1 MP = 0.5 trait points)", curses.color_pair(COLOR_HEADER))
        except curses.error:
            pass
        y += 2

        trait_list = list(TRAIT_NAMES)
        for i, trait_name in enumerate(trait_list):
            val = species.traits.get(trait_name)
            bar_len = int(val)
            bar = "█" * bar_len + "░" * (10 - bar_len)
            line = f"  [{i+1}] {TRAIT_DISPLAY[trait_name]:12s} [{bar}] {val:.1f}"
            color = curses.color_pair(COLOR_SPECIES)
            try:
                self.stdscr.addstr(y + i, 0, line, color)
            except curses.error:
                pass

        y += len(trait_list) + 1
        try:
            self.stdscr.addstr(y, 0, "Press [1-6] to add 1 MP to trait, [D]one, [Q] cancel", curses.color_pair(COLOR_HEADER))
        except curses.error:
            pass

        self.refresh()

        # Input loop
        while True:
            key = self.stdscr.getch()
            if key == ord('q') or key == ord('Q') or key == 27:  # ESC
                return ''
            if key == ord('d') or key == ord('D'):
                return 'done'
            if ord('1') <= key <= ord('6'):
                idx = key - ord('1')
                if idx < len(trait_list):
                    return trait_list[idx]

        return ''

    def draw_colonization(self, species: Species, archipelago: Archipelago) -> Optional[int]:
        """Show colonization target selection. Returns island ID or None."""
        self.refresh_size()
        self.clear()

        y = 0
        try:
            self.stdscr.addstr(y, 0, f"COLONIZATION — {species.name}", curses.color_pair(COLOR_TITLE) | curses.A_BOLD)
        except curses.error:
            pass
        y += 1

        if species.island_id is None:
            try:
                self.stdscr.addstr(y, 0, "No home island!", curses.color_pair(COLOR_BAD))
            except curses.error:
                pass
            self.refresh()
            self.stdscr.getch()
            return None

        source = archipelago.get(species.island_id)
        if source is None:
            return None

        # Find connected islands that don't have this species
        targets = []
        for conn_id in source.connections:
            target = archipelago.get(conn_id)
            if target and species.id not in target.species_ids:
                targets.append(target)

        if not targets:
            try:
                self.stdscr.addstr(y, 0, "No available targets for colonization!", curses.color_pair(COLOR_BAD))
            except curses.error:
                pass
            self.refresh()
            self.stdscr.getch()
            return None

        for i, target in enumerate(targets):
            from driftline.population import colonization_success_chance
            chance = colonization_success_chance(species, source, target)
            line = f"  [{i+1}] {target.name} — Area:{target.area:.1f} Distance:{target.distance:.1f} Success:{chance:.0%}"
            try:
                self.stdscr.addstr(y, 0, line)
            except curses.error:
                pass
            y += 1

        y += 1
        try:
            self.stdscr.addstr(y, 0, f"Press [1-{len(targets)}] to colonize, [Q] cancel", curses.color_pair(COLOR_HEADER))
        except curses.error:
            pass

        self.refresh()

        while True:
            key = self.stdscr.getch()
            if key == ord('q') or key == ord('Q') or key == 27:
                return None
            if ord('1') <= key <= ord(str(min(9, len(targets)))):
                idx = key - ord('1')
                if idx < len(targets):
                    return targets[idx].id

        return None

    def draw_island_detail(self, island: Island, phylogeny: Phylogeny) -> None:
        """Show detailed island information."""
        self.refresh_size()
        self.clear()

        y = 0
        try:
            self.stdscr.addstr(y, 0, f"ISLAND DETAIL — {island.name}", curses.color_pair(COLOR_TITLE) | curses.A_BOLD)
        except curses.error:
            pass
        y += 1

        info = [
            f"  Area: {island.area:.1f}  Distance: {island.distance:.1f}",
            f"  Carrying Capacity: {island.effective_capacity()}",
            f"  Immigration Rate: {island.immigration_rate():.3f}",
            f"  Extinction Rate: {island.extinction_rate():.3f}",
            f"  Niche: Temp={island.niche.temperature:.1f} Humid={island.niche.humidity:.1f} Food={island.niche.food:.1f} Pred={island.niche.predation:.1f}",
            f"  Connected to: {', '.join(arch.name for arch in [archipelago.get(c) for c in island.connections] if arch)}",
        ]

        # Avoid referencing `archipelago` variable which doesn't exist here
        # Fix: use island.connections to look up names
        # Actually let's fix this properly:
        info[5] = f"  Connections: {len(island.connections)} islands"

        for line in info:
            try:
                self.stdscr.addstr(y, 0, line)
            except curses.error:
                pass
            y += 1

        y += 1
        try:
            self.stdscr.addstr(y, 0, "SPECIES PRESENT:", curses.color_pair(COLOR_HEADER))
        except curses.error:
            pass
        y += 1

        for sid in island.species_ids:
            sp = phylogeny.get(sid)
            if sp and sp.alive:
                line = f"  {sp.name} — pop:{sp.population} MP:{sp.mutation_points:.0f}"
                trait_str = " ".join(f"{TRAIT_SHORT[t]}:{sp.traits.get(t):.1f}" for t in TRAIT_NAMES)
                try:
                    self.stdscr.addstr(y, 0, f"    {line}")
                except curses.error:
                    pass
                y += 1
                if y < self.height - 2:
                    try:
                        self.stdscr.addstr(y, 0, f"    {trait_str}")
                    except curses.error:
                        pass
                    y += 1

        y += 1
        try:
            self.stdscr.addstr(min(y, self.height - 2), 0, "Press any key to return", curses.color_pair(COLOR_DIM))
        except curses.error:
            pass

        self.refresh()
        self.stdscr.getch()

    def draw_game_over(self, score: int, generation: int, phylogeny: Phylogeny):
        """Draw the game over screen."""
        self.refresh_size()
        self.clear()

        lines = [
            ("╔══════════════════════════════════════════╗", curses.color_pair(COLOR_EVENT) | curses.A_BOLD),
            ("║      MASS EXTINCTION — GAME OVER         ║", curses.color_pair(COLOR_EVENT) | curses.A_BOLD),
            ("╚══════════════════════════════════════════╝", curses.color_pair(COLOR_EVENT) | curses.A_BOLD),
            ("", 0),
            (f"  Final Score: {score}", curses.color_pair(COLOR_TITLE) | curses.A_BOLD),
            (f"  Survived {generation} generations", 0),
            (f"  Living species: {len(phylogeny.living_species())}", 0),
            (f"  Total species evolved: {len(phylogeny.species)}", 0),
            ("", 0),
            ("  Your phylogenetic tree:", curses.color_pair(COLOR_HEADER)),
        ]

        y = max(0, (self.height - 20) // 2)
        for text, color in lines:
            if y < self.height:
                try:
                    self.stdscr.addstr(y, (self.width - 44) // 2, text, color)
                except curses.error:
                    pass
            y += 1

        tree_lines = phylogeny.tree_string().split("\n")
        for line in tree_lines[:8]:
            if y < self.height - 2:
                try:
                    self.stdscr.addstr(y, (self.width - 44) // 2 + 2, line[:40])
                except curses.error:
                    pass
                y += 1

        y += 1
        if y < self.height:
            try:
                self.stdscr.addstr(y, (self.width - 30) // 2, "Press any key to exit", curses.color_pair(COLOR_DIM))
            except curses.error:
                pass

        self.refresh()
        self.stdscr.getch()

    def get_key(self) -> int:
        """Get a single keypress."""
        return self.stdscr.getch()
