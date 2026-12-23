# Examples

## Check a paragraph

```console
$ python3 persian_money_check.py check "قیمت ۵۰۰ هزار تومان (چهارصد هزار تومان) است."
PMC-01 [error] the same price is stated twice and disagrees: «۵۰۰ هزار تومان» = ۵۰۰٬۰۰۰ تومان vs «چهارصد هزار تومان» = ۴۰۰٬۰۰۰ تومان
1 error(s), 0 warning(s)
```

```console
$ python3 persian_money_check.py check --file tests/fixtures/sample-fa.txt
PMC-01 [error] ... «۵۰۰ هزار تومان» = ۵۰۰٬۰۰۰ تومان vs «چهارصد هزار تومان» = ۴۰۰٬۰۰۰ تومان
PMC-02 [error] تومان/ریال pair disagrees: «۲ میلیون تومان» = ۲۰٬۰۰۰٬۰۰۰ ریال, but «۱۵ میلیون ریال» = ۱۵٬۰۰۰٬۰۰۰ ریال (1 تومان = 10 ریال)
PMC-07 [error] ASCII percent in «%۵۰» ...
PMC-06 [error] English thousands comma in «500,000» ...
PMC-08 [warning] colloquial «تومن» ...
PMC-09 [warning] «۱۲۳٬۴۵۶ ریال» is not a multiple of 10 ریال ...
4 error(s), 2 warning(s)
```

The clean twin (`tests/fixtures/sample-clean-fa.txt`) reports
`0 error(s), 0 warning(s)` and exits 0.

## Convert one amount

```console
$ python3 persian_money_check.py convert "یک و نیم میلیون تومان"
input: یک و نیم میلیون تومان
toman: 1500000
rial: 15000000
formatted_toman: ۱٬۵۰۰٬۰۰۰ تومان
formatted_rial: ۱۵٬۰۰۰٬۰۰۰ ریال
words_toman: یک میلیون و پانصد هزار تومان
```

## Spell an amount

```console
$ python3 persian_money_check.py words 1500000
۱٬۵۰۰٬۰۰۰ تومان = یک میلیون و پانصد هزار تومان
= ۱۵٬۰۰۰٬۰۰۰ ریال
```

## Fix formatting (never values)

```console
$ python3 persian_money_check.py fix "قیمت 500,000 تومن با %۵۰ تخفیف"
قیمت ۵۰۰٬۰۰۰ تومان با ۵۰٪ تخفیف
```
