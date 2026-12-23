# persian-money-check

**Converters turn one amount into another. Nobody checks that the amounts
in your paragraph agree with each other.** This is that check, as an Agent
Skill plus a zero-dependency Python auditor.

```text
قیمت ۵۰۰ هزار تومان (چهارصد هزار تومان) است.
اشتراک ۲ میلیون تومان معادل ۱۵ میلیون ریال می‌شود.
```

Both sentences are wrong, and each half looks fine alone — which is why
agents (and humans) ship them. The auditor extracts every تومان/ریال
amount from Persian prose, digits or number words, and proves restated
prices agree:

```console
$ python3 persian_money_check.py check --file draft.md
PMC-01 [error] the same price is stated twice and disagrees: «۵۰۰ هزار تومان» = ۵۰۰٬۰۰۰ تومان vs «چهارصد هزار تومان» = ۴۰۰٬۰۰۰ تومان
PMC-02 [error] تومان/ریال pair disagrees: «۲ میلیون تومان» = ۲۰٬۰۰۰٬۰۰۰ ریال, but «۱۵ میلیون ریال» = ۱۵٬۰۰۰٬۰۰۰ ریال (1 تومان = 10 ریال)
```

## Why this exists

Iran prices in two units at once: تومان in speech and shop windows, ریال
in banking and official documents, 1 تومان = 10 ریال. Persian product
pages routinely state both, or digits plus words. The failure modes are
mechanical and expensive: the ×10 copy error («۱۰۰ هزار تومان یعنی ۱۰۰ هزار
ریال»), the edited price whose parenthetical twin was not edited, the
میلیون/میلیارد slip on one side of a pair.

Existing tools convert: Persian Tools ships per-module skill cards
(`moneyWordsToNumber` parses one money phrase), parsi-mcp converts
ریال↔تومان as one tool among many, Flutter's persian-number-utility skill
guides app code. None of them reads a paragraph and audits whether its
amounts agree. That audit layer — the same layer
[persian-date-check](https://github.com/mohammad-abbasi-sh/persian-date-check)
adds for Jalali dates — is this repo.

## What it checks

| Code | Severity | Catches |
|---|---|---|
| PMC-01 | error | same price restated (parenthesis / معادل / یعنی) with a different value |
| PMC-02 | error | تومان/ریال pair that disagrees |
| PMC-03 | warning | redundant scale («۱٬۵۰۰ میلیون» → «۱٫۵ میلیارد») |
| PMC-04 | error | Arabic-Indic digits ٠-٩ in a Persian amount |
| PMC-05 | error | mixed digit scripts (۵0۰) |
| PMC-06 | error | English separators (`500,000`, `1.5 میلیون`), broken ٬ groups |
| PMC-07 | error | ASCII / percent-first (`۵۰%`, `%۵۰` → `۵۰٪`) |
| PMC-08 | warning | colloquial «تومن» in written text |
| PMC-09 | warning | ریال amount not a multiple of 10 — likely mislabelled تومان |
| PMC-11 | error | broken number-word scales («میلیون میلیون») |
| PMC-12 | warning | ambiguous «بیلیون» (10^9 vs 10^12) |

Word amounts are fully parsed, including «یک و نیم میلیون» (1.5M),
«نیم میلیون» (500k) and bare «هزار تومان». Unrelated amounts in one
sentence are never paired. Amounts without a unit are ignored — years and
counts are not money.

## Use it

No dependencies; Python 3.9+.

```console
# audit a file or stdin (exit 1 on errors; --json; --strict fails on warnings)
python3 skills/persian-money-check/scripts/persian_money_check.py check --file draft.md

# normalise digits/separators/percent/تومن — never touches a value or a mismatch
python3 skills/persian-money-check/scripts/persian_money_check.py fix --file draft.md

# one amount in every form
python3 skills/persian-money-check/scripts/persian_money_check.py convert "یک و نیم میلیون تومان"
python3 skills/persian-money-check/scripts/persian_money_check.py words 1500000
```

### Claude Code

Copy `skills/persian-money-check/` into `.claude/skills/` in your project
(or `~/.claude/skills/` for all projects). The skill tells the agent to run
the checker instead of converting money from memory.

### Claude.ai

Upload the skill zip (build it with
`cd skills && zip -r ../dist/persian-money-check-skill.zip persian-money-check`)
under Settings → Capabilities → Skills.

### Cursor / Windsurf / Cline / Continue

`cursor/persian-money-check.mdc` is the same content as a Cursor rule;
`cursor/README.md` covers the other agents.

## Tests

47 tests, no pytest required:

```console
python3 tests/test_persian_money_check.py
```

## Roadmap

- Amounts in tables/CSV price lists (column-unit agreement)
- «۵۰۰ تومن» spoken shorthand ambiguity (500 vs 500,000) as an opt-in warning
- Dari افغانی amounts (same digit/words engine, different unit)

## License

MIT. Sibling projects:
[persian-date-check](https://github.com/mohammad-abbasi-sh/persian-date-check) ·
[bidi-skills](https://github.com/mohammad-abbasi-sh/bidi-skills) ·
[rtl-i18n-check](https://github.com/mohammad-abbasi-sh/rtl-i18n-check)
