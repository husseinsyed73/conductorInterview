# PDF Max Number Finder

Finds the largest number in a PDF document. Reports two answers:

1. **Raw max** — the largest number exactly as written in the text.
2. **Adjusted max** — the largest number after applying the document's own language,
   e.g. `3.15` on a page headed "(Dollars in Millions)" counts as `3,150,000`.

For the FY25 Air Force Working Capital Fund document:

| | Value | Where |
|---|---|---|
| Raw max | 6,000,000 | page 93, "$6,000,000" written out in prose |
| Adjusted max | 30,704,100,000 | page 13, Total Revenue `30,704.1` under "(Dollars in Millions)" |

## How to run

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

.venv/bin/python find_max.py FY25_Air_Force_Working_Capital_Fund.pdf   # or path to your pdf
.venv/bin/python test_set.py                                           # test suite
```

## How it works

- `find_headers(text)` — reads multipliers from page headers like "(Dollars in Millions)" or "($M)", and returns where each one sits and what it multiplies by.
- `resolve_multiplier(text, number_match, headers)` — decides the one multiplier for a number: the word right after it, else the closest header above it (if it looks like abbreviated money), else ×1.
- `find_max_numbers(pdf_path)` — walks every page, runs the two functions above on every number, and keeps the biggest raw and adjusted values.

## Tests

`test_set.py` splits the document into 10-page chunks (1-10), (11-20), etc. I found the max of each chunk myself, then each chunk gets passed into the main script to see if the maxes line up.
