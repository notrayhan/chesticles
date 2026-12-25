"""Master chess coach and blunder analyzer for Chesticles.

Coordinates Stockfish evaluation, blunder classification, opening analysis,
and generates plain-English coaching lessons contrasting 'What you played' vs 'Play this instead'.
"""

import collections
import datetime
import io
import sys
import chess
import chess.pgn

try:
    from .engine import ChessEvaluator
    from .classify import classify_game_blunders
    from .openings import analyze_openings
    from .links import analysis_url, board_url
except ImportError:
    try:
        from engine import ChessEvaluator
        from classify import classify_game_blunders
        from openings import analyze_openings
        from links import analysis_url, board_url
    except ImportError:
        from scripts.engine import ChessEvaluator
        from scripts.classify import classify_game_blunders
        from scripts.openings import analyze_openings
        from scripts.links import analysis_url, board_url


STANDARD_PIECE_COUNTS = {
    chess.PAWN: 8,
    chess.KNIGHT: 2,
    chess.BISHOP: 2,
    chess.ROOK: 2,
    chess.QUEEN: 1,
    chess.KING: 1,
}


def is_standard_game(game_dict):
    """Returns (is_standard, reason). Flags odds games and non-standard variants."""
    pgn_text = game_dict.get("pgn", "")
    game = chess.pgn.read_game(io.StringIO(pgn_text))
    if not game:
        return False, "unparseable"
    headers = game.headers
    variant = (headers.get("Variant") or "").strip().lower()
    if variant and variant not in ("standard", "chess"):
        return False, f"variant:{variant}"
    fen = (headers.get("FEN") or "").strip()
    if fen:
        try:
            board = chess.Board(fen)
        except Exception:
            return False, "invalid_fen"
        for pt, expected in STANDARD_PIECE_COUNTS.items():
            if len(board.pieces(pt, chess.WHITE)) != expected or len(board.pieces(pt, chess.BLACK)) != expected:
                return False, "odds"
    return True, None


def extract_game_moves_and_eval(game_dict, user, evaluator):
    """Parses PGN, runs move-by-move evaluation, and records centipawn scores."""
    user = user.lower()
    w_user = game_dict.get("white", {}).get("username", "").lower()
    b_user = game_dict.get("black", {}).get("username", "").lower()

    if w_user == user:
        color = chess.WHITE
        color_str = "White"
        me = game_dict["white"]
        opp = game_dict.get("black", {})
    elif b_user == user:
        color = chess.BLACK
        color_str = "Black"
        me = game_dict["black"]
        opp = game_dict.get("white", {})
    else:
        return None

    res = "W" if me.get("result") == "win" else ("L" if opp.get("result") == "win" else "D")

    pgn_text = game_dict.get("pgn", "")
    game = chess.pgn.read_game(io.StringIO(pgn_text))
    if not game:
        return None

    board = game.board()
    moves = list(game.mainline_moves())

    rec_moves = []
    sans = []

    for i, mv in enumerate(moves):
        mover = board.turn
        moveno = board.fullmove_number
        san = board.san(mv)
        sans.append(san)

        # Eval before
        before_eval, best_san, best_mv = evaluator.evaluate(board, color)

        # Push move
        board.push(mv)

        # Eval after
        after_eval, opp_best_san, _ = evaluator.evaluate(board, color)

        loss = (before_eval - after_eval) if mover == color else (after_eval - before_eval)

        rec_moves.append({
            "ply": i + 1,
            "moveno": moveno,
            "san": san,
            "by": "me" if mover == color else "opp",
            "before": before_eval,
            "after": after_eval,
            "best": best_san,
            "loss": loss,
        })

    end_ts = game_dict.get("end_time")
    date_str = datetime.datetime.fromtimestamp(end_ts).strftime("%Y-%m-%d %H:%M") if end_ts else ""

    headers = dict(game.headers)

    return {
        "url": game_dict.get("url", ""),
        "date": date_str,
        "tc": game_dict.get("time_control", ""),
        "time_class": game_dict.get("time_class", ""),
        "rated": game_dict.get("rated", True),
        "color": color_str,
        "result": res,
        "me_term": me.get("result", ""),
        "opp_term": opp.get("result", ""),
        "opp": opp.get("username", "Unknown"),
        "me_rating": me.get("rating", 0),
        "opp_rating": opp.get("rating", 0),
        "moves": rec_moves,
        "sans": sans,
        "headers": headers,
    }


