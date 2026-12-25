---
name: chesticles
description: Personal Chess.com coach that finds your losing patterns with Stockfish and gives plain lessons calibrated to your rating and goals.
---

# Chesticles: Personal Chess Coach & Blunder Analyzer

Chesticles turns any player's public Chess.com match history into actionable, plain-English coaching lessons powered by Stockfish.

## Prerequisites
1. **Player Configuration:** A `player_profile.md` or `config.json` file in the repo root (copy from `templates/`).
2. **Python Environment:** Python 3.10+ with `python-chess` and `requests`.
3. **Engine (Optional but Recommended):** Stockfish installed on the system (PATH or common locations) or auto-installed via `./chesticles setup-stockfish`. If Stockfish is missing, Chesticles automatically falls back to a built-in heuristic tactical evaluator.

---

## Standing Coaching Rules & Preferences

### 1. Direct Move Hyperlinks (Mandatory Preference)
Whenever discussing, reviewing, or highlighting specific moves, blunders, or tactics:
**Always provide direct deep hyperlinks to that exact moment/ply on Chess.com**:
- **Game Review / Analysis Link:** `https://www.chess.com/analysis/game/live/{game_id}?tab=analysis&move={ply}`
- **Direct Board Link:** `https://www.chess.com/game/live/{game_id}?move={ply}`
*(where `ply` is the 1-based half-move index: Move 1 White is ply 1, Move 1 Black is ply 2, Move 13 White is ply 25, etc.)*.
This allows the player to click directly into the position on Chess.com so you can discuss it together.

### 2. Strict Report Format Structure
In coaching reports, omit generic rating curves, castling tables, and full game dumps. Focus strictly on these two sections:
1. **Opening-by-Opening Breakdown:**
   - Summary table of main openings (White and Black).
   - "What you played" vs "What to play instead" (concrete moves and squares).
   - Clickable Chess.com game links with exact move plies.
   - Weave specific rival preparation lines directly into opening notes (if rival is configured).
2. **Where Blunders Happen:**
   - Focus on root leaks: hanging pieces (often 50%+ of all blunders), missed free captures, and allowed/missed mates in 1.
   - Interactive blunder replays, lessons, and quiz questions.

### 3. Plain Language, Elo Calibration & Goal Focus
- **Calibrate to Rating & Goal:** Adapt coaching advice to the player's rating level and target format:
  - **Sub-500 (Beginner):** Single-move blunder prevention, never hanging pieces, basic opening principles, King safety.
  - **Blitz / Bullet Focus:** Safe, quick candidate moves, pre-moves, clock management, avoiding time panics.
  - **500–1200 (Intermediate):** Simple tactics (forks, pins, skewers), exploiting opponent blunders, converting piece advantages.
- **Zero GM Jargon:** Avoid dense engine terms (e.g. "+0.8 due to superior bishop mobility on square b7"). Speak in everyday terms: *"You hung your queen,"* *"Your king was left unprotected in the center,"* *"You missed a free bishop."*
- **Focus on Root Leaks:** At beginner and intermediate levels (300–1200 Elo), games are decided by one-move piece blunders, King safety, and opening traps. Focus 80% of feedback on board vision and blunder checks.
- **Side-by-Side Contrast:** Always contrast **"What you played"** vs **"Play this instead"** with the single core principle behind it.

### 4. Accuracy & Data Integrity
- Never fabricate moves, FENs, evals, or game URLs.
- Always pull public data via the Chess.com Published-Data API with User-Agent header (`ChesticlesChessCoach/1.0`).
- Use `python-chess` for move validation/FENs and Stockfish for centipawn evaluations.
- Exclude aborted games. Flag unrated odds games separately so they don't skew standard stats.

### 5. Interactive Chessboard Rendering Rules
Follow these UI rules in all generated HTML/Canvas reports:
- **Use an HTML `<canvas>` 2D context** (HiDPI scaled by `Math.min(window.devicePixelRatio || 2, 3)`), **not** inline `<svg>`. Some host apps auto-invert hardcoded SVG fills in dark mode, which turns White pieces black and Black pieces white.
- **Draw pieces with `Path2D` vector shapes** (never Unicode chess glyphs like `♚♛♜♝♞♟`, which render as dark/emoji glyphs on macOS/iOS and ignore fill colors).
  - White pieces: `#FFFFFF` fill + `#1A1A1A` outline (stroke first, then fill).
  - Black pieces: `#1A1A1A` fill + `#F2F2F2` outline.
  - Board palette: Light squares `#EEE6D8`, dark squares `#9C8B78`, last-move highlight `rgba(232, 197, 71, 0.55)`.
  - Arrows: Must make chess sense. Red (`#E5484D`, 90% opacity) for played blunder; green (`#30A46C`, 90% opacity) for best move. Move-by-move steppers show the move played (`from -> to`); ideal setups show piece scope/attack diagonals.
  - Orientation: Board oriented to player color (White at bottom when White, Black at bottom when Black).
  - Chess.com Analysis Links: Pass full PGN + `move` index (e.g. `https://www.chess.com/analysis?pgn=...&move=X`) so the player opens on the ideal position but can step backwards and experiment freely.

---

## Agent Workflow

When the user asks for a game review, opening analysis, or coaching advice:

### Step 1: Read Configuration
Check for `player_profile.md` or `config.json` in the workspace root.
- If neither exists, ask the user for their Chess.com username and optional rival.

### Step 2: Run Analysis
If Python packages are missing, install them first with `pip install -r requirements.txt`. If Stockfish is missing, you can install it with `./chesticles setup-stockfish` or let the analysis use the built-in tactical evaluator.

Execute the CLI tool in the workspace terminal:
```bash
./chesticles run --user <username> [--rival <rival>] [--months 3]
```
If you only need to analyze already-downloaded games:
```bash
./chesticles analyze --user <username>
```

### Step 3: Present Coaching Feedback
Using the results from the CLI and `reports/<username>_report.json`, deliver the coaching report following the strict 2-section format above.
Point the player to the interactive HTML report at `reports/<username>_report.html` for board stepper and quiz mode.
