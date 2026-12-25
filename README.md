# chesticles

A chess coach skill and CLI for your Chess.com games.

It pulls your public games, runs them through Stockfish, and shows you where you're actually losing: hung pieces, missed mates, opening slips, and the move you should've played instead. Every mistake links to that exact ply on Chess.com. It also builds an interactive report you can click through in the browser.

## how is this different from a normal chess.com review?

Chess.com review looks at one game and shows engine lines. That helps, but it stops there.

Chesticles looks at all your games together and finds patterns, like "you left this bishop hanging 4 times this month" or "you keep missing this opening move." The skill is the important part: it lets you talk back and forth with your coach. You can ask why a move was bad, ask for a simpler idea, ask "what if I played this instead," or keep digging into the same mistake until it makes sense. The CLI handles the data and engine work, and the skill turns it into a conversation you can keep going.

## quick start

1. Install deps:

```bash
pip install -r requirements.txt
```

2. Add your Chess.com username:

```bash
cp templates/player_profile.template.md player_profile.md
```

Edit `player_profile.md`:

```markdown
- **Your Chess.com Username:** `your_username`
- **Rival Chess.com Username:** `rival_username`
```

3. Run it:

```bash
./chesticles run
```

On Windows use `python scripts/cli.py run`. It reads your profile, fetches your games, analyzes them, and writes the report to `reports/<username>_report.html` (plus a JSON version).

Stockfish is optional. Grab it with `./chesticles setup-stockfish`, or skip it and use the built-in tactical evaluator.

## use it as an AI skill

The skill is in `SKILL.md`. This repo also includes the usual entry files so most AI CLIs pick it up as soon as you open the repo:

| Tool | Files |
|---|---|
| OpenCode | `opencode.jsonc`, `.opencode/agents/chesticles.md`, `SKILL.md` |
| Claude Code | `CLAUDE.md`, `SKILL.md` |
| Codex | `AGENTS.md`, `SKILL.md` |
| Gemini CLI | `GEMINI.md`, `SKILL.md` |
| Cursor | `.cursor/rules/chesticles.mdc`, `SKILL.md` |
| GitHub Copilot | `.github/copilot-instructions.md`, `SKILL.md` |
| Windsurf | `.windsurfrules`, `SKILL.md` |
| anything else | point it at `SKILL.md` or run `./chesticles run` |

Then just ask normally, like:

> "analyze my last 3 months and tell me where I'm leaking rating points"

## cli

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

Only uses the public Chess.com API. No password, OAuth token, or API key needed.
