# Chesticles: Chess Coach AI Skill & Standalone CLI

Chesticles is an **AI chess-coaching skill** (`SKILL.md`) backed by a standalone Python CLI. It turns your public Chess.com match history into actionable, plain-English coaching lessons.

The skill is the core of the idea: it teaches an AI agent how to analyze games, find recurring blunder patterns, require exact move links, and deliver plain-language "What you played" vs "Play this instead" lessons. The CLI does the heavy lifting (Chess.com API, Stockfish, HTML report) in any terminal—no AI agent required.

Works with **plain terminal use, OpenCode, Claude Code, Codex, Gemini CLI, Cursor, or any other CLI**.

Instead of confusing you with grandmaster engine jargon (`+0.7 positional edge`), Chesticles uncovers your recurring leaks: **hung pieces, missed mates, and opening traps**—and shows you exactly what to play instead.

---

## ⚡ 3-Minute Quickstart

### 1. Install Requirements
```bash
pip install -r requirements.txt
```
*(Optional: Run `./chesticles setup-stockfish` to auto-download the official Stockfish engine, or skip it to use the built-in tactical evaluator).*

### 2. Plug In Your Info
Copy the template and add your Chess.com username (and optional rival):
```bash
cp templates/player_profile.template.md player_profile.md
```
Open `player_profile.md` and enter your username:
```markdown
- **Your Chess.com Username:** `your_username`
- **Rival Chess.com Username:** `rival_username` (optional)
```

### 3. Run Chesticles
The core CLI works directly in any terminal—no AI agent needed:
```bash
./chesticles run
```
*(On Windows or if the wrapper isn't executable: `python scripts/cli.py run`.)*

Chesticles automatically reads your `player_profile.md`, fetches your games, runs the analysis, prints the coaching summary, and generates your interactive HTML report.

**Or use it inside your favorite AI CLI:**
Open this repository in OpenCode, Claude Code, Codex, Gemini CLI, Cursor, etc. The repo ships with:
- `SKILL.md` — the core AI chess-coaching skill (YAML frontmatter with `name: chesticles` + full coaching/analysis rules)
- `.opencode/agents/chesticles.md` — OpenCode agent persona (loaded automatically via `opencode.jsonc`)
- `AGENTS.md` — concise agent instructions for CLIs that read `AGENTS.md`

For other skill-capable CLIs, point your tool at this repo or copy `SKILL.md` into its skills directory (e.g. `.claude/skills/chesticles/SKILL.md` or your CLI's equivalent). Then ask naturally:
> *"Analyze my last 3 months of games and show me where I'm leaking rating points."*  
> *"What openings give me the best positions after move 10?"*  
> *"How do I beat my rival?"*

---

## 🤖 Out-of-the-Box AI CLI Support

The standalone CLI works in every terminal. For AI CLIs, Chesticles ships the matching entry files so agents pick up the skill automatically:

| CLI / Tool | Auto-read entry file |
|---|---|
| OpenCode | `opencode.jsonc` + `.opencode/agents/chesticles.md` + `SKILL.md` |
| Claude Code | `CLAUDE.md` + `SKILL.md` |
| Codex | `AGENTS.md` + `SKILL.md` |
| Gemini CLI | `GEMINI.md` + `SKILL.md` |
| Cursor | `.cursor/rules/chesticles.mdc` + `SKILL.md` |
| GitHub Copilot | `.github/copilot-instructions.md` + `SKILL.md` |
| Windsurf | `.windsurfrules` + `SKILL.md` |
| Any other agent | Point it at `SKILL.md` or run `./chesticles run` directly |

The full coaching logic lives in `SKILL.md`; the other files are lightweight pointers so the skill travels with the repo.

---

## 🔍 What Chesticles Does

* **Direct Chess.com Move Hyperlinks:** Every mistake and lesson includes a clickable deep link directly to that exact ply in Chess.com Game Review (`.../live/12345?tab=analysis&move=24`).
* **Root Leak Detection:** Classifies blunders (drops of ≥ 3.0 pawns) into clear categories:
  - **Hung piece:** Moved to an attacked/undefended square.
  - **Left piece hanging:** Moved another piece and left something behind.
  - **Allowed or missed mate in 1:** King safety slips.
  - **Missed free capture:** Left material on the board.
* **Opening Scorecard:** Evaluates win rates and average engine scores after Move 10 across all your openings so you know which setups actually work for you.
* **"What You Played" vs "Play This Instead":** Visual, side-by-side move comparisons with plain-English reasoning.
* **Interactive HTML5 Report (`reports/<user>_report.html`):**
  - HiDPI vector chessboard (no dark mode color inversion or broken emoji pieces).
  - Move stepper (`First`, `Prev`, `⚡ Key Move`, `Next`, `Last`).
  - Red / Green move arrows.
  - **Quiz Mode:** Hide the engine move to practice finding the best tactic yourself!
  - Filter by Hung Pieces, Opening Slips, Mate in 1, or vs Rival.

---

## 🛠️ CLI Reference

If you prefer using command-line arguments instead of `player_profile.md`:

```bash
# Full automated run (fetch + analyze + report)
./chesticles run --user your_username [--rival your_rival] [--months 3]

# Fetch new games only
./chesticles fetch --user your_username --months 3

# Re-run analysis on already-downloaded games
./chesticles analyze --user your_username

# Fast 10-game preview
./chesticles run --user your_username --limit 10

# Filter to one time control (rapid, blitz, bullet, daily)
./chesticles analyze --user your_username --time-class rapid

# Download official Stockfish engine binary
./chesticles setup-stockfish
```

---

## 📂 Repository Layout

```text
├── player_profile.md           <-- Your username, rival, and goals (copied from template)
├── config.json                 <-- Optional JSON configuration overrides
├── chesticles                  <-- Standalone CLI executable
├── AGENTS.md                   <-- Compact instructions for any AI CLI
├── SKILL.md                    <-- Core AI coaching skill (agent-agnostic)
├── CLAUDE.md / GEMINI.md       <-- Auto-read pointers for Claude Code / Gemini CLI
├── .cursor/ .github/ .windsurfrules <-- Auto-read pointers for Cursor, Copilot, Windsurf
├── templates/
│   ├── player_profile.template.md
│   └── config.template.json
├── scripts/
│   ├── cli.py                  <-- CLI parser and commands
│   ├── coach.py                <-- Master coaching & leak analysis engine
│   ├── fetch.py                <-- Chess.com public API archive fetcher
│   ├── engine.py               <-- Stockfish UCI engine, auto-installer & fallback
│   ├── classify.py             <-- Tactical blunder & leak categorization
│   ├── openings.py             <-- Opening family detection & move-10 stats
│   └── export_report.py        <-- Standalone HTML5 canvas report generator
├── reports/                    <-- Generated JSON and interactive HTML reports
└── .opencode/
    └── agents/
        └── chesticles.md       <-- Dedicated Chesticles coach persona
```

---

## 🔒 Privacy

Chesticles uses the free, public Chess.com Published-Data API. No account password, OAuth token, or API key is ever required or stored.