def run_coaching_analysis(
    games,
    username,
    rival=None,
    depth=12,
    stockfish_path=None,
    limit_games=None,
    blunder_threshold=300,
    mistake_threshold=150,
    time_class=None,
):
    """Full coaching analysis pipeline across a collection of games."""
    username = username.lower()
    rival = rival.lower() if rival else None

    # Filter out aborted games
    standard_games = [
        g for g in games
        if g.get("white", {}).get("result") != "aborted" and g.get("black", {}).get("result") != "aborted"
    ]

    if time_class:
        standard_games = [g for g in standard_games if (g.get("time_class") or "").lower() == time_class.lower()]

    if limit_games and limit_games > 0:
        standard_games = standard_games[-limit_games:]

    # Flag and skip odds games / non-standard variants
    playable_games = []
    odds_skipped = 0
    for g in standard_games:
        ok, reason = is_standard_game(g)
        if ok:
            playable_games.append(g)
        else:
            odds_skipped += 1
    standard_games = playable_games

    if odds_skipped:
        print(f"[coach] Skipped {odds_skipped} odds/non-standard game(s) so they don't skew standard stats.")
    print(f"[coach] Analyzing {len(standard_games)} completed game(s) for '{username}'...")

    eval_records = []

    with ChessEvaluator(stockfish_path=stockfish_path, depth=depth) as evaluator:
        for idx, g in enumerate(standard_games):
            rec = extract_game_moves_and_eval(g, username, evaluator)
            if rec:
                # Classify blunders using configured thresholds
                issues = classify_game_blunders(
                    rec,
                    g,
                    username,
                    blunder_threshold=blunder_threshold,
                    mistake_threshold=mistake_threshold,
                )
                rec["issues"] = issues
                eval_records.append(rec)

            if (idx + 1) % 10 == 0 or idx + 1 == len(standard_games):
                print(f"[coach] Progress: {idx + 1}/{len(standard_games)} games evaluated", file=sys.stderr)

    # 1. Opening Analysis
    openings_summary = analyze_openings(eval_records)

    # 2. Aggregate Blunder Stats
    all_issues = [i for r in eval_records for i in r.get("issues", [])]
    blunders = [i for i in all_issues if i.get("severity") == "blunder"]
    mistakes = [i for i in all_issues if i.get("severity") == "mistake"]

    # Blunder breakdown by primary tag
    tag_counts = collections.Counter(b.get("primary_tag") for b in blunders)
    phase_counts = collections.Counter(b.get("phase") for b in blunders)

    # Top leak
    hung_count = sum(c for tag, c in tag_counts.items() if "hung" in tag or "left" in tag)
    total_blunders = len(blunders)
    top_leak_name = "Hanging Pieces" if hung_count >= (total_blunders * 0.4) else "Opening / King Safety"
    top_leak_pct = round(hung_count / max(1, total_blunders) * 100, 1)

    # Curate Key Blunders for Interactive Stepper (top 8 most instructive)
    # Prefer varied blunders: hung pieces, allowed mate, opening slips, vs rival
    curated_blunders = []
    seen_blunder_types = collections.defaultdict(int)

    # Sort blunders by loss descending
    sorted_blunders = sorted(
        [
            (r, i)
            for r in eval_records
            for i in r.get("issues", [])
            if i.get("severity") == "blunder" and i.get("best_from")
        ],
        key=lambda item: -item[1].get("loss", 0),
    )

    for r, b in sorted_blunders:
        tag = b.get("primary_tag", "other")
        is_rival = rival and r["opp"].lower() == rival

        # Allow max 2 per type, but prioritize rival
        if seen_blunder_types[tag] >= 2 and not is_rival:
            continue

        move_ply = b.get("ply", 1)

        curated_blunders.append({
            "url": r["url"],
            "analysis_url": analysis_url(r["url"], move_ply),
            "board_url": board_url(r["url"], move_ply),
            "ply": move_ply,
            "date": r["date"],
            "color": r["color"],
            "opp": r["opp"],
            "result": r["result"],
            "moveno": b["moveno"],
            "played_san": b["san"],
            "played_from": b["from_square"],
            "played_to": b["to_square"],
            "best_san": b["best"],
            "best_from": b["best_from"],
            "best_to": b["best_to"],
            "fen_before": b["fen_before"],
            "before_fmt": b["before_fmt"],
            "after_fmt": b["after_fmt"],
            "loss": b["loss"],
            "phase": b["phase"],
            "primary_tag": b["primary_tag"],
            "explanation": b["explanation"],
        })

        seen_blunder_types[tag] += 1
        if len(curated_blunders) >= 8:
            break

    # Results summary
    results_counter = collections.Counter(r["result"] for r in eval_records)
    wins = results_counter.get("W", 0)
    losses = results_counter.get("L", 0)
    draws = results_counter.get("D", 0)
    total_g = len(eval_records)
    win_rate = round((wins + 0.5 * draws) / max(1, total_g) * 100, 1)

    # Head-to-Head Rival stats
    rival_stats = None
    if rival:
        h2h_records = [r for r in eval_records if r["opp"].lower() == rival]
        if h2h_records:
            h2h_counter = collections.Counter(r["result"] for r in h2h_records)
            h2h_w = h2h_counter.get("W", 0)
            h2h_l = h2h_counter.get("L", 0)
            h2h_d = h2h_counter.get("D", 0)
            h2h_blunders = [i for r in h2h_records for i in r.get("issues", []) if i.get("severity") == "blunder"]
            rival_stats = {
                "rival_username": rival,
                "games_count": len(h2h_records),
                "wins": h2h_w,
                "losses": h2h_l,
                "draws": h2h_d,
                "win_pct": round((h2h_w + 0.5 * h2h_d) / len(h2h_records) * 100, 1),
                "blunders_count": len(h2h_blunders),
                "blunders_per_game": round(len(h2h_blunders) / len(h2h_records), 1),
            }

    # Move 10 average eval across all games
    all_m10 = []
    for r in eval_records:
        mine = [m for m in r.get("moves", []) if m["by"] == "me"]
        if len(mine) >= 8:
            idx = min(len(mine) - 1, 9)
            all_m10.append(max(-1000, min(1000, mine[idx]["after"])))
    avg_m10 = round(sum(all_m10) / max(1, len(all_m10)), 1) if all_m10 else 0
    avg_m10_str = f"{avg_m10 / 100:+.1f}"

    # Generate 3 Actionable Habits tailored to their leaks
    actionable_habits = []
    if hung_count / max(1, total_blunders) >= 0.35:
        actionable_habits.append({
            "title": "The 5-Second Blunder Check",
            "description": f"Over {top_leak_pct}% of your dropped material comes from hanging a piece in 1 move. Before clicking submit, pause for 5 seconds and ask: (1) Is my landing square attacked? (2) Did my move leave something behind undefended?",
        })

    actionable_habits.append({
        "title": "King Safety & Early Castling",
        "description": "Castle within the first 10 moves. Leaving your king in the center turns routine middlegame tactics into deadly checkmate threats.",
    })

    if openings_summary:
        best_op = max(openings_summary, key=lambda o: (o["games_count"] >= 3, o["win_pct"]))
        actionable_habits.append({
            "title": f"Stick to Your High-Win Weapon: {best_op['name']}",
            "description": f"You score {best_op['win_pct']}% with {best_op['name']} across {best_op['games_count']} games. Limit your repertoire to 1 solid system as White and 1-2 as Black rather than jumping between different openings.",
        })

    coach_data = {
        "username": username,
        "rival_username": rival,
        "rival_stats": rival_stats,
        "total_games": total_g,
        "odds_games_skipped": odds_skipped,
        "time_class_filter": time_class,
        "wins": wins,
        "losses": losses,
        "draws": draws,
        "win_rate": win_rate,
        "total_blunders": total_blunders,
        "blunders_per_game": round(total_blunders / max(1, total_g), 1),
        "total_mistakes": len(mistakes),
        "top_leak_name": top_leak_name,
        "top_leak_pct": top_leak_pct,
        "hung_pieces_count": hung_count,
        "tag_counts": dict(tag_counts),
        "phase_counts": dict(phase_counts),
        "avg_m10_eval": avg_m10_str,
        "openings": openings_summary,
        "key_blunders": curated_blunders,
        "actionable_habits": actionable_habits,
    }

    return coach_data


