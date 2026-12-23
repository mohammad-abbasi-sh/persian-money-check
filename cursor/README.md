# Using persian-money-check in Cursor and other agents

## Cursor

Copy `persian-money-check.mdc` into your project's `.muse/rules/`
folder. It activates on Markdown/text/HTML/JSON files. For the checker
itself, clone this repo (or copy
`skills/persian-money-check/scripts/persian_money_check.py` anywhere) and
run it with `python3` — standard library only, no install step.

## Windsurf

Copy the body of `persian-money-check.mdc` (everything below the `---`
frontmatter) into `.windsurf/rules/persian-money-check.md`, or append it
to your global rules. Point the rule at wherever you cloned the script.

## Cline

Copy the same body into `.muserules/persian-money-check.md` in your
project (Cline reads every file in `.muserules/`).

## Continue

Add a rule file under `.continue/rules/persian-money-check.md` with the
same body; Continue loads workspace rules automatically. Alternatively
reference it from `config.yaml` under `rules:`.

## Claude Code / Claude.ai

See the main README: copy `skills/persian-money-check/` into
`.claude/skills/` (Claude Code) or upload the release zip in
Settings → Capabilities → Skills (Claude.ai).
