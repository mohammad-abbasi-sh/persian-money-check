# Rules reference — persian-money-check

1 تومان = 10 ریال. That one fact, plus Persian number words, is the whole
domain. Everything below is a way agents (and humans) break it in prose.

## Pair rules — the audit layer

An amount is *restated* when the next amount follows it immediately in
parentheses or after معادل / یعنی / برابر با / =. Restated amounts must be
equal after unit conversion.

- **PMC-01** — same unit, different value.
  «۵۰۰ هزار تومان (چهارصد هزار تومان)» → ۵۰۰٬۰۰۰ ≠ ۴۰۰٬۰۰۰ تومان.
  Typical cause: the price changed and only one half was edited.
- **PMC-02** — different units, different value.
  «۲ میلیون تومان معادل ۱۵ میلیون ریال» → ۲M تومان = ۲۰M ریال ≠ ۱۵M.
  Typical cause: ×10 forgotten, or میلیون/میلیارد slip on one side.

Two amounts separated by other words («کتاب ۵۰۰ هزار تومان و دفتر ۲۰۰ هزار
تومان») are different prices and are never paired.

## Scale rules

- **PMC-03** (warning) — digit part ≥ ۱٬۰۰۰ with میلیون/میلیارد:
  «۱٬۵۰۰ میلیون تومان» is arithmetically right and unreadable; write
  «۱٫۵ میلیارد تومان» or the full grouped digits.
- **PMC-11** — number-word scales must descend میلیارد ← میلیون ← هزار,
  each at most once: «دو میلیون میلیون», «هزار و میلیون» are broken.
  «یک و نیم میلیون» (= ۱٫۵ میلیون) and «نیم میلیون» (= ۵۰۰ هزار) are valid
  and parsed.
- **PMC-12** (warning) — «بیلیون» meant 10^9 in older Persian usage and
  10^12 in newer (English billion/trillion confusion). Never publish it;
  write میلیارد or تریلیون.

## Digit and separator rules

Persian amounts use Persian digits ۰-۹ (U+06F0–U+06F9), thousands separator
٬ (U+066C), decimal separator ٫ (U+066B), percent ٪ (U+066A) **after** the
number.

- **PMC-04** — Arabic-Indic digits ٠-٩ (U+0660–U+0669) look almost identical
  and break search, sorting and copy-paste: «٥٠٠ هزار تومان».
- **PMC-05** — mixed scripts in one token: «۵0۰».
- **PMC-06** — English separators: «500,000 تومان», «1.5 میلیون تومان»,
  or ٬ groups that are not groups of three: «۵۰٬۰۰۰۰».
- **PMC-07** — «۵۰%» / «%۵۰» → «۵۰٪».

## Unit rules

- **PMC-08** (warning) — «تومن» is spoken Persian; written text uses
  «تومان». (In deliberately colloquial copy, ignore the warning.)
- **PMC-09** (warning) — a ریال amount ≥ ۱۰٬۰۰۰ that is not a multiple of
  10 («۱۲۳٬۴۵۶ ریال»): real rial prices end in ۰ because the smallest
  practical unit is the تومان. This is the fingerprint of a تومان figure
  pasted with a ریال label — a ×10 error waiting to be charged.

## What `fix` does and does not do

`fix` rewrites digit amounts to Persian digits with ٬/٫ separators, moves
٪ after the number, and turns تومن into تومان. It **never** changes a
value and never resolves PMC-01/PMC-02/PMC-11: which side of a mismatch is
the real price is a human decision.
