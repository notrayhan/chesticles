"""Blunder and tactical leak classifier for Chesticles.

Classifies moves with significant evaluation drops into root tactical leaks:
- Hung moved piece
- Left piece hanging
- Missed free capture
- Allowed checkmate
- Missed checkmate
- Tactical slip
Generates plain-English coaching explanations.
"""

import chess
import chess.pgn
import io

try:
    from .engine import MATE_SCORE, PIECE_VAL, format_eval, see_hanging
except ImportError:
    try:
        from engine import MATE_SCORE, PIECE_VAL, format_eval, see_hanging
    except ImportError:
        from scripts.engine import MATE_SCORE, PIECE_VAL, format_eval, see_hanging


def get_game_phase(moveno, board):
    """Determines game phase: opening, middlegame, or endgame."""
    if moveno <= 10:
        return "opening"

    # Count minor and major pieces
    non_pawns = sum(
        len(board.pieces(pt, c))
        for pt in (chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN)
        for c in (chess.WHITE, chess.BLACK)
    )
    queens = len(board.pieces(chess.QUEEN, chess.WHITE)) + len(board.pieces(chess.QUEEN, chess.BLACK))

    if non_pawns <= 6 or (queens == 0 and non_pawns <= 8):
        return "endgame"
    return "middlegame"


def is_mate_for(score):
    return score >= MATE_SCORE - 100


def is_mated(score):
    return score <= -MATE_SCORE + 100


def find_mates_in_one(board):
    mates = []
    for mv in board.legal_moves:
        board.push(mv)
        if board.is_checkmate():
            mates.append(mv)
        board.pop()
    return mates


def explain_issue(tag, detail, player_color, san, best_san):
    """Generates a plain-English, encouraging coaching explanation."""
    piece_name = detail.get("hung_piece", "piece")
    sq_name = detail.get("hung_square", "")

    if tag == "hung_moved_piece":
        reason = detail.get("reason", "attacked and undefended")
        return f"Moved {piece_name} ({san}) to {sq_name}, where it was {reason}."
    elif tag == "left_piece_hanging":
        hung_items = detail.get("hung_items", [])
        if hung_items:
            items_str = ", ".join(hung_items)
            return f"Playing {san} left your {items_str} undefended and exposed to capture."
        return f"Playing {san} left a piece undefended."
    elif tag == "missed_free_capture":
        free_piece = detail.get("free_piece", "piece")
        free_sq = detail.get("free_square", "")
        sq_txt = f" on {free_sq}" if free_sq else ""
        return f"Missed a free {free_piece}{sq_txt}: playing {best_san} would have captured it cleanly."
    elif tag == "allowed_mate_in_1_delivered":
        return f"Allowed checkmate in 1 move ({detail.get('mate_move', 'opponent checkmate')})."
    elif tag == "allowed_mate_in_1_missed":
        return f"Allowed mate-in-1 ({detail.get('mate_threat', 'mate')}), but opponent let you off the hook."
    elif tag == "allowed_forced_mate":
        return f"Allowed a forced checkmate attack by opponent."
    elif tag == "missed_mate_in_1":
        return f"Missed checkmate in 1 move ({best_san})!"
    elif tag == "stalemated_opponent":
        return f"Accidentally stalemated opponent when you had a winning advantage."
    elif tag == "walked_into_tactic":
        target = detail.get("tactic_target", "pieces")
        return f"Allowed a tactical fork or attack ({detail.get('opp_move', 'opponent move')}) against {target}."
    else:
        return f"Played {san}, giving away an advantage. {best_san} was stronger."


