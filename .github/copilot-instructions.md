# Chesticles — Chess Coach Skill & CLI

Read `SKILL.md` in the repo root for the full AI chess-coaching skill and rules.

When asked to review games or improve at chess:
1. Get the Chess.com username (and optional rival) from `player_profile.md` / `config.json` or ask.
2. Run `./chesticles run --user <username> [--rival <rival>] [--months 3]` (or `python scripts/cli.py run ...`).
3. Deliver plain-English coaching using `reports/<username>_report.json`, with direct Chess.com move hyperlinks and a pointer to `reports/<username>_report.html`.
