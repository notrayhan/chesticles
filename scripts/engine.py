"""Chess position evaluator for Chesticles.

Wraps Stockfish engine via python-chess with automatic path detection,
and provides a heuristic tactical evaluator fallback when Stockfish is absent.
"""

import os
import platform
import shutil
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

import chess
import chess.engine

try:
    from .config import find_stockfish, REPO_ROOT
except ImportError:
    try:
        from config import find_stockfish, REPO_ROOT
    except ImportError:
        from scripts.config import find_stockfish, REPO_ROOT

BIN_DIR = REPO_ROOT / "bin"


def get_platform_info():
    system = platform.system().lower()
    machine = platform.machine().lower()

    if machine in ["x86_64", "amd64"]:
        arch = "x86-64"
    elif machine in ["arm64", "aarch64"]:
        arch = "arm64"
    else:
        arch = machine

    return system, arch


def get_stockfish_download_url(system, arch):
    tag = "sf_19"
    base = f"https://github.com/official-stockfish/Stockfish/releases/download/{tag}"

    if system == "linux":
        if arch == "x86-64":
            return f"{base}/stockfish-linux-x86-64-universal.tar.gz"
        elif arch == "arm64":
            return f"{base}/stockfish-linux-arm64-universal.tar.gz"
    elif system == "darwin":  # macOS
        return f"{base}/stockfish-macos-universal.tar.gz"
    elif system == "windows":
        if arch == "x86-64":
            return f"{base}/stockfish-windows-x86-64-universal.zip"
        elif arch == "arm64":
            return f"{base}/stockfish-windows-arm64-universal.zip"

    return None


def setup_stockfish(force=False):
    """Downloads and configures the official Stockfish binary if not installed."""
    BIN_DIR.mkdir(parents=True, exist_ok=True)
    target_link = BIN_DIR / ("stockfish.exe" if platform.system().lower() == "windows" else "stockfish")

    if not force and target_link.is_file() and os.access(target_link, os.X_OK):
        print(f"[stockfish] Stockfish already available at {target_link}")
        return str(target_link)

    system, arch = get_platform_info()
    url = get_stockfish_download_url(system, arch)

    if not url:
        print(f"[stockfish] No prebuilt Stockfish release found for {system} / {arch}.")
        print("[stockfish] Please install Stockfish via your package manager (e.g. apt install stockfish / brew install stockfish).")
        return None

    print(f"[stockfish] Downloading official Stockfish binary for {system}-{arch}...")
    archive_path = BIN_DIR / ("download.zip" if url.endswith(".zip") else "download.tar.gz")

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Chesticles-Stockfish-Setup/1.0"})
        with urllib.request.urlopen(req) as response, open(archive_path, "wb") as out_file:
            shutil.copyfileobj(response, out_file)

        print("[stockfish] Extracting executable...")
        extracted_binary = None

        if str(archive_path).endswith(".zip"):
            with zipfile.ZipFile(archive_path, "r") as zf:
                for member in zf.namelist():
                    if member.endswith(".exe") and "stockfish" in member.lower():
                        zf.extract(member, BIN_DIR)
                        extracted_binary = BIN_DIR / member
                        break
        else:
            with tarfile.open(archive_path, "r:*") as tf:
                for member in tf.getmembers():
                    if member.isfile() and "stockfish" in member.name.lower() and not member.name.endswith(".txt"):
                        tf.extract(member, BIN_DIR)
                        extracted_binary = BIN_DIR / member.name
                        break

        if archive_path.is_file():
            archive_path.unlink()

        if extracted_binary and extracted_binary.is_file():
            extracted_binary.chmod(0o755)
            if extracted_binary != target_link:
                if target_link.is_file() or target_link.is_symlink():
                    target_link.unlink()
                try:
                    target_link.symlink_to(extracted_binary.name)
                except OSError:
                    shutil.copy2(extracted_binary, target_link)

            print(f"[stockfish] Successfully set up Stockfish at: {target_link}")
            return str(target_link)
        else:
            print("[stockfish] Extraction failed: could not locate binary in archive.")
            return None

    except Exception as e:
        print(f"[stockfish] Download failed: {e}")
        return None


MATE_SCORE = 10000
PIECE_VAL = {
    chess.PAWN: 100,
    chess.KNIGHT: 310,
    chess.BISHOP: 320,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 0,
}


def format_eval(score_cp):
    """Formats centipawn evaluation into human-readable string."""
    if score_cp >= MATE_SCORE - 100:
        moves_to_mate = MATE_SCORE - score_cp
        return f"Mate in {moves_to_mate}"
    elif score_cp <= -MATE_SCORE + 100:
        moves_to_mate = MATE_SCORE + score_cp
        return f"Getting mated in {moves_to_mate}"
    return f"{score_cp / 100:+.1f}"


def see_hanging(board, color):
    """Returns list of pieces belonging to color that are hanging.

    A piece is hanging if:
    1. It is attacked and completely undefended.
    2. Or it is attacked by a piece of lower value (e.g. Queen attacked by Knight).
    """
    hanging = []
    for sq in chess.SQUARES:
        piece = board.piece_at(sq)
        if not piece or piece.color != color or piece.piece_type == chess.KING:
            continue
        attackers = board.attackers(not color, sq)
        if not attackers:
            continue
        defenders = board.attackers(color, sq)
        val = PIECE_VAL[piece.piece_type]
        if not defenders:
            hanging.append((sq, piece, "undefended"))
        else:
            cheapest_attacker = min(PIECE_VAL[board.piece_at(a).piece_type] for a in attackers)
            if cheapest_attacker < val and val >= 300:
                hanging.append((sq, piece, "attacked by cheaper piece"))
    return hanging


