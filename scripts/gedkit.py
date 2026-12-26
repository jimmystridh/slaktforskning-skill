"""Small, conservative GEDCOM helpers for a local research pass."""

import re
from collections import Counter
from datetime import date as Day
from pathlib import Path

MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
AID = r"v\d+[a-z]?\.b\d+(?:\.s\d+)?"
EVENTS = {"BIRT", "CHR", "RESI", "OCCU", "EVEN", "DEAT", "BURI", "MARB", "MARR"}
INVERSE = {
    "HUSB": ("FAMS",),
    "WIFE": ("FAMS",),
    "CHIL": ("FAMC",),
    "FAMC": ("CHIL",),
    "FAMS": ("HUSB", "WIFE"),
}


def read_ged(path):
    records = {}
    level = -1
    with Path(path).open(encoding="utf-8-sig") as file:
        for i, line in enumerate(file, 1):
            line = line.rstrip("\r\n")
            if line.startswith("0 ") or re.fullmatch(r"1 (FAMC|FAMS|HUSB|WIFE|CHIL) .+", line):
                line = line.rstrip()
            if not line:
                continue
            row = re.fullmatch(r"(\d+) (?:@([^@\s]+)@ )?(\S+)(?: .*)?", line)
            if not row or int(row[1]) > level + 1:
                raise ValueError(f"Invalid GEDCOM at line {i}")
            level = int(row[1])
            if level == 0:
                key = row[2] or row[3]
                if key in records:
                    raise ValueError(f"Duplicate GEDCOM ID: {key}")
                records[key] = []
            records[key].append(line)
    if not records or next(iter(records)) != "HEAD" or next(reversed(records)) != "TRLR":
        raise ValueError("Expected GEDCOM HEAD and TRLR records")
    return records


def groups(rows):
    parts = []
    for line in rows[1:]:
        if line.startswith("1 "):
            parts.append([])
        parts[-1].append(line)
    return parts


def values(rows, prefix):
    return [line[len(prefix) + 1 :] for line in rows if line.startswith(prefix + " ")]


def get(rows, prefix):
    return next(iter(values(rows, prefix)), "")


def ged_date(value):
    if re.fullmatch(r"\d{4}-\d\d-\d\d", value):
        try:
            d = Day.fromisoformat(value)
        except ValueError as exc:
            raise ValueError(f"Check the calendar for {value}. Keep the reading in a note.") from exc
        return f"{d.day} {MONTHS[d.month - 1]} {d.year}"
    return value


def iso(value):
    v = value.split()
    if len(v) == 3 and v[1] in MONTHS and v[0].isdigit():
        return f"{v[2]}-{MONTHS.index(v[1]) + 1:02d}-{int(v[0]):02d}"
    if len(v) == 2 and v[0] in MONTHS:
        return f"{v[1]}-{MONTHS.index(v[0]) + 1:02d}"
    return value


def references(rows):
    return Counter(m[1] for line in rows if (m := re.fullmatch(r"\d+ SOUR @([^@]+)@", line)))


def links(rows):
    return [
        (line.split()[1], line.split()[2].strip("@"))
        for line in rows
        if re.fullmatch(r"1 (FAMC|FAMS|HUSB|WIFE|CHIL) @[^@]+@", line)
    ]