def print_coaching_summary(data):
    """Prints a clear, encouraging, plain-English coaching report to the console."""
    u = data.get("username")
    r = data.get("rival_username")

    print("\n" + "=" * 65)
    print(f"       ♟️  CHESTICLES COACHING REPORT: {u.upper()}  ♟️")
    print("=" * 65)

    print(f"\n📊 RECORD: {data['wins']}W - {data['losses']}L - {data['draws']}D ({data['win_rate']}% Win Rate) across {data['total_games']} games")
    if data.get("rival_stats"):
        rs = data["rival_stats"]
        print(f"⚔️  HEAD-TO-HEAD VS {rs['rival_username'].upper()}: {rs['wins']}W - {rs['losses']}L - {rs['draws']}D ({rs['win_pct']}%) in {rs['games_count']} games | {rs['blunders_per_game']} blunders/game")
    print(f"⚠️  BLUNDERS: {data['blunders_per_game']} blunders/game ({data['total_blunders']} total)")
    print(f"🔍 ROOT LEAK: {data['top_leak_name']} ({data['top_leak_pct']}% of all blunders)")

    # Phase breakdown
    phases = data.get("phase_counts", {})
    print(f"⏱️  BY STAGE: Opening: {phases.get('opening', 0)} | Middlegame: {phases.get('middlegame', 0)} | Endgame: {phases.get('endgame', 0)}")

    # Openings
    print("\n" + "-" * 65)
    print("🏆 OPENING SCORECARD (Win Rate & Move 10 Evaluation)")
    print("-" * 65)
    for op in data.get("openings", [])[:6]:
        m10 = f"{op['avg_move_10_eval']/100:+.1f}" if op.get("avg_move_10_eval") is not None else "-"
        print(f"• {op['name']} ({op['color']}): {op['games_count']} games | {op['wins']}W-{op['losses']}L-{op['draws']}D ({op['win_pct']}%) | Move-10 Eval: {m10} | Castled: {op['castled_pct']}%")
        if op.get("top_slips"):
            slip = op["top_slips"][0]
            print(f"    ↳ Slip: Move {slip['moveno']} played {slip['played']} ({slip['count']}x) → Better: {slip['best']}")

    # Blunder Lessons
    print("\n" + "-" * 65)
    print("🎯 WHAT YOU PLAYED vs. PLAY THIS INSTEAD (Top Lessons)")
    print("-" * 65)
    for idx, b in enumerate(data.get("key_blunders", [])[:5], 1):
        print(f"\nLesson #{idx}: Move {b['moveno']} vs {b['opp']} ({b['date']})")
        print(f"  🛑 What you played : {b['played_san']} ({b['before_fmt']} → {b['after_fmt']})")
        print(f"  ✅ Play this instead: {b['best_san']}")
        print(f"  💡 Why: {b['explanation']}")
        print(f"  🔗 Move Analysis: {b['analysis_url']}")

    # Actionable Habits
    print("\n" + "-" * 65)
    print("🌟 3 ACTIONABLE HABITS TO CLIMB RATING")
    print("-" * 65)
    for idx, h in enumerate(data.get("actionable_habits", []), 1):
        print(f"\n{idx}. {h['title']}")
        print(f"   {h['description']}")

    print("\n" + "=" * 65 + "\n")


