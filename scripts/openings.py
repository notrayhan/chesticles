"""Opening performance and repertoire analyzer for Chesticles.

Tracks win-rates, move-10 evaluations, and common opening slips across
all opening families for White and Black.
"""

import collections

try:
    from .links import analysis_url, board_url
except ImportError:
    try:
        from links import analysis_url, board_url
    except ImportError:
        from scripts.links import analysis_url, board_url

OPENING_PATTERNS = {
    # White openings
    "London System": lambda sans, color: color == "White" and len(sans) >= 3 and sans[0] == "d4" and "Bf4" in sans[:6],
    "Italian Game": lambda sans, color: color == "White" and len(sans) >= 5 and sans[0] == "e4" and "Bc4" in sans[:6],
    "Ruy Lopez": lambda sans, color: color == "White" and len(sans) >= 5 and sans[0] == "e4" and "Bb5" in sans[:6],
    "Queen's Gambit": lambda sans, color: color == "White" and len(sans) >= 3 and sans[0] == "d4" and "c4" in sans[:4],
    "King's Pawn (1.e4)": lambda sans, color: color == "White" and len(sans) >= 1 and sans[0] == "e4",
    "Queen's Pawn (1.d4)": lambda sans, color: color == "White" and len(sans) >= 1 and sans[0] == "d4",
    "English Opening": lambda sans, color: color == "White" and len(sans) >= 1 and sans[0] == "c4",

    # Black responses
    "Caro-Kann Defense": lambda sans, color: color == "Black" and len(sans) >= 2 and sans[:2] == ["e4", "c6"],
    "Scandinavian Defense": lambda sans, color: color == "Black" and len(sans) >= 2 and sans[:2] == ["e4", "d5"],
    "Sicilian Defense": lambda sans, color: color == "Black" and len(sans) >= 2 and sans[:2] == ["e4", "c5"],
    "French Defense": lambda sans, color: color == "Black" and len(sans) >= 2 and sans[:2] == ["e4", "e6"],
    "Alekhine Defense": lambda sans, color: color == "Black" and len(sans) >= 2 and sans[:2] == ["e4", "Nf6"],
    "Open Game (1.e4 e5)": lambda sans, color: color == "Black" and len(sans) >= 2 and sans[:2] == ["e4", "e5"],
    "Queen's Pawn Game (1.d4 d5)": lambda sans, color: color == "Black" and len(sans) >= 2 and sans[:2] == ["d4", "d5"],
    "King's Indian / Pirc": lambda sans, color: color == "Black" and len(sans) >= 2 and sans[0] == "d4" and sans[1] in ["Nf6", "g6", "d6"],
}


def clean_eco_name(eco_url, eco_code):
    """Converts a Chess.com eco URL or code into a clean, readable name."""
    if eco_url:
        # e.g. "https://www.chess.com/openings/Caro-Kann-Defense-Classical-Variation"
        slug = eco_url.split("/openings/")[-1]
        slug = slug.replace("-", " ")
        # Keep family name (first 3 words)
        words = slug.split()
        if len(words) > 3:
            return " ".join(words[:3])
        return slug
    elif eco_code:
        return f"ECO {eco_code}"
    return "Unknown Opening"


def detect_opening_family(sans, color, pgn_headers):
    """Detects opening family name from moves and PGN headers."""
    eco_url = pgn_headers.get("ECOUrl", "")
    eco_code = pgn_headers.get("ECO", "")

    # Priority rule-based match first for key player openings
    for name, matcher in OPENING_PATTERNS.items():
        try:
            if matcher(sans, color):
                return name
        except Exception:
            pass

    # Fallback to ECO header
    if eco_url or eco_code:
        cleaned = clean_eco_name(eco_url, eco_code)
        if cleaned != "Unknown Opening":
            return f"{color}: {cleaned}"

    return f"{color}: Other"


def analyze_openings(evaluated_games, min_games=1):
    """Analyzes opening performance across a collection of evaluated games.

    Returns structured summary per opening.
    """
    by_opening = collections.defaultdict(list)

    for g in evaluated_games:
        sans = g.get("sans", [])
        color = g.get("color", "White")
        headers = g.get("headers", {})

        opening = detect_opening_family(sans, color, headers)
        by_opening[(color, opening)].append(g)

    report_list = []

    for (color, name), games in by_opening.items():
        if len(games) < min_games:
            continue

        results = collections.Counter(g["result"] for g in games)
        total = len(games)
        wins = results.get("W", 0)
        losses = results.get("L", 0)
        draws = results.get("D", 0)
        win_pct = round((wins + 0.5 * draws) / total * 100, 1) if total > 0 else 0

        # Move 8-10 evaluations
        move_10_evals = []
        for g in games:
            my_moves = [m for m in g.get("moves", []) if m["by"] == "me"]
            if len(my_moves) >= 8:
                eval_idx = min(len(my_moves) - 1, 9)
                ev = my_moves[eval_idx]["after"]
                # Bound between -1000 and +1000 cp
                move_10_evals.append(max(-1000, min(1000, ev)))

        avg_m10_eval = round(sum(move_10_evals) / len(move_10_evals), 1) if move_10_evals else None

        # Opening blunders (moves 1-10)
        opening_blunders = []
        games_with_op_blunder = 0
        for g in games:
            issues = g.get("issues", [])
            op_bls = [i for i in issues if i.get("phase") == "opening" and i.get("severity") == "blunder"]
            if op_bls:
                games_with_op_blunder += 1
                for b in op_bls:
                    opening_blunders.append((b["moveno"], b["san"], b["best"], b.get("ply"), g.get("url")))

        # Castling rate in this opening
        castled_count = 0
        for g in games:
            sans = g.get("sans", [])
            is_white = g["color"] == "White"
            my_sans = [s for idx, s in enumerate(sans) if (idx % 2 == 0) == is_white]
            if any(s in ("O-O", "O-O-O") for s in my_sans[:10]):
                castled_count += 1

        castled_pct = round(castled_count / total * 100, 1) if total > 0 else 0

        # Most common opening slip
        common_slips = collections.Counter((m, played, best) for m, played, best, _, _ in opening_blunders)
        top_slips = []
        for (m, played, best), count in common_slips.most_common(3):
            match = next((ply, url) for mv, p, b, ply, url in opening_blunders if (mv, p, b) == (m, played, best))
            sample_ply, sample_url = match
            ply = sample_ply or ((m - 1) * 2 + 1 if color == "White" else m * 2)
            top_slips.append({
                "moveno": m,
                "played": played,
                "best": best,
                "count": count,
                "ply": ply,
                "sample_url": sample_url,
                "analysis_url": analysis_url(sample_url, ply),
                "board_url": board_url(sample_url, ply),
            })

        report_list.append({
            "color": color,
            "name": name,
            "games_count": total,
            "wins": wins,
            "losses": losses,
            "draws": draws,
            "win_pct": win_pct,
            "avg_move_10_eval": avg_m10_eval,
            "castled_pct": castled_pct,
            "games_with_op_blunder": games_with_op_blunder,
            "op_blunder_pct": round(games_with_op_blunder / total * 100, 1) if total > 0 else 0,
            "top_slips": top_slips,
        })

    # Sort: White first, then Black, then by games count descending
    report_list.sort(key=lambda x: (0 if x["color"] == "White" else 1, -x["games_count"]))
    return report_list
