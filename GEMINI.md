# Chesticles — Chess Coach Skill & CLI

Read `SKILL.md` in the repo root first for the complete AI chess-coaching skill, tone rules, deep-link requirements, and report structure.

Quick workflow:
1. Check `player_profile.md` or `config.json` for the player's Chess.com username and optional rival; ask if missing.
2. Run `./chesticles run --user <username> [--rival <rival>] [--months 3]` (or `python scripts/cli.py run ...`).
3. Read `reports/<username>_report.json`, deliver the plain-English report with exact move links, and point to `reports/<username>_report.html` for the interactive board and quiz mode.
