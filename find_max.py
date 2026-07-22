"""
Find the largest number in a PDF document.

Reports two answers:
  1. raw max      - the largest number exactly as written in the text
  2. adjusted max - the largest number after applying natural-language
                    scale cues, e.g. "3.15" on a page headed
                    "(Dollars in Millions)" counts as 3,150,000.

Usage:  python find_max.py <path-to-pdf>
"""

import re
import sys

import pymupdf 


# Words that scale a number ("$80.4 million" -> 80.4 * 1e6)
# also holds the ($M) style single letters
MULTIPLIERS = {
    "thousand": 1e3, "thousands": 1e3, "k": 1e3,
    "million": 1e6, "millions": 1e6, "m": 1e6,
    "billion": 1e9, "billions": 1e9, "b": 1e9,
    "trillion": 1e12, "trillions": 1e12, "t": 1e12,
}
"""
Captures any headers in the top of the document that could scale all numbers on that page 
if "in millions" is at the top and we see 8 then we scale 8 -> 8million 
also catches the abbreviated form ($K) ($M) ($B)
"""
HEADER_RE = re.compile(
    r"(?:dollars|\$|amounts|hours)?\s*in\s+(thousands|millions|billions|trillions)"
    r"|\(\$\s*(?P<abbrev>[KMBT])\)",
    re.IGNORECASE,
)

"""
Finds the word immediately after a number that would scale it
8 million -> 8 * 1,000,000
"""
INLINE_RE = re.compile(r"\s*(thousand|million|billion|trillion)s?\b", re.IGNORECASE)

# Captures numbers with their commas and decimals (1,234,567.89)
NUMBER_RE = re.compile(r"(\d[\d,]*(?:\.\d+)?)")

def find_headers(text: str) -> list:
    """
    input: one page of text

    output: list of (position, multiplier) for every scale header on the page
    e.g. "(Dollars in Millions)" or "($M)" -> (position_it_was_found, 1e6)
    """
    headers = []
    for match in HEADER_RE.finditer(text):
        position = match.start()               # where the header sits on the page
        scale_word = (match.group("abbrev") or match.group(1)).lower()  # "millions" or ($M)'s "m"
        multiplier = MULTIPLIERS[scale_word]   # e.g. 1e6
        headers.append((position, multiplier))
    return headers



def resolve_multiplier(text, number_match, headers) -> float:
    """
    input: the page text, one number match on it, and the page's headers

    output: the multiplier for that number

    priority: 
    1. a word right after the number wins ("8 million" -> 1e6)
    2. if no word after number: closest header above it, but only if the number looks abbreviated 
        (has a "." or a "$") and isnt already written out to a million+
    3. otherwise its just a plain number, x1
    """
    token = number_match.group(1)
    value = float(token.replace(",", ""))
    start, end = number_match.start(), number_match.end()

    # the word right after the number e.g. 8 "million" (12 chars is enough room for " trillions")
    inline = INLINE_RE.match(text[end:end + 12])
    if inline:
        return MULTIPLIERS[inline.group(1).lower()]

    has_decimal = "." in token                                         # 8,818.877
    has_dollar = text[max(0, start - 2):start].rstrip().endswith("$")  # $9,982
    written_out = value >= 1e6                                         # if the number is written out with over 2 commas (1,000,000), its probably not scaled by a header "in millions"

    if (has_decimal or has_dollar) and not written_out:
        # the closest header above the number wins
        mult = 1
        for header_pos, header_mult in headers:
            if header_pos < start:
                mult = header_mult
        return mult

    return 1


def find_max_numbers(pdf_path: str):
    """
    input: pdf path 

    output: raw max and adjusted max, each as (value, page)

    We go through each page and first capture the header adjustments at the top, like "in millions" 
    then every number on the page gets its multiplier from resolve_multiplier 
    and we keep the biggest raw and biggest adjusted value seen so far
    """
    raw_max = None       # (value, page), the raw highest number "1234"
    adjusted_max = None  # (value, page), the highest number scaled "12 million " -> 12,000,000

    doc = pymupdf.open(pdf_path)

    for page_num, page in enumerate(doc, start=1):
        text = page.get_text()

        # Grabbing the scale headers in the page e.g. "in millions" or "($M)"
        headers = find_headers(text)

        # finding every number on the page
        for number_match in NUMBER_RE.finditer(text):
            value = float(number_match.group(1).replace(",", ""))
            adjusted = value * resolve_multiplier(text, number_match, headers)

            # Checking if the raw max number is higher
            if raw_max is None or value > raw_max[0]:
                raw_max = (value, page_num)
            if adjusted_max is None or adjusted > adjusted_max[0]:
                adjusted_max = (adjusted, page_num)

    return raw_max, adjusted_max


def main():
    if len(sys.argv) != 2:
        sys.exit(f"usage: python {sys.argv[0]} <path-to-pdf>")

    raw_max, adjusted_max = find_max_numbers(sys.argv[1])

    if raw_max is None:
        sys.exit("no numbers found in document")

    for label, (value, page) in [("raw", raw_max), ("adjusted", adjusted_max)]:
        print(f"largest {label} value: {value:,.2f}")
        print(f"  page: {page}")
        print()


if __name__ == "__main__":
    main()
