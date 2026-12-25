"""Chess.com Public API game & profile fetcher.

Pulls game archives, ratings, and stats directly from the official Chess.com Published Data API.
Caches monthly archives locally so repeated analyses are fast and respect rate limits.
"""

import argparse
import datetime
import glob
import json
import os
import sys
import time
from pathlib import Path
import requests

try:
    from .config import REPO_ROOT, load_config
except ImportError:
    try:
        from config import REPO_ROOT, load_config
    except ImportError:
        from scripts.config import REPO_ROOT, load_config

CHESS_COM_API = "https://api.chess.com/pub"
USER_AGENT = "ChesticlesChessCoach/1.0 (open-source Chess.com game coach)"


def get_headers():
    return {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }


def fetch_player_profile(username):
    """Fetches public profile data for a Chess.com user."""
    url = f"{CHESS_COM_API}/player/{username.lower()}"
    try:
        resp = requests.get(url, headers=get_headers(), timeout=15)
        if resp.status_code == 200:
            return resp.json()
        elif resp.status_code == 404:
            print(f"[error] Chess.com user '{username}' was not found (404).", file=sys.stderr)
            return None
        else:
            print(f"[error] Chess.com API returned HTTP {resp.status_code} for user '{username}'.", file=sys.stderr)
            return None
    except requests.RequestException as e:
        print(f"[error] Network error while fetching profile for '{username}': {e}", file=sys.stderr)
        return None


def fetch_player_stats(username):
    """Fetches current ratings and records across game types."""
    url = f"{CHESS_COM_API}/player/{username.lower()}/stats"
    try:
        resp = requests.get(url, headers=get_headers(), timeout=15)
        if resp.status_code == 200:
            return resp.json()
        return None
    except requests.RequestException:
        return None


def fetch_archives_list(username):
    """Gets list of monthly archive URLs available for user."""
    url = f"{CHESS_COM_API}/player/{username.lower()}/games/archives"
    try:
        resp = requests.get(url, headers=get_headers(), timeout=15)
        if resp.status_code == 200:
            return resp.json().get("archives", [])
        return []
    except requests.RequestException as e:
        print(f"[error] Failed to fetch archives list for '{username}': {e}", file=sys.stderr)
        return []


def fetch_month_games(archive_url, cache_path=None, force=False):
    """Downloads games for a specific month, using local cache if available."""
    now_str = datetime.datetime.now().strftime("%Y/%m")
    is_current_month = archive_url.endswith(now_str)

    if cache_path and os.path.isfile(cache_path) and not force and not is_current_month:
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("games", [])
        except Exception:
            pass

    try:
        resp = requests.get(archive_url, headers=get_headers(), timeout=20)
        if resp.status_code == 200:
            data = resp.json()
            games = data.get("games", [])
            if cache_path:
                os.makedirs(os.path.dirname(cache_path), exist_ok=True)
                with open(cache_path, "w", encoding="utf-8") as f:
                    json.dump(data, f)
            return games
        else:
            print(f"[warning] Failed to fetch {archive_url}: HTTP {resp.status_code}", file=sys.stderr)
            return []
    except requests.RequestException as e:
        print(f"[warning] Network error fetching {archive_url}: {e}", file=sys.stderr)
        return []


def fetch_user_games(username, months=3, since=None, games_dir=None, force=False):
    """Fetches and caches games for a user over the specified number of recent months."""
    if games_dir is None:
        games_dir = REPO_ROOT / "games"
    else:
        games_dir = Path(games_dir)
    games_dir.mkdir(parents=True, exist_ok=True)

    archives = fetch_archives_list(username)
    if not archives:
        print(f"[warning] No archives found for '{username}'.", file=sys.stderr)
        return []

    # Filter archives
    if since:
        archives = [a for a in archives if a.split("/games/")[-1] >= since]
    elif months and months > 0:
        archives = archives[-months:]

    all_games = []
    print(f"[fetch] Fetching {len(archives)} monthly archive(s) for '{username}'...")

    for a_url in archives:
        # URL pattern: .../games/YYYY/MM
        parts = a_url.strip("/").split("/")
        year, month = parts[-2], parts[-1]
        cache_file = games_dir / f"{username.lower()}_{year}_{month}.json"

        games = fetch_month_games(a_url, cache_path=cache_file, force=force)
        all_games.extend(games)
        # Gentle rate limit pause between network calls
        time.sleep(0.15)

    all_games.sort(key=lambda g: g.get("end_time", 0))
    print(f"[fetch] Successfully fetched {len(all_games)} total game(s) for '{username}'.")
    return all_games