def classify_game_blunders(game_eval_record, raw_game_dict, user, blunder_threshold=300, mistake_threshold=150):
    """Classifies all mistakes and blunders in a single evaluated game."""
    user = user.lower()
    user_color = chess.WHITE if game_eval_record["color"] == "White" else chess.BLACK

    game_pgn = raw_game_dict.get("pgn", "")
    game = chess.pgn.read_game(io.StringIO(game_pgn))
    if not game:
        return []

    moves = list(game.mainline_moves())
    board = game.board()
    eval_moves = game_eval_record.get("moves", [])

    issues = []

    for i, mv in enumerate(moves):
        if i >= len(eval_moves):
            break

        m_eval = eval_moves[i]
        mover = board.turn
        moveno = board.fullmove_number
        san = board.san(mv)
        before_board = board.copy()
        fen_before = board.fen()
        phase = get_game_phase(moveno, board)

        # We only classify mistakes made by the target user
        if mover != user_color:
            board.push(mv)
            continue

        loss = m_eval.get("loss", 0)
        before_val = m_eval.get("before", 0)
        after_val = m_eval.get("after", 0)
        best_san = m_eval.get("best")

        # Check if this qualifies as mistake or blunder
        is_blunder = loss >= blunder_threshold or (is_mate_for(before_val) and not is_mate_for(after_val)) or (not is_mated(before_val) and is_mated(after_val))
        is_mistake = loss >= mistake_threshold

        if not is_blunder and not is_mistake:
            board.push(mv)
            continue

        severity = "blunder" if is_blunder else "mistake"
        tags = []
        detail = {}

        # 1. Mate checks
        if is_mate_for(before_val) and not is_mate_for(after_val) and not board.is_checkmate():
            m1 = find_mates_in_one(before_board)
            if m1:
                tags.append("missed_mate_in_1")
                detail["mate_moves"] = [before_board.san(m) for m in m1]
            else:
                tags.append("missed_mate")

        board.push(mv)  # Now board is after player's move

        # Check if player stalemated opponent
        if board.is_stalemate() and before_val >= 300:
            tags.append("stalemated_opponent")

        # Did opponent gain mate in 1?
        if not board.is_game_over():
            opp_m1 = find_mates_in_one(board)
            if opp_m1:
                next_opp_san = eval_moves[i + 1]["san"] if i + 1 < len(eval_moves) else None
                delivered = next_opp_san is not None and next_opp_san.endswith("#")
                if delivered:
                    tags.append("allowed_mate_in_1_delivered")
                    detail["mate_move"] = next_opp_san
                else:
                    tags.append("allowed_mate_in_1_missed")
                    detail["mate_threat"] = board.san(opp_m1[0])
            elif is_mated(after_val) and not is_mated(before_val):
                tags.append("allowed_forced_mate")

        # 2. Hung piece checks (after player's move)
        if not board.is_checkmate():
            moved_sq = mv.to_square
            moved_piece = board.piece_at(moved_sq)

            # Did player move a piece into a square where it hangs?
            h_moved = see_hanging(board, user_color)
            for sq, p, why in h_moved:
                if sq == moved_sq:
                    tags.append("hung_moved_piece")
                    detail["hung_piece"] = chess.piece_name(p.piece_type).capitalize()
                    detail["hung_square"] = chess.square_name(sq)
                    detail["reason"] = why
                    break

            # Did player leave another existing piece hanging?
            # Pieces hanging now that were NOT hanging before
            h_before = {sq for sq, _, _ in see_hanging(before_board, user_color)}
            newly_hanging = []
            for sq, p, why in h_moved:
                if sq != moved_sq and sq not in h_before:
                    newly_hanging.append(f"{chess.piece_name(p.piece_type).capitalize()} on {chess.square_name(sq)}")

            if newly_hanging:
                tags.append("left_piece_hanging")
                detail["hung_items"] = newly_hanging

        # 3. Missed free capture checks (on before_board)
        if best_san and best_san != san:
            try:
                best_mv = before_board.parse_san(best_san)
                if before_board.is_capture(best_mv):
                    victim = before_board.piece_at(best_mv.to_square)
                    if victim:
                        victim_val = PIECE_VAL[victim.piece_type]
                        capturer_val = PIECE_VAL[before_board.piece_at(best_mv.from_square).piece_type]
                        defended = bool(before_board.attackers(not user_color, best_mv.to_square))
                        if not defended or (victim_val - capturer_val >= 200):
                            tags.append("missed_free_capture")
                            detail["free_piece"] = chess.piece_name(victim.piece_type).capitalize()
                            detail["free_square"] = chess.square_name(best_mv.to_square)
            except Exception:
                pass

        if not tags:
            tags.append("tactical_slip")

        primary_tag = tags[0]
        explanation = explain_issue(primary_tag, detail, user_color, san, best_san or "")

        best_mv_obj = None
        if best_san:
            try:
                best_mv_obj = before_board.parse_san(best_san)
            except Exception:
                pass

        issue = {
            "ply": i + 1,
            "moveno": moveno,
            "san": san,
            "from_square": chess.square_name(mv.from_square),
            "to_square": chess.square_name(mv.to_square),
            "best": best_san,
            "best_from": chess.square_name(best_mv_obj.from_square) if best_mv_obj else None,
            "best_to": chess.square_name(best_mv_obj.to_square) if best_mv_obj else None,
            "fen_before": fen_before,
            "before": before_val,
            "after": after_val,
            "before_fmt": format_eval(before_val),
            "after_fmt": format_eval(after_val),
            "loss": loss,
            "severity": severity,
            "phase": phase,
            "tags": tags,
            "primary_tag": primary_tag,
            "detail": detail,
            "explanation": explanation,
            "opp_reply": eval_moves[i + 1]["san"] if i + 1 < len(eval_moves) else None,
        }
        issues.append(issue)

    return issues
