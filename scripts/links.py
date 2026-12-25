"""Direct Chess.com deep-link helpers for exact move/ply positions."""


def analysis_url(game_url, ply):
    """Game Review / Analysis link at exact 1-based half-move ply."""
    if not game_url:
        return ""
    base = game_url.rstrip("/")
    if "/game/live/" in base:
        base = base.replace("/game/live/", "/analysis/game/live/", 1)
    elif "/game/daily/" in base:
        base = base.replace("/game/daily/", "/analysis/game/daily/", 1)
    return f"{base}?tab=analysis&move={ply}"


def board_url(game_url, ply):
    """Direct board link at exact 1-based half-move ply."""
    if not game_url:
        return ""
    base = game_url.rstrip("/")
    sep = "&" if "?" in base else "?"
    return f"{base}{sep}move={ply}"
