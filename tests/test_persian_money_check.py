"""Tests for persian_money_check. Run: python3 -m pytest tests/ -q
(or plain python3 tests/test_persian_money_check.py — no pytest needed)."""
import os
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills",
                                "persian-money-check", "scripts"))
import persian_money_check as pmc  # noqa: E402

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "skills",
                      "persian-money-check", "scripts",
                      "persian_money_check.py")


def codes(text):
    return [f.code for f in pmc.check(text)]


# --- extraction -----------------------------------------------------------

def test_extract_digit_amount():
    (amt,) = pmc.extract_amounts("قیمت ۵۰۰ هزار تومان است")
    assert amt.value == 500_000 and amt.unit == "toman" and amt.kind == "digit"


def test_extract_grouped_amount():
    (amt,) = pmc.extract_amounts("مبلغ ۱٬۵۰۰٬۰۰۰ تومان پرداخت شد")
    assert amt.value == 1_500_000


def test_extract_decimal_scale_amount():
    (amt,) = pmc.extract_amounts("۱٫۵ میلیون تومان")
    assert amt.value == 1_500_000


def test_extract_word_amount():
    (amt,) = pmc.extract_amounts("دویست و پنجاه هزار تومان")
    assert amt.value == 250_000 and amt.kind == "word"


def test_extract_one_and_a_half_million():
    (amt,) = pmc.extract_amounts("یک و نیم میلیون تومان")
    assert amt.value == 1_500_000


def test_extract_half_million():
    (amt,) = pmc.extract_amounts("نیم میلیون تومان")
    assert amt.value == 500_000


def test_extract_bare_scale():
    (amt,) = pmc.extract_amounts("هزار تومان")
    assert amt.value == 1_000


def test_extract_rial_and_toman_conversion():
    (amt,) = pmc.extract_amounts("۵ میلیون ریال")
    assert amt.in_toman == 500_000 and amt.in_rial == 5_000_000


def test_no_amount_no_findings():
    assert pmc.check("این متن هیچ مبلغی ندارد و فقط حرف است.") == []


def test_year_is_not_an_amount():
    assert pmc.extract_amounts("در سال ۱۴۰۵ منتشر شد") == []


# --- PMC-01 / PMC-02 pair mismatches --------------------------------------

def test_pmc01_digit_vs_words_mismatch():
    assert codes("۵۰۰ هزار تومان (چهارصد هزار تومان)") == ["PMC-01"]


def test_pmc01_agreeing_pair_is_clean():
    assert codes("۵۰۰ هزار تومان (پانصد هزار تومان)") == []


def test_pmc02_toman_rial_mismatch():
    assert codes("۵۰۰ هزار تومان معادل ۴ میلیون ریال است") == ["PMC-02"]


def test_pmc02_agreeing_pair_is_clean():
    assert codes("۵۰۰ هزار تومان معادل ۵ میلیون ریال است") == []


def test_pmc02_parenthetical_rial():
    assert codes("قیمت: ۲ میلیون تومان (۱۵ میلیون ریال)") == ["PMC-02"]


def test_unrelated_amounts_are_not_paired():
    # two different prices in one sentence, no restatement link
    assert codes("کتاب ۵۰۰ هزار تومان و دفتر ۲۰۰ هزار تومان است") == []


def test_factor_ten_error_is_caught():
    # the classic: rial figure copied as toman
    assert "PMC-02" in codes("۱۰۰ هزار تومان یعنی ۱۰۰ هزار ریال")


# --- digit / separator rules ----------------------------------------------

def test_pmc04_arabic_indic_digits():
    assert codes("٥٠٠ هزار تومان") == ["PMC-04"]


def test_pmc05_mixed_digit_scripts():
    assert "PMC-05" in codes("۵0۰ هزار تومان")


def test_pmc06_english_comma():
    assert codes("500,000 تومان") == ["PMC-06"]


def test_pmc06_english_decimal_point():
    assert codes("1.5 میلیون تومان") == ["PMC-06"]


def test_pmc06_bad_grouping():
    assert codes("۵۰٬۰۰۰۰ تومان") == ["PMC-06"]


def test_pmc07_ascii_percent_after():
    assert codes("۵۰% تخفیف") == ["PMC-07"]


def test_pmc07_percent_before_number():
    assert codes("%۵۰ تخفیف") == ["PMC-07"]


def test_persian_percent_is_clean():
    assert codes("۵۰٪ تخفیف") == []


def test_pmc08_colloquial_toman_is_warning():
    (finding,) = pmc.check("۵۰۰ هزار تومن")
    assert finding.code == "PMC-08" and finding.severity == "warning"


