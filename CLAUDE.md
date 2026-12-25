# Chesticles — Chess Coach Skill & CLI

Read `SKILL.md` in the repo root first—the full AI coaching skill and rules live there.

Quick workflow:
1. Check for `player_profile.md` or `config.json`; if missing, ask for the Chess.com username (and optional rival).
2. Run `./chesticles run --user <username> [--rival <rival>] [--months 3]` (or `python scripts/cli.py run ...`).
3. Present the plain-English coaching report from `reports/<username>_report.json` with direct Chess.com move hyperlinks, and point the user to `reports/<username>_report.html`.

This repo includes the OpenCode agent in `.opencode/agents/chesticles.md`; all core logic works standalone from any terminal.