def format_markdown_report(data):
    """Formats a clean, 2-section markdown report with direct Chess.com analysis links."""
    u = data.get("username", "player")

    lines = [
        f"# Chess Coaching Report: {u}",
        "",
        f"- **Record:** {data['wins']}W - {data['losses']}L - {data['draws']}D ({data['win_rate']}%) across {data['total_games']} games",
        f"- **Blunders:** {data['blunders_per_game']} per game ({data['total_blunders']} total)",
        f"- **Root Leak:** {data['top_leak_name']} ({data['top_leak_pct']}% of all blunders)",
    ]

    if data.get("rival_stats"):
        rs = data["rival_stats"]
        lines.append(f"- **Head-to-Head vs {rs['rival_username']}:** {rs['wins']}W - {rs['losses']}L - {rs['draws']}D ({rs['win_pct']}%)")

    lines.extend([
        "",
        "## 1. Opening-by-Opening Breakdown",
        "",
    ])

    for op in data.get("openings", [])[:8]:
        m10 = f"{op['avg_move_10_eval']/100:+.1f}" if op.get("avg_move_10_eval") is not None else "-"
        lines.append(f"### {op['name']} ({op['color']})")
        lines.append(f"- **Score:** {op['wins']}W - {op['losses']}L - {op['draws']}D ({op['win_pct']}%) in {op['games_count']} games")
        lines.append(f"- **Move-10 Eval:** {m10} | **Castled:** {op['castled_pct']}%")
        if op.get("top_slips"):
            slip = op["top_slips"][0]
            link = slip.get("analysis_url") or slip.get("sample_url")
            lines.append(f"- **Common Slip:** Move {slip['moveno']} played `{slip['played']}` ({slip['count']}x) -> Better: `{slip['best']}`")
            if link:
                lines.append(f"  [Open on Chess.com]({link})")
        lines.append("")

    lines.extend([
        "## 2. Where Blunders Happen",
        "",
    ])

    for idx, b in enumerate(data.get("key_blunders", [])[:6], 1):
        lines.append(f"### Lesson {idx}: Move {b['moveno']} vs {b['opp']} ({b['date']})")
        lines.append(f"- **What you played:** `{b['played_san']}` ({b['before_fmt']} -> {b['after_fmt']})")
        lines.append(f"- **Play this instead:** `{b['best_san']}`")
        lines.append(f"- **Why:** {b['explanation']}")
        lines.append(f"- **Analysis:** [Open on Chess.com]({b['analysis_url']})")
        lines.append("")

    if data.get("actionable_habits"):
        lines.extend([
            "## 3 Actionable Habits",
            "",
        ])
        for idx, h in enumerate(data["actionable_habits"], 1):
            lines.append(f"{idx}. **{h['title']}** - {h['description']}")
        lines.append("")

    return "\n".join(lines)
