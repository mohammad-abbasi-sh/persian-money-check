---
name: persian-money-check
description: Audit تومان/ریال amounts inside Persian prose — extract every amount (digits or words), prove restated prices agree (digit vs words, تومان vs ریال), and flag Arabic-Indic digits, English separators, ASCII percent and colloquial تومن. Use whenever writing or reviewing Persian prices, invoices, product pages, discount copy or any text with Iranian money amounts. Never convert تومان/ریال or spell an amount in words from memory — run the bundled zero-dependency script.
---

# Persian Money Check

Converters turn one amount into another. The expensive errors are not in
conversion — they are in **agreement**: a price stated twice in one sentence
where the two halves disagree, each looking fine alone.

- «۵۰۰ هزار تومان (چهارصد هزار تومان)» — digit half ≠ word half
- «۲ میلیون تومان معادل ۱۵ میلیون ریال» — 2M تومان is 20M ریال, not 15M
- «۱۰۰ هزار تومان یعنی ۱۰۰ هزار ریال» — the classic ×10 copy error

This skill ships a deterministic auditor (`scripts/persian_money_check.py`,
Python stdlib only) that extracts every تومان/ریال amount from prose —
digits or Persian number words, including «یک و نیم میلیون» — and checks
them against each other and against Persian formatting rules.

## Workflow

1. Before publishing Persian text that contains prices, run:
   `python3 scripts/persian_money_check.py check --file draft.md`
   (or pipe text on stdin; `--json` for structured output; exit 1 on errors,
   `--strict` makes warnings fail too).
2. Fix every **error**. For PMC-01/PMC-02 mismatches, ask which side is the
   real price — never guess, and never let `fix` touch them (it won't).
3. `python3 scripts/persian_money_check.py fix --file draft.md` normalises
   only safe things: digit script, ٬/٫ separators, ٪ placement, تومن→تومان.
4. To state an amount in another form, use the tool, not memory:
   - `convert "یک و نیم میلیون تومان"` → تومان / ریال / formatted / words
   - `words 1500000` → «یک میلیون و پانصد هزار تومان» + ریال equivalent

## Rules (PMC-01 … PMC-12)

| Code | Severity | Catches |
|---|---|---|
| PMC-01 | error | same price restated (parenthesis / معادل / یعنی) with a different value — digit vs words or digit vs digit |
| PMC-02 | error | تومان/ریال pair that disagrees (1 تومان = 10 ریال) |
| PMC-03 | warning | redundant scale: «۱٬۵۰۰ میلیون» instead of «۱٫۵ میلیارد» |
| PMC-04 | error | Arabic-Indic digits ٠-٩ in a Persian amount |
| PMC-05 | error | mixed digit scripts in one amount (۵0۰) |
| PMC-06 | error | English separators: `500,000`, `1.5 میلیون`, broken ٬ groups |
| PMC-07 | error | ASCII percent or percent-first: `۵۰%`, `%۵۰` → `۵۰٪` |
| PMC-08 | warning | colloquial «تومن» in written text → «تومان» |
| PMC-09 | warning | ریال amount not a multiple of 10 — probably a تومان amount with the wrong unit |
| PMC-11 | error | broken number-word scales: «میلیون میلیون», «هزار و میلیون» |
| PMC-12 | warning | ambiguous «بیلیون» (10^9 older, 10^12 newer) — write میلیارد/تریلیون |

Full rule explanations: `references/rules.md`. Worked examples:
`references/examples.md`.

## Hard rules for the agent

- **Never do تومان↔ریال arithmetic or number-to-words in your head** when
  the script is available. ×10 and میلیون/میلیارد slips are exactly the
  errors this skill exists to catch; reproducing them while "fixing" text
  defeats it.
- A mismatch finding means **one side is wrong and you don't know which**.
  Surface both values to the user; do not silently pick one.
- Unrelated amounts in one sentence (two different products) are not paired
  by the tool and must not be "reconciled" by you either.
- Persian formatting: digits ۰-۹, thousands ٬ (U+066C), decimal ٫ (U+066B),
  percent after the number with ٪ (U+066A): «۵۰٪». Never `,` `.` `%` inside
  a Persian amount.
- Amounts without a unit are not audited (years, counts, versions are not
  money). If a price has no تومان/ریال next to it, that itself is worth
  flagging to the user.