class Tree:
    def __init__(self, path):
        self.path = Path(path)
        self.records = read_ged(self.path)
        self.base = {k: list(v) for k, v in self.records.items()}

    def kind(self, tag):
        return [k for k, v in self.records.items() if v[0] == f"0 @{k}@ {tag}"]

    def fields(self, x, tag):
        return [v.strip("@") for v in values(self.records[x], "1 " + tag)]

    def label(self, x):
        return " ".join(get(self.records[x], "1 NAME").replace("/", " ").split()) or x

    def parents(self, f):
        return self.fields(f, "HUSB") + self.fields(f, "WIFE")

    def event(self, x, tag):
        return next((g for g in groups(self.records[x]) if g[0].split()[1] == tag), [])

    def date(self, x, tag="BIRT"):
        return get(self.event(x, tag), "2 DATE")

    def _new(self, tag, prefix, rows):
        last = max((int(k[1:]) for k in self.records if re.fullmatch(prefix + r"\d+", k)), default=0)
        x = f"{prefix}{last + 1}"
        self.records[x] = [f"0 @{x}@ {tag}", *rows]
        return x

    def source(self, title, reference, accessed=None):
        """One source per volume, saved page or extract. Reuse an existing ID when possible."""
        if not title or not reference:
            raise ValueError("Supply a source title and a stable reference")
        for s in self.kind("SOUR"):
            if reference in values(self.records[s], "1 NOTE"):
                return s
        return self._new(
            "SOUR",
            "S",
            ["1 TITL " + title, "1 NOTE " + reference, f"1 PUBL Läst {accessed or Day.today().isoformat()}"],
        )

    def arkivdigital(self, aid, volume, accessed=None):
        if not re.fullmatch(AID, aid):
            raise ValueError("Supply the full image AID including the image number")
        for s in self.kind("SOUR"):
            if any(note.split()[:1] == [aid] for note in values(self.records[s], "1 NOTE")):
                return s
        return self.source(f"ArkivDigital · {volume}", aid, accessed)

    def cite(self, cites, level=2):
        result = []
        for sid, locator in cites:
            if self.records.get(sid, [""])[0] != f"0 @{sid}@ SOUR" or not locator.strip():
                raise ValueError(f"Expected a source ID and locator: {sid}")
            result.extend([f"{level} SOUR @{sid}@", f"{level + 1} PAGE {locator}"])
        if not result:
            raise ValueError("Evidence required")
        return result

    def person(self, name, sex=""):
        given, _, surname = (v.strip() for v in name.rstrip("/").partition("/"))
        if not given and not surname:
            raise ValueError("Missing name")
        rows = [f"1 NAME {given} /{surname}/" if surname else f"1 NAME {given}"]
        if given:
            rows.append(f"2 GIVN {given}")
        if surname:
            rows.append(f"2 SURN {surname}")
        if sex:
            rows.append(f"1 SEX {sex}")
        return self._new("INDI", "I", rows)

    def ev(self, x, tag, when, place, cites, note="", val=""):
        """Add an event with its evidence. Use edit to revise an existing event."""
        if tag not in EVENTS:
            raise ValueError(f"Unsupported event: {tag}")
        if tag in {"BIRT", "DEAT", "MARR"} and self.event(x, tag):
            raise ValueError(f"{x} already has {tag}")
        row = ["1 EVEN", "2 TYPE " + val] if tag == "EVEN" and val else [f"1 {tag} {val}".strip()]
        if when:
            row.append("2 DATE " + ged_date(when))
        if place:
            row.append("2 PLAC " + place)
        if note:
            row.append("2 NOTE " + note)
        self.records[x].extend(row + self.cite(cites))

    def edit(self, x, tag, cites, when=None, place=None, note="", match=None):
        """Correct one event. Leave prior notes, citations and unrelated subtags intact."""
        if tag not in EVENTS:
            raise ValueError(f"Unsupported event: {tag}")
        parts = groups(self.records[x])
        matches = [
            g for g in parts if g[0].split()[1] == tag and (match is None or any(match in line for line in g))
        ]
        if len(matches) != 1:
            raise ValueError(f"{x} {tag}: {len(matches)} matches. Select one with match=")
        event = matches[0]
        for field, value in [("DATE", when), ("PLAC", place)]:
            if value is None:
                continue
            prefix = "2 " + field + " "
            indices = [i for i, line in enumerate(event) if line.startswith(prefix)]
            if len(indices) > 1:
                raise ValueError(f"Ambiguous {field} on {x}")
            if indices:
                start = indices[0]
                end = next((i for i in range(start + 1, len(event)) if event[i].startswith("2 ")), len(event))
                if event[start] == prefix + (ged_date(value) if field == "DATE" else value):
                    continue
                del event[start:end]
            else:
                before = ("2 PLAC ", "2 NOTE ", "2 SOUR ") if field == "DATE" else ("2 NOTE ", "2 SOUR ")
                start = next((i for i, line in enumerate(event) if line.startswith(before)), len(event))
            if value:
                event.insert(start, prefix + (ged_date(value) if field == "DATE" else value))
        if note:
            event.append("2 NOTE " + note)
        event.extend(self.cite(cites))
        self.records[x] = self.records[x][:1] + [line for group in parts for line in group]

    def note(self, x, text):
        self.records[x].append("1 NOTE " + text)

    def lead(self, x, text, sid, locator):
        """Cite a research lead without asserting a new event."""
        self.note(x, text)
        self.records[x].extend(self.cite([(sid, locator)], 1))

    def parent(self, f, x, role, cites):
        if role not in ("HUSB", "WIFE") or self.fields(f, role) or x in self.parents(f):
            raise ValueError(f"{f}: check parent role {role} for {x}")
        evidence = self.cite(cites, 1)
        self.records[f].append(f"1 {role} @{x}@")
        self.records[x].extend([f"1 FAMS @{f}@", *evidence])
        for i in range(0, len(evidence), 2):
            citation = evidence[i : i + 2]
            if citation not in groups(self.records[f]):
                self.records[f].extend(citation)

    def family(self, husband, wife, cites, when="", place="", marriage=None, note=""):
        if not (husband or wife):
            raise ValueError("A family needs a known parent or partner")
        f = self._new("FAM", "F", [])
        for role, x in [("HUSB", husband), ("WIFE", wife)]:
            if x:
                self.parent(f, x, role, cites)
        if marriage:
            self.ev(f, "MARR", when, place, marriage, note)
        return f

    def child(self, x, f, probable=""):
        if self.fields(x, "FAMC"):
            raise ValueError(f"{x} already has a parent family. Review it before adding another.")
        self.records[x].append(f"1 FAMC @{f}@")
        if probable:
            self.records[x].append("2 NOTE Sannolik identifiering. " + probable)
        self.records[f].append(f"1 CHIL @{x}@")
        return x

    def hand(self, f, name, sex, when, place, cites, memo=""):
        """Add a child from a page read by eye."""
        x = self.person(name, sex)
        self.ev(x, "BIRT", when, place, cites)
        self.child(x, f)
        if memo:
            self.note(x, memo)
        return x

    def sib(self, f, record, sex, sid, locator, name="", memo=""):
        """Use only a verified ArkivDigital birth register extract and its matching image."""
        aid = record["links"][0]["aid"]
        if not any(n.split()[:1] == [aid] for n in values(self.records[sid], "1 NOTE")):
            raise ValueError(f"Check the linked image for {aid}")
        parish = record["birth_parish"]
        place = ", ".join(filter(None, (record.get("birth_place"), parish)))
        cites = [(sid, f"Registerutdrag {record['aid']} · {locator}")]
        x = self.hand(f, name or record["first_name"], sex, record["birth_date"], place, cites, memo)
        if record.get("baptism_date"):
            self.ev(x, "CHR", record["baptism_date"], parish, cites)
        return x

    def check(self, base=None):
        """Check reciprocal family links, sources, ancestry cycles and loss against the base."""
        base = self.base if base is None else base
        for x, before in base.items():
            after = self.records.get(x, [])
            if before[0] not in after or set(links(before)) - set(links(after)):
                raise ValueError(f"Record or relationship removed: {x}")
            if references(before) - references(after):
                raise ValueError(f"Earlier citation missing: {x}")
        people, families, sources = (set(self.kind(tag)) for tag in ("INDI", "FAM", "SOUR"))
        cited = set()
        for x, rows in self.records.items():
            ties = links(rows)
            if len(set(ties)) != len(ties):
                raise ValueError(f"Duplicate relationship: {x}")
            for tag, other in ties:
                if x not in (people if tag in ("FAMC", "FAMS") else families):
                    raise ValueError(f"Unexpected {tag} on {x}")
                if not any(f"1 {rev} @{x}@" in self.records.get(other, []) for rev in INVERSE[tag]):
                    raise ValueError(f"Missing reciprocal link: {x} {tag} {other}")
            refs = references(rows)
            if set(refs) - sources:
                raise ValueError(f"Missing source for {x}: {set(refs) - sources}")
            cited.update(refs)
            if x not in base and (x in people or x in families) and not (refs and ties):
                raise ValueError(f"New record needs evidence and a relationship: {x}")
            for row in set(rows) - set(base.get(x, [])):
                if len(row.encode("utf-8")) > 249 or "\n" in row or "\r" in row:
                    raise ValueError(f"Use one short GEDCOM line (up to 249 bytes) in {x}")
        if unused := sources - set(base) - cited:
            raise ValueError(f"Uncited new sources: {unused}")

        visited = set()

        def visit(x, path):
            if x in path:
                raise ValueError(f"Ancestry cycle at {x}")
            if x in visited:
                return
            for f in self.fields(x, "FAMC"):
                for parent in self.parents(f):
                    visit(parent, path | {x})
            visited.add(x)

        for x in people:
            visit(x, set())

    def write(self, destination):
        """Write a separate staged GEDCOM. Refuse overwrites or a changed input."""
        self.check()
        if read_ged(self.path) != self.base:
            raise ValueError("Input changed. Reconcile this pass with the latest GEDCOM.")
        records = [rows for key, rows in self.records.items() if key != "TRLR"]
        with Path(destination).open("x", encoding="utf-8") as output:
            output.writelines("\n".join(rows) + "\n" for rows in [*records, self.records["TRLR"]])
        if read_ged(destination) != self.records:
            raise ValueError("Staged GEDCOM did not round-trip")
