"""Flag dates worth checking against the record, including events in related families."""

import re
from datetime import date as Day
from itertools import pairwise

from gedkit import iso


def report(tree, base=None):
    def year(x, tag="BIRT"):
        match = re.search(r"\d{4}", tree.date(x, tag))
        return int(match[0]) if match else None

    def day(x, tag="BIRT"):
        value = iso(tree.date(x, tag))
        if re.fullmatch(r"\d{4}-\d\d-\d\d", value):
            try:
                return Day.fromisoformat(value)
            except ValueError:
                warnings.add(f"{x} {tag} {value} – kontrollera kalendern")
        return None

    warnings = set()
    changed = {x for x in tree.records if not base or base.get(x) != tree.records[x]}
    review = changed.intersection(tree.kind("FAM"))
    label = tree.label
    for x in changed.intersection(tree.kind("INDI")):
        review.update(tree.fields(x, "FAMC") + tree.fields(x, "FAMS"))
        for earlier, later in [("BIRT", "DEAT"), ("DEAT", "BURI")]:
            a, b = day(x, earlier), day(x, later)
            if a and b and a > b:
                warnings.add(f"{x} {label(x)} {later} {b} före {earlier} {a}")
        born, baptized = day(x), day(x, "CHR")
        if born and baptized and not 0 <= (baptized - born).days <= 21:
            warnings.add(f"{x} {label(x)} döps {(baptized - born).days} dagar efter födelsen")
    for f in review:
        wed, kids = year(f, "MARR"), tree.fields(f, "CHIL")
        for p in tree.parents(f):
            born, dead, mother = year(p), year(p, "DEAT"), p in tree.fields(f, "WIFE")
            if born and wed and not 16 <= wed - born <= 60:
                warnings.add(f"{f} {label(p)} gifter sig vid {wed - born}")
            if dead and wed and wed > dead:
                warnings.add(f"{f} {label(p)} gifter sig efter sin död")
            for k in kids:
                b = year(k)
                if b and born and not 16 <= b - born <= (50 if mother else 65):
                    warnings.add(f"{f} {label(p)} är {b - born} när {label(k)} föds")
                if b and dead and b > dead + (0 if mother else 1):
                    warnings.add(f"{f} {label(k)} föds efter att {label(p)} dött")
        for k in kids:
            if wed and year(k) and year(k) < wed:
                warnings.add(f"{f} {label(k)} föds före vigseln")
        births = sorted((d, label(k)) for k in kids if (d := day(k)))
        for (a, n), (b, m) in pairwise(births):
            if 1 < (b - a).days < 270:
                warnings.add(f"{f} {n} och {m} föds med {(b - a).days} dagar emellan")
    return sorted(warnings)
