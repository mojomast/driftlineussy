"""CLI entry point for DRIFTLINE."""

from __future__ import annotations

import argparse
import curses
import sys
from typing import Optional

from driftline.game import Game
from driftline.display import Display
from driftline.species import TRAIT_NAMES, TRAIT_DISPLAY
from driftline.save_load import save_game, load_game


def parse_args(argv=None) -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        prog="driftline",
        description="DRIFTLINE — Archipelago Adaptive Radiation Roguelike",
    )
    parser.add_argument(
        "--load",
        metavar="FILE",
        help="Load a saved game from FILE",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for world generation",
    )
    parser.add_argument(
        "--islands",
        type=int,
        default=6,
        help="Number of islands (5-8, default: 6)",
    )
    return parser.parse_args(argv)


def run_game(stdscr, game: Game) -> None:
    """Main game loop with curses display."""
    display = Display(stdscr)
    display.setup()

    if not game.game_over and game.generation == 0:
        display.add_message("Welcome to DRIFTLINE!")
        display.add_message("Manage your phylogenetic tree across the archipelago.")

    while not game.game_over:
        # Draw main view
        display.draw_main(
            game.phylogeny,
            game.archipelago,
            game.generation,
            game.score,
        )

        # Get input
        key = display.get_key()

        if key == ord('q') or key == ord('Q'):
            # Confirm quit
            display.clear()
            try:
                stdscr.addstr(0, 0, "Really quit? [Y/N]", curses.color_pair(5) | curses.A_BOLD)
            except curses.error:
                pass
            display.refresh()
            confirm = display.get_key()
            if confirm in (ord('y'), ord('Y')):
                break

        elif key == ord('n') or key == ord('N'):
            # Next generation
            messages = game.next_generation()
            for msg in messages:
                display.add_message(msg)

        elif key == ord('s') or key == ord('S'):
            # Save game
            filename = f"driftline_gen{game.generation}.sav"
            save_game(filename, game.phylogeny, game.archipelago, game.generation, game.seed)
            display.add_message(f"💾 Game saved to {filename}")

        elif key == ord('t') or key == ord('T'):
            # View full phylogenetic tree
            display.clear()
            tree = game.phylogeny.tree_string()
            lines = tree.split("\n")
            for i, line in enumerate(lines):
                if i >= display.height - 2:
                    break
                try:
                    stdscr.addstr(i, 0, line[:display.width - 1])
                except curses.error:
                    pass
            try:
                stdscr.addstr(display.height - 1, 0, "Press any key to return", curses.color_pair(7))
            except curses.error:
                pass
            display.refresh()
            display.get_key()

        elif key == ord('v') or key == ord('V'):
            # View island details — select island
            display.clear()
            try:
                stdscr.addstr(0, 0, "Select island:", curses.color_pair(2) | curses.A_BOLD)
            except curses.error:
                pass
            islands = game.archipelago.all_islands()
            for i, island in enumerate(islands):
                line = f"  [{i+1}] {island.name} (Area:{island.area:.1f})"
                try:
                    stdscr.addstr(i + 1, 0, line)
                except curses.error:
                    pass
            try:
                stdscr.addstr(len(islands) + 2, 0, "Press [1-9] or [Q] cancel")
            except curses.error:
                pass
            display.refresh()

            ikey = display.get_key()
            if ord('1') <= ikey <= ord('9'):
                idx = ikey - ord('1')
                if idx < len(islands):
                    display.draw_island_detail(islands[idx], game.phylogeny)

        elif key == ord('a') or key == ord('A'):
            # Allocate mutation points
            if game.selected_species_id is not None:
                sp = game.phylogeny.get(game.selected_species_id)
                if sp and sp.alive:
                    while True:
                        trait_name = display.draw_trait_allocation(sp)
                        if trait_name == '' or trait_name == 'done':
                            break
                        if trait_name in TRAIT_NAMES:
                            success, msg = game.allocate_mutation_points(
                                game.selected_species_id, trait_name, 1.0
                            )
                            display.add_message(msg)
                            if not success:
                                break

        elif key == ord('c') or key == ord('C'):
            # Colonization
            if game.selected_species_id is not None:
                sp = game.phylogeny.get(game.selected_species_id)
                if sp and sp.alive:
                    target_id = display.draw_colonization(sp, game.archipelago)
                    if target_id is not None:
                        success, msg = game.colonize(game.selected_species_id, target_id)
                        display.add_message(msg)

        elif ord('1') <= key <= ord('9'):
            # Select species by number
            living = game.phylogeny.living_species()
            idx = key - ord('1')
            if idx < len(living):
                game.selected_species_id = living[idx].id
                sp = living[idx]
                display.add_message(f"Selected: {sp.name}")

    # Game over
    if game.game_over:
        display.draw_game_over(game.score, game.generation, game.phylogeny)


def main(argv=None) -> None:
    """Main entry point."""
    args = parse_args(argv)

    # Load or create game
    if args.load:
        result = load_game(args.load)
        if result is None:
            print(f"Error: Could not load game from {args.load}", file=sys.stderr)
            sys.exit(1)
        phylogeny, archipelago, generation, seed = result
        game = Game(seed=seed)
        game.generation = generation
        game.phylogeny = phylogeny
        game.archipelago = archipelago
    else:
        game = Game(seed=args.seed)
        game.new_game(num_islands=max(5, min(8, args.islands)))

    # Run with curses
    try:
        curses.wrapper(run_game, game)
    except KeyboardInterrupt:
        print("\nGame interrupted. Thanks for playing DRIFTLINE!")


if __name__ == "__main__":
    main()