def load_cached_games(username, games_dir=None):
    """Loads all previously cached games for a user from the games directory."""
    if games_dir is None:
        games_dir = REPO_ROOT / "games"
    else:
        games_dir = Path(games_dir)

    games = []
    pattern = str(games_dir / f"{username.lower()}_*.json")
    for filepath in sorted(glob.glob(pattern)):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
                games.extend(data.get("games", []))
        except Exception as e:
            print(f"[warning] Could not read {filepath}: {e}", file=sys.stderr)

    # Deduplicate by url or uuid
    seen = set()
    deduped = []
    for g in games:
        gid = g.get("uuid") or g.get("url")
        if gid and gid not in seen:
            seen.add(gid)
            deduped.append(g)
        elif not gid:
            deduped.append(g)

    deduped.sort(key=lambda g: g.get("end_time", 0))
    return deduped


def main():
    parser = argparse.ArgumentParser(description="Fetch games from Chess.com for Chesticles")
    parser.add_argument("--user", help="Chess.com username")
    parser.add_argument("--rival", help="Optional rival Chess.com username")
    parser.add_argument("--months", type=int, default=None, help="Number of recent months to fetch (default: 3)")
    parser.add_argument("--since", help="Fetch archives since YYYY/MM")
    parser.add_argument("--force", action="store_true", help="Force re-download of cached months")
    parser.add_argument("--stats-only", action="store_true", help="Only fetch player profile and stats")

    args = parser.parse_args()
    cfg = load_config(args)

    username = cfg.get("username")
    if not username:
        print("[error] No username specified. Provide --user <username> or set it in player_profile.md / config.json", file=sys.stderr)
        sys.exit(1)

    print(f"=== Fetching data for {username} ===")
    profile = fetch_player_profile(username)
    if profile:
        print(f"Player: {profile.get('username')} | Joined: {profile.get('status')} | Country: {profile.get('country', '').split('/')[-1]}")
    stats = fetch_player_stats(username)
    if stats:
        for tc in ["chess_rapid", "chess_blitz", "chess_bullet", "chess_daily"]:
            if tc in stats and "last" in stats[tc]:
                rating = stats[tc]["last"].get("rating")
                rec = stats[tc].get("record", {})
                w, l, d = rec.get("win", 0), rec.get("loss", 0), rec.get("draw", 0)
                name = tc.replace("chess_", "").capitalize()
                print(f"  {name:7s}: {rating} rating ({w}W / {l}L / {d}D)")

    if args.stats_only:
        return

    months = cfg.get("months", 3)
    user_games = fetch_user_games(username, months=months, since=args.since, force=args.force)

    rival = cfg.get("rival_username")
    if rival:
        print(f"\n=== Fetching data for rival: {rival} ===")
        rival_profile = fetch_player_profile(rival)
        if rival_profile:
            print(f"Rival: {rival_profile.get('username')} | Status: {rival_profile.get('status')}")
        rival_stats = fetch_player_stats(rival)
        if rival_stats and "chess_rapid" in rival_stats and "last" in rival_stats["chess_rapid"]:
            print(f"  Rapid: {rival_stats['chess_rapid']['last'].get('rating')}")
        fetch_user_games(rival, months=months, since=args.since, force=args.force)

        # Count head-to-head games
        h2h = [
            g for g in user_games
            if {g.get("white", {}).get("username", "").lower(), g.get("black", {}).get("username", "").lower()}
            == {username.lower(), rival.lower()}
        ]
        print(f"\n[rival] Found {len(h2h)} head-to-head games between {username} and {rival} in fetched archives.")


if __name__ == "__main__":
    main()
