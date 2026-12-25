"""Configuration loader for Chesticles.

Reads settings from CLI flags, config.json, or player_profile.md.
"""

import json
import os
import re
import shutil
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def find_stockfish(custom_path=None):
    """Finds a usable Stockfish executable on the system or in the local bin/ dir."""
    if custom_path and os.path.isfile(custom_path) and os.access(custom_path, os.X_OK):
        return str(Path(custom_path).resolve())

    env_path = os.environ.get("STOCKFISH_PATH")
    if env_path and os.path.isfile(env_path) and os.access(env_path, os.X_OK):
        return str(Path(env_path).resolve())

    # Check local bin directory inside the repo
    local_bin = REPO_ROOT / "bin"
    if local_bin.is_dir():
        for candidate in ["stockfish", "stockfish.exe"]:
            p = local_bin / candidate
            if p.is_file() and os.access(p, os.X_OK):
                return str(p.resolve())
        # Also check any file matching stockfish*
        for p in local_bin.glob("stockfish*"):
            if p.is_file() and os.access(p, os.X_OK):
                return str(p.resolve())

    # Check PATH
    which_path = shutil.which("stockfish")
    if which_path:
        return which_path

    # Check common system locations
    common_paths = [
        "/usr/games/stockfish",
        "/usr/bin/stockfish",
        "/usr/local/bin/stockfish",
        "/opt/homebrew/bin/stockfish",
        "/usr/local/opt/stockfish/bin/stockfish",
        "C:\\Program Files\\Stockfish\\stockfish.exe",
        "C:\\Stockfish\\stockfish.exe",
    ]
    for cp in common_paths:
        if os.path.isfile(cp) and os.access(cp, os.X_OK):
            return cp

    return None


def parse_player_profile(profile_path=None):
    """Extracts username, rival, rating, and openings from player_profile.md."""
    if profile_path is None:
        profile_path = REPO_ROOT / "player_profile.md"
    else:
        profile_path = Path(profile_path)

    if not profile_path.is_file():
        return {}

    text = profile_path.read_text(encoding="utf-8")
    info = {}

    # Extract username: e.g. - **Your Chess.com Username:** `username`
    m_user = re.search(r"Username:\*?\*?\s*[`\*]?([a-zA-Z0-9_\-]+)[`\*]?", text, re.IGNORECASE)
    if m_user and m_user.group(1).lower() not in {"your_username", "username"}:
        info["username"] = m_user.group(1)

    # Extract rival: e.g. - **Rival Chess.com Username:** `rival`
    m_rival = re.search(r"Rival.*?Username:\*?\*?\s*[`\*]?([a-zA-Z0-9_\-]+)[`\*]?", text, re.IGNORECASE)
    if m_rival and m_rival.group(1).lower() not in {"rival_username", "rival", "none"}:
        info["rival_username"] = m_rival.group(1)

    # Extract preferred openings
    def clean_value(raw):
        val = raw.strip().strip("*").strip()
        if not val or val.startswith("[") or val.lower().startswith("e.g."):
            return None
        return val

    openings = {}
    m_white = re.search(r"As White:\*?\*?\s*(.+)", text, re.IGNORECASE)
    if m_white and (v := clean_value(m_white.group(1))):
        openings["white"] = v
    m_be4 = re.search(r"As Black against 1\.e4:\*?\*?\s*(.+)", text, re.IGNORECASE)
    if m_be4 and (v := clean_value(m_be4.group(1))):
        openings["black_e4"] = v
    m_bd4 = re.search(r"As Black against 1\.d4:\*?\*?\s*(.+)", text, re.IGNORECASE)
    if m_bd4 and (v := clean_value(m_bd4.group(1))):
        openings["black_d4"] = v
    if openings:
        info["preferred_openings"] = openings

    return info


def load_config(args=None):
    """Loads configuration by combining defaults, player_profile.md, config.json, and CLI args."""
    cfg = {
        "username": None,
        "rival_username": None,
        "depth": 12,
        "blunder_threshold_cp": 300,
        "mistake_threshold_cp": 150,
        "months": 3,
        "time_class": None,  # None means all time controls
        "stockfish_path": None,
    }

    # 1. Check player_profile.md
    profile_info = parse_player_profile()
    if "username" in profile_info:
        cfg["username"] = profile_info["username"]
    if "rival_username" in profile_info:
        cfg["rival_username"] = profile_info["rival_username"]
    # 2. Check config.json
    config_file = REPO_ROOT / "config.json"
    if config_file.is_file():
        try:
            with open(config_file, "r", encoding="utf-8") as f:
                json_cfg = json.load(f)
                if isinstance(json_cfg, dict):
                    # Support legacy key name
                    if "stockfish_depth" in json_cfg and "depth" not in json_cfg:
                        json_cfg["depth"] = json_cfg["stockfish_depth"]
                    for k, v in json_cfg.items():
                        if v is None:
                            continue
                        if isinstance(v, str):
                            low = v.strip().lower()
                            if low.startswith("your_") or low in {
                                "rival_username",
                                "rival_chesscom_username",
                                "rival",
                                "none",
                                "your_chesscom_username",
                            } or "your_username" in low or "rival_chesscom_username" in low:
                                continue
                        cfg[k] = v
        except Exception as e:
            print(f"[warning] Failed to read config.json: {e}")

    # 3. CLI arguments override
    if args:
        if getattr(args, "user", None):
            cfg["username"] = args.user
        if getattr(args, "rival", None):
            cfg["rival_username"] = args.rival
        if getattr(args, "months", None) is not None:
            cfg["months"] = args.months
        if getattr(args, "depth", None) is not None:
            cfg["depth"] = args.depth
        if getattr(args, "stockfish_path", None):
            cfg["stockfish_path"] = args.stockfish_path
        if getattr(args, "time_class", None):
            cfg["time_class"] = args.time_class

    # Detect Stockfish
    sf = find_stockfish(cfg.get("stockfish_path"))
    cfg["stockfish_path"] = sf

    return cfg