def heuristic_evaluate(board, pov_color):
    """Fast rule-based tactical evaluation when Stockfish is not available."""
    if board.is_game_over():
        if board.is_checkmate():
            # Side to move was checkmated
            winner = not board.turn
            return (MATE_SCORE if winner == pov_color else -MATE_SCORE), None

        return 0, None  # Stalemate, repetition, etc.

    # Check for mate in 1
    for move in board.legal_moves:
        board.push(move)
        is_mate = board.is_checkmate()
        board.pop()
        if is_mate:
            score = MATE_SCORE - 1 if board.turn == pov_color else -MATE_SCORE + 1
            san = board.san(move)
            return score, move

    # Material balance
    w_mat = sum(PIECE_VAL[p.piece_type] for sq, p in board.piece_map().items() if p.color == chess.WHITE)
    b_mat = sum(PIECE_VAL[p.piece_type] for sq, p in board.piece_map().items() if p.color == chess.BLACK)
    mat_score = (w_mat - b_mat) if pov_color == chess.WHITE else (b_mat - w_mat)

    # Tactical penalty for hanging pieces
    my_hanging = see_hanging(board, pov_color)
    opp_hanging = see_hanging(board, not pov_color)

    # If it is opponent's turn and my piece is hanging, it will likely be captured
    tactical_adj = 0
    if board.turn != pov_color and my_hanging:
        worst_loss = max(PIECE_VAL[p.piece_type] for _, p, _ in my_hanging)
        tactical_adj -= int(worst_loss * 0.9)
    elif board.turn == pov_color and opp_hanging:
        best_win = max(PIECE_VAL[p.piece_type] for _, p, _ in opp_hanging)
        tactical_adj += int(best_win * 0.9)

    score = mat_score + tactical_adj
    score = max(-MATE_SCORE + 100, min(MATE_SCORE - 100, score))

    # Pick a sensible move (capture of highest value or simple development)
    best_move = None
    best_gain = -99999
    for move in board.legal_moves:
        gain = 0
        if board.is_capture(move):
            target = board.piece_at(move.to_square)
            if target:
                gain = PIECE_VAL[target.piece_type]
        if gain > best_gain:
            best_gain = gain
            best_move = move

    if not best_move and board.legal_moves:
        best_move = next(iter(board.legal_moves))

    return score, best_move


class ChessEvaluator:
    """Manages Stockfish UCI engine or heuristic fallback."""

    def __init__(self, stockfish_path=None, depth=12, threads=2, hash_mb=64):
        self.depth = depth
        self.engine = None
        self.is_stockfish = False
        self.cache = {}

        sf_path = stockfish_path or find_stockfish()
        if sf_path:
            try:
                self.engine = chess.engine.SimpleEngine.popen_uci(sf_path)
                self.engine.configure({"Threads": threads, "Hash": hash_mb})
                self.is_stockfish = True
                print(f"[engine] Using Stockfish engine: {sf_path} (depth={depth})", file=sys.stderr)
            except Exception as e:
                print(f"[warning] Failed to launch Stockfish at '{sf_path}': {e}. Falling back to heuristic evaluator.", file=sys.stderr)
                self.engine = None

        if not self.engine:
            print("[engine] Stockfish not found. Using built-in tactical evaluator.", file=sys.stderr)

    def evaluate(self, board, pov_color):
        """Evaluates board position from pov_color.

        Returns (score_cp, best_move_san, best_move_obj).
        """
        fen_key = (board.fen(), pov_color)
        if fen_key in self.cache:
            return self.cache[fen_key]

        if board.is_game_over():
            if board.is_checkmate():
                winner = not board.turn
                score = MATE_SCORE if winner == pov_color else -MATE_SCORE
            else:
                score = 0
            res = (score, None, None)
            self.cache[fen_key] = res
            return res

        if self.is_stockfish and self.engine:
            try:
                limit = chess.engine.Limit(depth=self.depth)
                info = self.engine.analyse(board, limit)
                raw_score = info.get("score")
                best_move = info.get("pv", [None])[0] if info.get("pv") else None

                if raw_score is not None:
                    pov_score = raw_score.pov(pov_color)
                    if pov_score.is_mate():
                        m = pov_score.mate()
                        score = (MATE_SCORE - abs(m)) * (1 if m > 0 else -1)
                    else:
                        score = max(-MATE_SCORE + 100, min(MATE_SCORE - 100, pov_score.score()))
                else:
                    score, _ = heuristic_evaluate(board, pov_color)

                best_san = board.san(best_move) if best_move else None
                res = (score, best_san, best_move)
                self.cache[fen_key] = res
                return res
            except Exception as e:
                # If engine errors out on a move, fallback
                score, bm = heuristic_evaluate(board, pov_color)
                res = (score, board.san(bm) if bm else None, bm)
                self.cache[fen_key] = res
                return res
        else:
            score, bm = heuristic_evaluate(board, pov_color)
            res = (score, board.san(bm) if bm else None, bm)
            self.cache[fen_key] = res
            return res

    def close(self):
        if self.engine:
            try:
                self.engine.quit()
            except Exception:
                pass
            self.engine = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
