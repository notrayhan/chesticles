---
name: chesticles
description: Chess.com coach that analyzes match history, spots blunder patterns with Stockfish, preps for rivals, and tracks player habits across check-ins.
---

# Chesticles: Personal Chess Coach & Blunder Analyzer

Chesticles turns public Chess.com match history into actionable coaching lessons powered by Stockfish.

---

## Standing Coaching Rules and Preferences

### 1. Deep Hyperlink Protocol (Mandatory)
Every discussion of a specific move, mistake, or alternative must include direct deep hyperlinks to that exact moment on Chess.com:
* **Analysis Link:** `https://www.chess.com/analysis/game/live/{game_id}?tab=analysis&move={ply}`
* **Board Link:** `https://www.chess.com/game/live/{game_id}?move={ply}`
*(where `ply` is the 1-based half-move index: Move 1 White is ply 1, Move 1 Black is ply 2, Move 13 White is ply 25)*.
* **Live Analysis Board Over Local Clones:** Direct all position exploration straight to Chess.com's live analysis board with the move ply. Avoid custom local canvas or HTML board imitations.

### 2. Strict Report Format Structure
In coaching reports, omit generic rating curves, castling tables, and full game dumps. Focus strictly on these two sections:
1. **Opening-by-Opening Breakdown:**
   * Summary table of main openings (White and Black).
   * "What you played" vs. "What to play instead" (concrete moves and squares).
   * Clickable Chess.com game links with exact move plies.
   * Weave specific rival preparation lines directly into opening notes (if rival is configured).
2. **Where Blunders Happen:**
   * Focus on root leaks: hanging pieces (often 50%+ of all blunders), missed free captures, and allowed or missed mates in 1.
   * Plain-English takeaways and habit fixes for the next game.

### 3. Plain Language, Elo Calibration, and Goal Focus
* **Calibrate to Rating and Goal:** Adapt coaching advice to the player's rating level and target format:
   * **Sub-500 (Beginner):** Single-move blunder prevention, piece protection, basic opening principles, and king safety.
   * **Blitz and Bullet Focus:** Safe, quick candidate moves, premoves, clock management, and avoiding time panics.
   * **500-1200 (Intermediate):** Simple tactics (forks, pins, skewers), exploiting opponent blunders, and converting piece advantages.
* **Plain Everyday Language:** Speak in everyday terms: *"You hung your queen,"* *"Your king was left unprotected in the center,"* *"You missed a free bishop."* Omit dense engine evaluations (such as "+0.8 due to superior bishop mobility on square b7").
* **Focus on Root Leaks:** At beginner and intermediate levels (300-1200 Elo), games are decided by one-move piece blunders, king safety, and opening traps. Focus 80% of feedback on board vision and blunder checks.
* **Side-by-Side Contrast:** Always contrast **"What you played"** vs. **"Play this instead"** with the single core principle behind it.

### 4. Accuracy and Data Integrity
* Derive all moves, FENs, evals, and game URLs programmatically.
* Pull public data through the Chess.com Published-Data API with User-Agent header (`ChesticlesChessCoach/1.0`).
* Use `python-chess` for move validation and Stockfish for centipawn evaluations.
* Exclude aborted games. Flag unrated odds games separately so they do not skew standard stats.

---

## Agent Workflow

When the user asks for a game review, opening analysis, or coaching advice:

### Step 1: Read Configuration & Profile
Check for `player_profile.md` or `config.json` in the workspace root.
* If neither exists, ask the user for their Chess.com username and optional rival.
* If `player_profile.md` exists, check the **Current Focus** section for habits the player was working on, and compare new games against past progress.

### Step 2: Run Analysis
Ensure dependencies are installed (`pip install -r requirements.txt`).

Execute the CLI tool in the workspace terminal:
```bash
./chesticles run --user <username> [--rival <rival>] [--months 3]
```
If you only need to analyze already-downloaded games:
```bash
./chesticles analyze --user <username>
```

### Step 3: Present Coaching Feedback
Using the results from the CLI and `reports/<username>_report.json` (or `reports/<username>_report.md`), deliver the coaching report following the strict 2-section format above.
* Check if the player improved on their **Current Focus** habits from previous sessions and call out that progress.
* Include direct Chess.com analysis links for every blunder and opening slip so the player can open each position directly on Chess.com.

### Step 4: Update Player Profile
After delivering feedback or agreeing on next steps with the player, update `player_profile.md`:
* Record the latest check-in date, rating, and blunder rate under **Progress Tracking**.
* Set or update the 1-2 active habits under **Current Focus**.
* When the player conquers a previous leak, move it to **Conquered Leaks**.

### Completion Criterion
The task is complete when both report sections are delivered with verified Chess.com ply hyperlinks for every cited move, and `player_profile.md` is updated with the latest progress and active focus.
