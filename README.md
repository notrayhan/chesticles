# chesticles

A chess coach skill and small CLI for your Chess.com games.

You give it your Chess.com username, it pulls your public games, runs them through Stockfish, and points out where you're actually losing games. No `+0.7 positional advantage` nonsense. It tells you things like "you hung your queen here" and shows you what you should have played instead.

The main idea is in `SKILL.md`: a skill that tells an AI agent how to review your games, find recurring mistakes, and link straight to the exact move on Chess.com. The CLI does the actual fetching, engine work, and report building, so it also runs fine in a plain terminal with no AI involved.

## what it does

- Pulls your public Chess.com archives. No password or API key needed.
- Runs Stockfish on your games. If you don't have Stockfish installed, it falls back to a simple tactical evaluator so it still works.
- Finds blunders: moves that drop 3+ pawns, plus missed mates and allowed mates in 1.
- Groups mistakes into useful categories: hung a piece, left a piece hanging, missed a free capture, opening slip, etc.
- Shows an opening scorecard with win rates and average eval after move 10, so you can see which openings actually work for you.
- Pairs "what you played" with "play this instead", plus a direct link to that exact ply on Chess.com.
- Builds an interactive HTML report at `reports/<username>_report.html` with a board stepper, arrows, quiz mode, and filters.

## quick start

1. Install the Python deps:

```bash
pip install -r requirements.txt
```

2. Set up your profile:

```bash
cp templates/player_profile.template.md player_profile.md
```

Open `player_profile.md` and add your Chess.com username (and a rival if you want):

```markdown
- **Your Chess.com Username:** `your_username`
- **Rival Chess.com Username:** `rival_username`
```

3. Run it:

```bash
./chesticles run
```

On Windows, or if `./chesticles` isn't executable, use `python scripts/cli.py run` instead.

That reads your `player_profile.md`, fetches your games, runs the analysis, prints a summary, and writes the report to `reports/`. You can also let it grab Stockfish for you:

```bash
./chesticles setup-stockfish
```

Stockfish is optional. Without it you get the simpler tactical evaluator.

## using it as an AI skill

The full coaching skill is in `SKILL.md`. The repo also has the usual entry files so most AI CLIs pick it up without any extra setup:

| Tool | Files it reads |
|---|---|
| OpenCode | `opencode.jsonc`, `.opencode/agents/chesticles.md`, `SKILL.md` |
| Claude Code | `CLAUDE.md`, `SKILL.md` |
| Codex | `AGENTS.md`, `SKILL.md` |
| Gemini CLI | `GEMINI.md`, `SKILL.md` |
| Cursor | `.cursor/rules/chesticles.mdc`, `SKILL.md` |
| GitHub Copilot | `.github/copilot-instructions.md`, `SKILL.md` |
| Windsurf | `.windsurfrules`, `SKILL.md` |
| anything else | point it at `SKILL.md`, or just run `./chesticles run` |

Once it's loaded, just ask in normal words:

> "analyze my last 3 months and tell me where I'm leaking rating points"

> "which openings do best for me after move 10?"

> "how do I beat my rival?"

## cli

If you'd rather skip `player_profile.md` and pass flags directly:

```bash
# fetch, analyze, and build the report
./chesticles run --user your_username [--rival your_rival] [--months 3]

# just fetch new games
./chesticles fetch --user your_username --months 3

# re-run analysis on games you already downloaded
./chesticles analyze --user your_username

# quick preview on 10 games
./chesticles run --user your_username --limit 10

# only look at one time control
./chesticles analyze --user your_username --time-class rapid

# download Stockfish
./chesticles setup-stockfish
```

## repo layout

```text
├── player_profile.md           your username, rival, and goals
├── config.json                 optional JSON overrides
├── chesticles                  CLI wrapper
├── SKILL.md                    the main coaching skill
├── AGENTS.md / CLAUDE.md / GEMINI.md / ...
│                               entry files for different AI CLIs
├── templates/                  profile and config templates
├── scripts/
│   ├── cli.py                  command-line entry point
│   ├── coach.py                analysis and coaching logic
│   ├── fetch.py                Chess.com API fetcher and cache
│   ├── engine.py               Stockfish setup/eval plus fallback
│   ├── classify.py             blunder categories and explanations
│   ├── openings.py             opening detection and stats
│   └── export_report.py        HTML canvas report builder
├── reports/                    generated JSON and HTML reports
└── .opencode/agents/chesticles.md
                                OpenCode agent persona
```

## privacy

It only uses the public Chess.com Published-Data API. That's the same info anyone can see on your public profile. No password, OAuth token, or API key is ever asked for or stored.
