# chesticles
Inspired from my indomitable will to beat my gf in chess <3 u ashy

A chess coach skill and small `chesticles` command for your Chess.com games.

The `chesticles` command pulls your public games, runs them through Stockfish, and spots your losing patterns: hung pieces, missed mates, opening slips, and what to play instead. Every mistake links straight to that exact move on Chess.com so you can test lines on the real board.

## how is this different from a normal chess.com review?

Chess.com's game review looks at one game and shows engine lines. That helps, but it stops there.

Chesticles looks at all your games together and finds patterns, like "you left this bishop hanging 4 times this month" or "you keep missing this opening move."

It also adapts to your rating and goals. If you are under 500, it focuses on single-move blunders and board vision. If you play blitz, it focuses on fast safe moves and clock management.

The skill is the core: it lets you talk back and forth with your coach. You can ask why a move was bad, ask for a simpler idea, ask "what if I played this instead," or keep digging into the same mistake until it makes sense. It also tracks your progress in `player_profile.md` across check-ins so you focus on one or two leaks at a time and see if you actually fixed them. The `chesticles` command does the data and engine work, and the skill turns those results into a conversation you can keep going.

## quick start

Open this repo in your AI CLI and just ask:

> "analyze my last 3 months of rapid games. my username is your_username"

That's it. Your AI CLI reads `SKILL.md`, installs any missing Python packages, sets up Stockfish if needed (or uses the built-in tactical evaluator), fetches your games, runs the analysis, and talks you through the results. If you don't mention your username, it will ask.

The repo already has the entry files most AI CLIs look for:

| Tool | Files |
|---|---|
| OpenCode | `opencode.jsonc`, `.opencode/agents/chesticles.md`, `SKILL.md` |
| Claude Code | `CLAUDE.md`, `SKILL.md` |
| Codex | `AGENTS.md`, `SKILL.md` |
| Gemini CLI | `GEMINI.md`, `SKILL.md` |
| Cursor | `.cursor/rules/chesticles.mdc`, `SKILL.md` |
| Kiro | `.kiro/steering/chesticles.md`, `AGENTS.md`, `SKILL.md` |
| GitHub Copilot | `.github/copilot-instructions.md`, `SKILL.md` |
| Windsurf | `.windsurfrules`, `SKILL.md` |
| anything else | point it at `SKILL.md` |

If a CLI still ignores it, just tell the CLI to read `SKILL.md`, or run `./chesticles run` yourself.

If your CLI wants the skill in its own folder, copy it there yourself so the repo stays clean. For example:

```bash
mkdir -p .claude/skills/chesticles && cp SKILL.md .claude/skills/chesticles/SKILL.md
```

For OpenCode, use `.opencode/skills/chesticles/SKILL.md`. For Kiro, use `.kiro/steering/chesticles.md`.

If you have a rival you want to prep against, mention their username too.

## run it yourself from the terminal

If you'd rather skip the AI chat and just use the `chesticles` command from your terminal:

```bash
pip install -r requirements.txt
```

```bash
cp templates/player_profile.template.md player_profile.md
```

Edit `player_profile.md` with your username (and optional rival):

```markdown
- **Your Chess.com Username:** `your_username`
- **Rival Chess.com Username:** `rival_username`
```

The profile also tracks your active habits, past blunder rates, and conquered leaks across check-ins.

Then run:

```bash
./chesticles run
```

On Windows use `python scripts/cli.py run`. It reads your profile, fetches your games, runs the analysis, and saves the coaching report to `reports/<username>_report.md` and `reports/<username>_report.json`.

Stockfish is optional. If it's not installed, `./chesticles run` uses the built-in tactical evaluator. Run `./chesticles setup-stockfish` to download it.

You can also pass flags directly:

```bash
# fetch, analyze, and build the report
./chesticles run --user your_username [--rival your_rival] [--months 3]

# fetch games only
./chesticles fetch --user your_username --months 3

# analyze already-downloaded games
./chesticles analyze --user your_username

# quick preview
./chesticles run --user your_username --limit 10

# one time control only (rapid, blitz, bullet, daily)
./chesticles analyze --user your_username --time-class rapid

# download Stockfish
./chesticles setup-stockfish
```

## privacy

It only uses the public Chess.com API. No password, OAuth token, or API key needed.
