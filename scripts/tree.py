"""List people, walk an ancestor branch, or verify a staged GEDCOM."""

import argparse
import sys
from pathlib import Path

from gedkit import Tree, get, groups, iso, read_ged, values
from plausible import report


def describe(tree, x):
    def event(tag):
        group = tree.event(x, tag)
        return " ".join(filter(None, (iso(get(group, "2 DATE")), get(group, "2 PLAC")))) or "?"

    occupations = ", ".join(tree.fields(x, "OCCU"))
    return f"{tree.label(x)} [{x}] f. {event('BIRT')} d. {event('DEAT')} {occupations}".rstrip()


def walk(tree, root, stops):
    seen = set()

    def visit(x, number, depth, path):
        prefix = f"{'  ' * depth}{number}: "
        if x in path:
            raise ValueError(f"Ancestry cycle at {x}")
        if x in seen:
            if not stops:
                print(prefix + describe(tree, x) + " (redan visad)")
            return
        seen.add(x)
        families = [g for g in groups(tree.records[x]) if g[0].startswith("1 FAMC ")]
        if not families:
            print(prefix + describe(tree, x) + "   <<< STOPP")
            return
        for group in families:
            family = get(group, "1 FAMC").strip("@")
            marks = values(group, "2 PEDI") + values(group, "2 NOTE")
            marks += [n for n in tree.fields(x, "NOTE") if n.lower().startswith(("sannolik", "probable"))]
            if marks or not stops:
                print(prefix + describe(tree, x) + f" ({family})" + "".join(" · " + m for m in marks))
            for offset, role in enumerate(("HUSB", "WIFE")):
                parents = tree.fields(family, role)
                k = number * 2 + offset
                if not parents:
                    print(
                        f"{'  ' * (depth + 1)}{k}: {role} saknas [{family}] för {tree.label(x)} [{x}]   <<< STOPP"
                    )
                for parent in parents:
                    visit(parent, k, depth + 1, path | {x})

    visit(root, 1, 0, set())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gedcom", type=Path)
    parser.add_argument("root", nargs="?", help="person ID, with or without @ signs")
    parser.add_argument("--stops", action="store_true", help="show missing parents and qualified links")
    parser.add_argument("--check", action="store_true", help="check relationships, citations and dates")
    parser.add_argument(
        "--against", type=Path, help="check for lost records, family ties and citations against this base"
    )
    parser.add_argument("--html", type=Path, help="write a new self-contained offline viewer")
    args = parser.parse_args()
    tree = Tree(args.gedcom)
    people = tree.kind("INDI")
    root = args.root.strip("@") if args.root else None
    if root and root not in people:
        parser.error("Unknown person ID. Omit it to list the people in this file.")
    if args.stops and not root:
        parser.error("--stops requires a starting person ID")
    if args.check or args.against:
        base = read_ged(args.against) if args.against else None
        tree.check(base)
        for warning in report(tree, base):
            print("KOLLA", warning)
        print(
            f"OK · {len(people)} personer · {len(tree.kind('FAM'))} familjer · {len(tree.kind('SOUR'))} källor"
        )
    if root:
        walk(tree, root, args.stops)
    elif not (args.check or args.against or args.html):
        for x in people:
            print(describe(tree, x))
    if args.html:
        from viewer import write_html

        write_html(tree, args.html, root)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"{type(error).__name__}: {error}")
