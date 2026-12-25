#!/usr/bin/env python3
"""Unified Command-Line Interface for Chesticles Chess Coach.

Usage:
  python scripts/cli.py run --user <username> [--rival <rival>] [--months 3]
  python scripts/cli.py fetch --user <username> [--months 3]
  python scripts/cli.py analyze --user <username> [--depth 12]
  python scripts/cli.py setup-stockfish
"""

import argparse
import json
import sys
from pathlib import Path

# Add repo root and scripts dir to path
REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from config import load_config
from fetch import fetch_player_profile, fetch_player_stats, fetch_user_games, load_cached_games
from coach import run_coaching_analysis, print_coaching_summary, format_markdown_report
from engine import setup_stockfish


def cmd_fetch(args, cfg):
    username = cfg.get("username")
    if not username:
        print("[error] Please provide a username with --user or in player_profile.md / config.json", file=sys.stderr)
        sys.exit(1)

    print(f"=== Fetching Games from Chess.com for '{username}' ===")
    profile = fetch_player_profile(username)
    if not profile:
        sys.exit(1)

    stats = fetch_player_stats(username)
    if stats and "chess_rapid" in stats:
        rapid = stats["chess_rapid"].get("last", {}).get("rating")
        print(f"Current Rapid Rating: {rapid}")

    months = cfg.get("months", 3)
    games = fetch_user_games(username, months=months, force=args.force)

    rival = cfg.get("rival_username")
    if rival:
        print(f"\n=== Fetching Games for Rival: '{rival}' ===")
        fetch_user_games(rival, months=months, force=args.force)

    print(f"\n[done] Fetched and cached {len(games)} games.")
    return games


def cmd_analyze(args, cfg, games=None):
    username = cfg.get("username")
    if not username:
        print("[error] Please provide a username with --user or in player_profile.md / config.json", file=sys.stderr)
        sys.exit(1)

    if games is None:
        games = load_cached_games(username)
        if not games:
            print(f"[warning] No cached games found for '{username}'. Running fetch first...", file=sys.stderr)
            games = fetch_user_games(username, months=cfg.get("months", 3))

    if not games:
        print(f"[error] No games available to analyze for '{username}'.", file=sys.stderr)
        sys.exit(1)

    rival = cfg.get("rival_username")
    depth = cfg.get("depth", 12)
    sf_path = cfg.get("stockfish_path")
    limit_games = getattr(args, "limit", None)

    coach_data = run_coaching_analysis(
        games=games,
        username=username,
        rival=rival,
        depth=depth,
        stockfish_path=sf_path,
        limit_games=limit_games,
        blunder_threshold=cfg.get("blunder_threshold_cp", 300),
        mistake_threshold=cfg.get("mistake_threshold_cp", 150),
        time_class=cfg.get("time_class"),
    )

    # Print summary
    print_coaching_summary(coach_data)

    # Save reports
    reports_dir = REPO_ROOT / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    json_path = reports_dir / f"{username.lower()}_report.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(coach_data, f, indent=2)
    print(f"[report] Saved analysis data to: {json_path}")

    md_path = reports_dir / f"{username.lower()}_report.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(format_markdown_report(coach_data))
    print(f"[report] Saved coaching report to: {md_path}")

    return coach_data


def cmd_run(args, cfg):
    """Full end-to-end run: fetch latest games, analyze, and generate coaching report."""
    games = cmd_fetch(args, cfg)
    return cmd_analyze(args, cfg, games=games)


def main():
    parser = argparse.ArgumentParser(
        description="Chesticles: Personal Chess.com Game Coach & Blunder Analyzer",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command", help="Sub-commands")

    # Common args
    def add_common_args(p):
        p.add_argument("--user", help="Chess.com username")
        p.add_argument("--rival", help="Rival Chess.com username")
        p.add_argument("--months", type=int, help="Number of months to fetch (default: 3)")
        p.add_argument("--depth", type=int, help="Stockfish engine depth (default: 12)")
        p.add_argument("--time-class", choices=["rapid", "blitz", "bullet", "daily"], help="Filter games by time control")
        p.add_argument("--stockfish-path", help="Custom path to Stockfish binary")

    # Command: run (fetch + analyze + report)
    p_run = subparsers.add_parser("run", help="Fetch games, run blunder analysis, and generate coaching report")
    add_common_args(p_run)
    p_run.add_argument("--force", action="store_true", help="Force re-download of cached months")
    p_run.add_argument("--limit", type=int, help="Limit number of games to analyze (e.g. 20 for fast preview)")

    # Command: fetch
    p_fetch = subparsers.add_parser("fetch", help="Fetch games from Chess.com API")
    add_common_args(p_fetch)
    p_fetch.add_argument("--force", action="store_true", help="Force re-download of cached months")

    # Command: analyze
    p_analyze = subparsers.add_parser("analyze", help="Analyze cached games with Stockfish & classify blunders")
    add_common_args(p_analyze)
    p_analyze.add_argument("--limit", type=int, help="Limit number of games to analyze")

    # Command: setup-stockfish
    p_sf = subparsers.add_parser("setup-stockfish", help="Download official Stockfish binary if not installed")
    p_sf.add_argument("--force", action="store_true", help="Force re-download")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    if args.command == "setup-stockfish":
        setup_stockfish(force=args.force)
        return

    cfg = load_config(args)

    if args.command == "fetch":
        cmd_fetch(args, cfg)
    elif args.command == "analyze":
        cmd_analyze(args, cfg)
    elif args.command == "run":
        cmd_run(args, cfg)


if __name__ == "__main__":
    main()
