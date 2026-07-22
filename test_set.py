"""
test set

splits the doc into 10-page chunks (1-10), (11-20), etc. I found the max of
each chunk myself, then each chunk gets passed into the main script to see if
the maxes line up.

Usage:  python test_set.py
"""

import math
import sys
import tempfile
from pathlib import Path

import pymupdf

from find_max import find_max_numbers

PDF = "FY25_Air_Force_Working_Capital_Fund.pdf"

# (first_page, last_page, expected_raw_max, expected_adjusted_max)
TEST_SET = [
    # p1: appropriation number "4930"; p10: "$9.6 billion" written inline
    (1,   10,  4_930.0,       9.6e9),
    # p13: Total Revenue 30,704.1 on a "(Dollars in Millions)" page
    # (35,110 civilian end strength is a bare integer -> headcount, never scaled)
    (11,  20,  35_110.0,      3.07041e10),
    # p29: 1,754,801 receipts count; p26: Total Revenue $15,873.5 under "($M)"
    (21,  30,  1_754_801.0,   1.58735e10),
    # p34: 21,941.905 total gross orders on a millions page
    (31,  40,  21_941.905,    2.1941905e10),
    # p46: 25,516.623 inventory EOP on a millions page
    (41,  50,  25_516.623,    2.5516623e10),
    # p57: 6,328.150 gross orders on a millions page
    (51,  60,  6_328.15,      6.32815e9),
    # p63: 5,188.687 receipts at MAC; p69: "$9.6 billion" written inline
    (61,  70,  5_188.687,     9.6e9),
    # p77: 12,883 military work-years; p73: Collections $9,982 under "($ IN MILLIONS)"
    # (true value: $9.982B -- the $ sign marks it as dollars even without decimals)
    (71,  80,  12_883.0,      9.982e9),
    # p90: 259,899.7 capital budget row; p82: 9,821.3 new orders on a millions page
    (81,  90,  259_899.7,     9.8213e9),
    # p95: 299.090 total on a "(Dollars in Millions)" page
    # (the $6,000,000 prose on p93 is a bare integer -> stays 6 million, as written)
    (91,  100, 6_000_000.0,   2.9909e8),
    # p103: 15,729.0 on a "(Dollars in Thousands)" page
    (101, 110, 15_729.0,      1.5729e7),
    # p112: 64.8 minor construction cost on a "(Dollars in Millions)" page
    # (the year 2025 is a bare integer -> never scaled)
    (111, 114, 2_025.0,       6.48e7),
]


def slice_pdf(src: pymupdf.Document, first: int, last: int, out_dir: str) -> str:
    """cuts pages first..last out of the doc and saves them as their own little pdf"""
    chunk_path = Path(out_dir) / f"pages_{first}_{last}.pdf"
    chunk = pymupdf.open()
    chunk.insert_pdf(src, from_page=first - 1, to_page=last - 1)
    chunk.save(chunk_path)
    chunk.close()
    return str(chunk_path)


def main():
    failures = 0
    src = pymupdf.open(PDF)

    with tempfile.TemporaryDirectory() as tmp_dir:
        for first, last, want_raw, want_adj in TEST_SET:
            # cut the chunk into its own pdf and run the actual script on it
            chunk_path = slice_pdf(src, first, last, tmp_dir)
            raw, adj = find_max_numbers(chunk_path)

            # compare what the script found vs what is actually on the pages
            got_raw, got_adj = raw[0], adj[0]
            passed = math.isclose(got_raw, want_raw) and math.isclose(got_adj, want_adj)
            if not passed:
                failures += 1

            print(f"{'PASS' if passed else 'FAIL'}  pages {first:>3}-{last:<3}"
                  f"  raw {got_raw:>15,.3f} (want {want_raw:,.3f})"
                  f"  adj {got_adj:>22,.2f} (want {want_adj:,.2f})")

    print()
    if failures:
        sys.exit(f"{failures} of {len(TEST_SET)} chunks failed")
    print(f"all {len(TEST_SET)} chunks passed")


if __name__ == "__main__":
    main()
