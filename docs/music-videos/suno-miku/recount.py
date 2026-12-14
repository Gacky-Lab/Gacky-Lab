"""Recount the six V4 to V5 pitch comparisons using Python's standard library.

Each CSV row contains a pair of absolute median pitch deviations in cents.
Sections are sorted independently. Row positions cannot link them to notes.
"""

import csv
import hashlib
import io
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from statistics import median


SHA256_LF = "b68eac1e3738041d11a788b6a3267a355415d7a637601d07bf5b17d56c408f7f"
SECTIONS = ("attack", "sustain", "release")


def classify(old, new):
    if old == new == "":
        return "missing"
    if not old or not new:
        raise ValueError("Incomplete measurement pair")
    before, after = Decimal(old), Decimal(new)
    if any(not x.is_finite() or x < 0 for x in (before, after)):
        raise ValueError("Expected nonnegative, finite absolute errors")
    delta = before - after
    if delta > 20:
        return "closer"
    if delta < -20:
        return "farther"
    return "within_20"


def recount(path):
    # Universal newlines make the checksum stable on Windows checkouts.
    data = path.read_text(encoding="ascii")
    if hashlib.sha256(data.encode("ascii")).hexdigest() != SHA256_LF:
        raise ValueError("CSV checksum mismatch. Retrieve both files from the same revision.")

    counts = Counter()
    paired = defaultdict(list)
    for row in csv.DictReader(io.StringIO(data)):
        part = row["section"]
        old, new = row["v4_abs_cents"], row["v5_abs_cents"]
        outcome = classify(old, new)
        groups = ("all", "changed") if row["contour_changed"] == "1" else ("all",)
        for group in groups:
            counts[group, part, outcome] += 1
            if outcome != "missing":
                paired[group, part].append((Decimal(old), Decimal(new)))

    for group, total in (("changed", 74), ("all", 648)):
        for part in SECTIONS:
            closer, small, farther, missing = (
                counts[group, part, k] for k in ("closer", "within_20", "farther", "missing")
            )
            compared = closer + small + farther
            if compared + missing != total:
                raise ValueError(f"Wrong count for {group} {part}")
            before, after = zip(*paired[group, part])
            yield (group, part, compared, closer, small, farther, missing,
                   median(before), median(after))


if __name__ == "__main__":
    results = list(recount(Path(__file__).with_name("pitch-errors.csv")))
    print("subset,section,compared,closer,within_20,farther,missing,"
          "median_v4_cents,median_v5_cents")
    for result in results:
        print(*result, sep=",")
