#!/usr/bin/env python3
"""persian-money-check — audit Persian money amounts inside prose.

Converters turn one amount into another. This tool does the missing layer:
it extracts every تومان/ریال amount from a paragraph — digits or words —
and proves the amounts agree with each other. A price written as
«۵۰۰ هزار تومان (چهارصد هزار تومان)» or «۵۰۰ هزار تومان معادل ۴ میلیون ریال»
is wrong by a factor nobody catches by eye, because each half looks fine
alone. Zero dependencies, Python 3.9+ standard library only.

Rules
  PMC-01  digit amount and word amount for the same price disagree
  PMC-02  تومان/ریال pair disagrees (1 تومان = 10 ریال)
  PMC-03  redundant scale («۱٬۵۰۰ میلیون» instead of «۱٫۵ میلیارد») [warning]
  PMC-04  Arabic-Indic digits (٠-٩) inside a Persian amount
  PMC-05  mixed digit scripts inside one amount (۵0۰)
  PMC-06  English separators in a Persian amount (500,000 / 1.5 میلیون)
  PMC-07  ASCII percent or percent before the number (%۵۰ / ۵۰%)
  PMC-08  colloquial «تومن» in written text [warning]
  PMC-09  ریال amount not a multiple of 10 — likely a mislabelled تومان [warning]
  PMC-11  broken number-word scale order («میلیون میلیون», «هزار و میلیون»)
  PMC-12  ambiguous scale word «بیلیون» (10^9 in older usage, 10^12 in newer) [warning]

Mismatches (PMC-01/02/11) are never auto-fixed: the tool cannot know which
side is wrong. `fix` only normalises digits, separators, percent and تومن.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field

FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹"
AR_DIGITS = "٠١٢٣٤٥٦٧٨٩"
DIGIT_VALUE = {}
for _i, _c in enumerate(FA_DIGITS):
    DIGIT_VALUE[_c] = _i
for _i, _c in enumerate(AR_DIGITS):
    DIGIT_VALUE[_c] = _i
for _i in range(10):
    DIGIT_VALUE[str(_i)] = _i

ONES = {
    "صفر": 0, "یک": 1, "دو": 2, "سه": 3, "چهار": 4, "پنج": 5, "شش": 6,
    "هفت": 7, "هشت": 8, "نه": 9, "ده": 10, "یازده": 11, "دوازده": 12,
    "سیزده": 13, "چهارده": 14, "پانزده": 15, "شانزده": 16, "هفده": 17,
    "هجده": 18, "نوزده": 19,
}
TENS = {"بیست": 20, "سی": 30, "چهل": 40, "پنجاه": 50, "شصت": 60,
        "هفتاد": 70, "هشتاد": 80, "نود": 90}
HUNDREDS = {"صد": 100, "یکصد": 100, "دویست": 200, "سیصد": 300, "چهارصد": 400,
            "پانصد": 500, "پونصد": 500, "ششصد": 600, "هفتصد": 700,
            "هشتصد": 800, "نهصد": 900}
SMALL = {**ONES, **TENS, **HUNDREDS}
SCALES = {"هزار": 10 ** 3, "میلیون": 10 ** 6, "میلیارد": 10 ** 9,
          "بیلیون": 10 ** 9, "تریلیون": 10 ** 12}
UNITS = {"تومان": "toman", "تومن": "toman", "ریال": "rial"}
NUMBER_WORDS = set(SMALL) | set(SCALES) | {"نیم"}

# A digit token: any of the three digit scripts plus separators.
DIGIT_TOKEN = re.compile(r"[0-9۰-۹٠-٩][0-9۰-۹٠-٩٬,٫.]*[0-9۰-۹٠-٩]|[0-9۰-۹٠-٩]")
TOKEN = re.compile(r"[^\s()،؛:«»\"']+")


@dataclass
class Amount:
    start: int
    end: int
    text: str
    value: float          # in its own unit
    unit: str             # 'toman' | 'rial'
    kind: str             # 'digit' | 'word'
    digit_text: str = ""  # raw digit token, for digit amounts
    scale_word: str = ""
    problems: list = field(default_factory=list)  # (code, severity, message)

    @property
    def in_rial(self) -> float:
        return self.value * 10 if self.unit == "toman" else self.value

    @property
    def in_toman(self) -> float:
        return self.value if self.unit == "toman" else self.value / 10


@dataclass
class Finding:
    code: str
    severity: str  # 'error' | 'warning'
    message: str
    span: tuple
    excerpt: str

    def as_dict(self):
        return {"code": self.code, "severity": self.severity,
                "message": self.message, "span": list(self.span),
                "excerpt": self.excerpt}


def to_fa_digits(s: str) -> str:
    return "".join(FA_DIGITS[int(c)] if c.isascii() and c.isdigit()
                   else FA_DIGITS[DIGIT_VALUE[c]] if c in DIGIT_VALUE else c
                   for c in s)


def group_fa(value) -> str:
    """1234567 -> ۱٬۲۳۴٬۵۶۷ (Persian digits, U+066C separator)."""
    if float(value) == int(value):
        s = f"{int(value):,}"
    else:
        s = f"{value:,.2f}".rstrip("0").rstrip(".")
    return to_fa_digits(s.replace(",", "٬").replace(".", "٫"))


# --------------------------------------------------------------------------
# Persian number words: generation and parsing
# --------------------------------------------------------------------------

_WORD_ONES = ["", "یک", "دو", "سه", "چهار", "پنج", "شش", "هفت", "هشت", "نه",
              "ده", "یازده", "دوازده", "سیزده", "چهارده", "پانزده", "شانزده",
              "هفده", "هجده", "نوزده"]
_WORD_TENS = ["", "", "بیست", "سی", "چهل", "پنجاه", "شصت", "هفتاد", "هشتاد", "نود"]
_WORD_HUNDREDS = ["", "صد", "دویست", "سیصد", "چهارصد", "پانصد", "ششصد",
                  "هفتصد", "هشتصد", "نهصد"]
_WORD_SCALES = [(10 ** 12, "تریلیون"), (10 ** 9, "میلیارد"),
                (10 ** 6, "میلیون"), (10 ** 3, "هزار")]


def _words_under_1000(n: int) -> str:
    parts = []
    h, rest = divmod(n, 100)
    if h:
        parts.append(_WORD_HUNDREDS[h])
    if rest >= 20:
        t, o = divmod(rest, 10)
        parts.append(_WORD_TENS[t])
        if o:
            parts.append(_WORD_ONES[o])
    elif rest:
        parts.append(_WORD_ONES[rest])
    return " و ".join(parts)


def number_to_words(n) -> str:
    """1500000 -> یک میلیون و پانصد هزار. Integers only, 0 <= n < 10^15."""
    n = int(n)
    if n == 0:
        return "صفر"
    if n < 0 or n >= 10 ** 15:
        raise ValueError("out of supported range 0 .. 10^15-1")
    parts = []
    for scale, name in _WORD_SCALES:
        q, n = divmod(n, scale)
        if q:
            parts.append(f"{_words_under_1000(q)} {name}" if q > 1 or scale > 1000
                         else name)
    if n:
        parts.append(_words_under_1000(n))
    return " و ".join(parts)


def parse_number_words(tokens):
    """Parse a token list like ['یک','و','نیم','میلیون'] -> (value, problems).

    problems is a list of (code, severity, message). Returns (None, problems)
    when the sequence is not a number at all.
    """
    problems = []
    total = 0.0
    group = 0.0
    last_scale = None
    seen_any = False
    i = 0
    toks = [t for t in tokens if t != "و"]
    if not toks:
        return None, problems
    while i < len(toks):
        tok = toks[i]
        if tok == "نیم":
            # نیم میلیون = 500k; یک و نیم میلیون = 1.5M (نیم adds 0.5 to group)
            group += 0.5
            seen_any = True
            i += 1
            continue
        if tok in SMALL:
            group += SMALL[tok]
            seen_any = True
            i += 1
            continue
        if tok in SCALES:
            scale = SCALES[tok]
            if tok == "بیلیون":
                problems.append(("PMC-12", "warning",
                                 "«بیلیون» ambiguous: 10^9 in older Persian usage, "
                                 "10^12 in newer — write میلیارد or تریلیون"))
            if last_scale is not None and scale >= last_scale:
                problems.append(("PMC-11", "error",
                                 f"scale «{tok}» after an equal or smaller scale — "
                                 "number-word scales must descend "
                                 "(میلیارد ← میلیون ← هزار)"))
            if group == 0:
                group = 1.0  # bare هزار / میلیون means one of them
            total += group * scale
            group = 0.0
            last_scale = scale
            seen_any = True
            i += 1
            continue
        return None, problems
    if not seen_any:
        return None, problems
    return total + group, problems


def parse_digit_token(raw: str):
    """'۵۰۰٬۰۰۰' / '500,000' / '۱٫۵' -> float value (separators removed)."""
    s = "".join(str(DIGIT_VALUE[c]) if c in DIGIT_VALUE else c for c in raw)
    s = s.replace("٬", "").replace(",", "")
    # A trailing separator group of exactly 3 after '.' or '٫' in a long
    # token is grouping, not a decimal: 1.500.000 style.
    if re.fullmatch(r"\d{1,3}([.٫]\d{3})+", s):
        s = s.replace(".", "").replace("٫", "")
    else:
        s = s.replace("٫", ".")
        if s.count(".") > 1:
            head, *tail = s.split(".")
            s = head + "".join(tail[:-1]) + "." + tail[-1]
    try:
        return float(s)
    except ValueError:
        return None


# --------------------------------------------------------------------------
# Amount extraction
# --------------------------------------------------------------------------

def _digit_script(raw: str) -> set:
    scripts = set()
    for c in raw:
        if c in FA_DIGITS:
            scripts.add("fa")
        elif c in AR_DIGITS:
            scripts.add("ar")
        elif c.isascii() and c.isdigit():
            scripts.add("en")
    return scripts


def _check_digit_amount(amt: Amount):
    raw = amt.digit_text
    scripts = _digit_script(raw)
    if "ar" in scripts:
        amt.problems.append(("PMC-04", "error",
                             f"Arabic-Indic digits in «{raw}» — Persian text uses "
                             f"۰-۹: «{to_fa_digits(raw)}»"))
    if len(scripts) > 1:
        amt.problems.append(("PMC-05", "error",
                             f"mixed digit scripts in «{raw}» — use one script: "
                             f"«{to_fa_digits(raw)}»"))
    if "," in raw:
        amt.problems.append(("PMC-06", "error",
                             f"English thousands comma in «{raw}» — Persian "
                             f"separator is ٬: «{group_fa(parse_digit_token(raw))}»"))
    if "." in raw and not re.fullmatch(r"[0-9۰-۹٠-٩]{1,3}([.][0-9۰-۹٠-٩]{3})+", raw):
        amt.problems.append(("PMC-06", "error",
                             f"English decimal point in «{raw}» — Persian decimal "
                             "separator is ٫"))
    if "٬" in raw:
        int_part = re.split(r"[٫.]", raw)[0]
        groups = int_part.split("٬")
        if any(len(g) != 3 for g in groups[1:]) or len(groups[0]) > 3:
            amt.problems.append(("PMC-06", "error",
                                 f"thousands groups in «{raw}» are not groups of "
                                 f"three: «{group_fa(parse_digit_token(raw))}»"))


def extract_amounts(text: str):
    """Find every تومان/ریال amount (digits or words) in text."""
    tokens = [(m.group(), m.start(), m.end()) for m in TOKEN.finditer(text)]
    amounts = []
    i = 0
    while i < len(tokens):
        tok, start, end = tokens[i]
        # --- digit amount: NUMBER [scale] unit ---
        if DIGIT_TOKEN.fullmatch(tok):
            j = i + 1
            scale_word = ""
            if j < len(tokens) and tokens[j][0] in SCALES:
                scale_word = tokens[j][0]
                j += 1
            if j < len(tokens) and tokens[j][0] in UNITS:
                base = parse_digit_token(tok)
                if base is not None:
                    value = base * (SCALES[scale_word] if scale_word else 1)
                    amt = Amount(start, tokens[j][2],
                                 text[start:tokens[j][2]], value,
                                 UNITS[tokens[j][0]], "digit",
                                 digit_text=tok, scale_word=scale_word)
                    _check_digit_amount(amt)
                    if tokens[j][0] == "تومن":
                        amt.problems.append(("PMC-08", "warning",
                                             "colloquial «تومن» — written Persian "
                                             "uses «تومان»"))
                    if scale_word == "بیلیون":
                        amt.problems.append(("PMC-12", "warning",
                                             "«بیلیون» ambiguous: 10^9 in older "
                                             "usage, 10^12 in newer"))
                    if scale_word and base >= 1000 and SCALES[scale_word] >= 10 ** 6:
                        amt.problems.append(("PMC-03", "warning",
                                             f"redundant scale in «{amt.text}» — "
                                             f"write «{group_fa(value)} {tokens[j][0]}» "
                                             "or use the next scale up"))
                    amounts.append(amt)
                    i = j + 1
                    continue
            i += 1
            continue
        # --- word amount: number-words unit ---
        if tok in NUMBER_WORDS:
            j = i
            words = []
            while j < len(tokens) and (tokens[j][0] in NUMBER_WORDS
                                       or tokens[j][0] == "و"):
                words.append(tokens[j][0])
                j += 1
            # trim a trailing و that belongs to the sentence, not the amount
            while words and words[-1] == "و":
                words.pop()
                j -= 1
            if j < len(tokens) and tokens[j][0] in UNITS and words:
                value, problems = parse_number_words(words)
                if value is not None:
                    amt = Amount(start, tokens[j][2],
                                 text[start:tokens[j][2]], value,
                                 UNITS[tokens[j][0]], "word")
                    amt.problems.extend(problems)
                    if tokens[j][0] == "تومن":
                        amt.problems.append(("PMC-08", "warning",
                                             "colloquial «تومن» — written Persian "
                                             "uses «تومان»"))
                    amounts.append(amt)
                    i = j + 1
                    continue
            i = max(j, i + 1)
            continue
        i += 1
    # PMC-09: rial amounts that cannot be a whole number of تومان
    for amt in amounts:
        if amt.unit == "rial" and amt.value >= 10000 and amt.value % 10 != 0:
            amt.problems.append(("PMC-09", "warning",
                                 f"«{amt.text}» is not a multiple of 10 ریال — "
                                 "real rial prices end in ۰; this is probably a "
                                 "تومان amount with the wrong unit (×10 error)"))
    return amounts


_PAIR_LINK = re.compile(
    r"^\s*(?:\(\s*)?(?:معادل|یعنی|برابر(?:\s+با)?|=)?\s*(?:\(\s*)?$")


def check(text: str):
    """Audit text; return a list of Finding."""
    findings = []
    amounts = extract_amounts(text)
    for amt in amounts:
        for code, severity, message in amt.problems:
            findings.append(Finding(code, severity, message,
                                    (amt.start, amt.end), amt.text))
    # Pair checks: an amount immediately restated (parenthesis / معادل / یعنی)
    for first, second in zip(amounts, amounts[1:]):
        between = text[first.end:second.start]
        if not _PAIR_LINK.match(between):
            continue
        if "(" not in between and not re.search(r"معادل|یعنی|برابر|=", between):
            continue
        if abs(first.in_rial - second.in_rial) < 0.5:
            continue
        span = (first.start, second.end)
        excerpt = text[first.start:second.end]
        if first.unit != second.unit:
            findings.append(Finding(
                "PMC-02", "error",
                f"تومان/ریال pair disagrees: «{first.text}» = "
                f"{group_fa(first.in_rial)} ریال, but «{second.text}» = "
                f"{group_fa(second.in_rial)} ریال (1 تومان = 10 ریال)",
                span, excerpt))
        else:
            findings.append(Finding(
                "PMC-01", "error",
                f"the same price is stated twice and disagrees: "
                f"«{first.text}» = {group_fa(first.in_toman)} تومان vs "
                f"«{second.text}» = {group_fa(second.in_toman)} تومان",
                span, excerpt))
    # PMC-07: percent
    for m in re.finditer(r"%[0-9۰-۹٠-٩]+|[0-9۰-۹٠-٩]+%", text):
        findings.append(Finding(
            "PMC-07", "error",
            f"ASCII percent in «{m.group()}» — Persian writes the number then "
            f"٪: «{to_fa_digits(m.group().replace('%', ''))}٪»",
            (m.start(), m.end()), m.group()))
    findings.sort(key=lambda f: f.span[0])
    return findings


def fix(text: str) -> str:
    """Normalise digits/separators/percent/تومن. Never touches a mismatch."""
    amounts = extract_amounts(text)
    out = []
    pos = 0
    for amt in amounts:
        if amt.kind != "digit":
            continue
        out.append(text[pos:amt.start])
        base = parse_digit_token(amt.digit_text)
        unit_word = "تومان" if amt.unit == "toman" else "ریال"
        middle = f" {amt.scale_word}" if amt.scale_word else ""
        out.append(f"{group_fa(base)}{middle} {unit_word}")
        pos = amt.end
    out.append(text[pos:])
    text = "".join(out)
    text = re.sub(r"%([0-9۰-۹٠-٩]+)",
                  lambda m: to_fa_digits(m.group(1)) + "٪", text)
    text = re.sub(r"([0-9۰-۹٠-٩]+)%",
                  lambda m: to_fa_digits(m.group(1)) + "٪", text)
    text = re.sub(r"(?<=\s)تومن(?=[\s.،؛:!?؟»)]|$)", "تومان", text)
    return text


def convert(phrase: str) -> dict:
    """Parse one amount phrase into every representation."""
    amounts = extract_amounts(phrase.strip())
    if len(amounts) != 1:
        raise ValueError(f"expected exactly one تومان/ریال amount in {phrase!r}, "
                         f"found {len(amounts)}")
    amt = amounts[0]
    toman = amt.in_toman
    return {
        "input": phrase.strip(),
        "toman": int(toman) if float(toman).is_integer() else toman,
        "rial": int(amt.in_rial) if float(amt.in_rial).is_integer() else amt.in_rial,
        "formatted_toman": f"{group_fa(toman)} تومان",
        "formatted_rial": f"{group_fa(amt.in_rial)} ریال",
        "words_toman": (number_to_words(toman) + " تومان"
                        if float(toman).is_integer() and toman < 10 ** 15 else None),
    }


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def _read_input(args) -> str:
    if args.file:
        with open(args.file, encoding="utf-8") as fh:
            return fh.read()
    if args.text:
        return " ".join(args.text)
    return sys.stdin.read()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="persian_money_check",
        description="Audit تومان/ریال amounts inside Persian prose.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="audit text (exit 1 on errors)")
    p_check.add_argument("text", nargs="*")
    p_check.add_argument("--file")
    p_check.add_argument("--json", action="store_true")
    p_check.add_argument("--strict", action="store_true",
                         help="warnings also fail the check")

    p_fix = sub.add_parser("fix", help="normalise digits/separators/percent")
    p_fix.add_argument("text", nargs="*")
    p_fix.add_argument("--file")

    p_conv = sub.add_parser("convert", help="one amount -> every form")
    p_conv.add_argument("phrase", nargs="+")

    p_words = sub.add_parser("words", help="integer تومان -> Persian words")
    p_words.add_argument("amount", type=int)

    args = parser.parse_args(argv)

    if args.command == "convert":
        try:
            result = convert(" ".join(args.phrase))
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        for key, val in result.items():
            print(f"{key}: {val}")
        return 0

    if args.command == "words":
        print(f"{group_fa(args.amount)} تومان = "
              f"{number_to_words(args.amount)} تومان")
        print(f"= {group_fa(args.amount * 10)} ریال")
        return 0

    text = _read_input(args)
    if args.command == "fix":
        print(fix(text))
        return 0

    findings = check(text)
    errors = [f for f in findings if f.severity == "error"]
    warnings = [f for f in findings if f.severity == "warning"]
    if args.json:
        print(json.dumps({"errors": len(errors), "warnings": len(warnings),
                          "findings": [f.as_dict() for f in findings]},
                         ensure_ascii=False, indent=2))
    else:
        for f in findings:
            print(f"{f.code} [{f.severity}] {f.message}")
        print(f"{len(errors)} error(s), {len(warnings)} warning(s)")
    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