def test_pmc03_redundant_scale_is_warning():
    (finding,) = pmc.check("۱٬۵۰۰ میلیون تومان")
    assert finding.code == "PMC-03" and finding.severity == "warning"


def test_pmc09_rial_not_multiple_of_ten():
    assert codes("۱۲۳٬۴۵۶ ریال") == ["PMC-09"]


def test_pmc09_round_rial_is_clean():
    assert codes("۱۲۳٬۴۵۰ ریال") == []


def test_pmc11_repeated_scale():
    assert "PMC-11" in codes("دو میلیون میلیون تومان")


def test_pmc11_ascending_scale():
    assert "PMC-11" in codes("هزار و میلیون تومان")


def test_pmc12_billion_ambiguous():
    assert "PMC-12" in codes("دو بیلیون تومان")


# --- words generation / parsing round-trip --------------------------------

def test_number_to_words_basics():
    assert pmc.number_to_words(0) == "صفر"
    assert pmc.number_to_words(1000) == "هزار"
    assert pmc.number_to_words(1500) == "هزار و پانصد"
    assert pmc.number_to_words(1_500_000) == "یک میلیون و پانصد هزار"
    assert pmc.number_to_words(250_000) == "دویست و پنجاه هزار"


def test_words_round_trip():
    for n in [1, 12, 99, 100, 115, 999, 1000, 1500, 12_345, 250_000,
              1_500_000, 98_765_432, 1_000_000_000, 5_400_300_200]:
        value, problems = pmc.parse_number_words(pmc.number_to_words(n).split())
        assert value == n, (n, pmc.number_to_words(n))
        assert problems == []


def test_group_fa():
    assert pmc.group_fa(1500000) == "۱٬۵۰۰٬۰۰۰"
    assert pmc.group_fa(500) == "۵۰۰"


# --- convert / fix ---------------------------------------------------------

def test_convert_word_phrase():
    result = pmc.convert("یک و نیم میلیون تومان")
    assert result["toman"] == 1_500_000
    assert result["rial"] == 15_000_000
    assert result["words_toman"] == "یک میلیون و پانصد هزار تومان"


def test_convert_rial_phrase():
    result = pmc.convert("۵ میلیون ریال")
    assert result["toman"] == 500_000


def test_convert_rejects_no_amount():
    try:
        pmc.convert("سلام دنیا")
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_fix_normalises():
    assert pmc.fix("قیمت 500,000 تومن با %۵۰ تخفیف") == \
        "قیمت ۵۰۰٬۰۰۰ تومان با ۵۰٪ تخفیف"


def test_fix_never_touches_mismatch():
    text = "۵۰۰ هزار تومان (چهارصد هزار تومان)"
    assert pmc.fix(text) == text
    assert codes(pmc.fix(text)) == ["PMC-01"]


def test_fix_round_trip_clean():
    fixed = pmc.fix("مبلغ 1.5 میلیون تومن و ٥٠٠ هزار ریال با 20% تخفیف")
    assert pmc.check(fixed) == []


# --- CLI -------------------------------------------------------------------

def run_cli(*args, stdin=""):
    return subprocess.run([sys.executable, SCRIPT, *args], input=stdin,
                          capture_output=True, text=True)


def test_cli_check_exit_codes():
    assert run_cli("check", "۵۰۰ هزار تومان معادل ۴ میلیون ریال").returncode == 1
    assert run_cli("check", "۵۰۰ هزار تومان معادل ۵ میلیون ریال").returncode == 0


def test_cli_check_json():
    import json
    out = run_cli("check", "--json", "500,000 تومان")
    data = json.loads(out.stdout)
    assert data["errors"] == 1
    assert data["findings"][0]["code"] == "PMC-06"


def test_cli_convert():
    out = run_cli("convert", "دو میلیون تومان")
    assert out.returncode == 0 and "toman: 2000000" in out.stdout


def test_cli_words():
    out = run_cli("words", "1500000")
    assert "یک میلیون و پانصد هزار تومان" in out.stdout


def test_cli_stdin():
    out = run_cli("check", stdin="قیمت ۵۰۰ هزار تومن است")
    assert "PMC-08" in out.stdout and out.returncode == 0  # warning only
    out = run_cli("check", "--strict", stdin="قیمت ۵۰۰ هزار تومن است")
    assert out.returncode == 1


if __name__ == "__main__":
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"ok   {name}")
            except Exception as exc:  # noqa: BLE001
                failures += 1
                print(f"FAIL {name}: {exc!r}")
    print(f"\n{failures} failure(s)")
    sys.exit(1 if failures else 0)
