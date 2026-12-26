"""Generate a local index from GEDCOM records without loading any other website."""

from html import escape
from pathlib import Path
from string import Template
from urllib.parse import quote

from gedkit import EVENTS, get, groups, iso, values

LABELS = {
    "BIRT": "Född",
    "CHR": "Döpt",
    "DEAT": "Död",
    "BURI": "Gravsatt",
    "MARB": "Lysning",
    "MARR": "Vigsel",
    "OCCU": "Yrke",
    "RESI": "Boställe",
    "EVEN": "Händelse",
}


def write_html(tree, destination, root=None):
    people, sources = tree.kind("INDI"), tree.kind("SOUR")
    if not people:
        raise ValueError("No people to display")
    titles = {x: tree.label(x) for x in people}
    titles.update({s: get(tree.records[s], "1 TITL") or s for s in sources})

    def href(x):
        return "#r-" + quote(x, safe="")

    def link(x):
        return f'<a href="{href(x)}">{escape(titles[x])}</a>' if x in titles else escape(x)

    def relations(title, ids):
        if not ids:
            return ""
        return f"<h2>{title}</h2><p>" + " · ".join(map(link, ids)) + "</p>"

    def notes(rows, level):
        return "".join(f'<p class="note">{escape(t)}</p>' for t in values(rows, f"{level} NOTE"))

    def citations(rows):
        out = []
        for i, line in enumerate(rows):
            parts = line.split(" ", 2)
            if len(parts) != 3 or parts[1] != "SOUR":
                continue
            sid = parts[2].strip("@")
            page = get(rows[i + 1 : i + 2], f"{int(parts[0]) + 1} PAGE")
            locator = " · " + escape(page) if page else ""
            out.append(f'<p class="citation">{link(sid)}{locator}</p>')
        return "".join(out)

    def facts(x):
        out = []
        for group in groups(tree.records[x]):
            tag = group[0].split()[1]
            if tag in EVENTS:
                heading = get(group, "2 TYPE") or LABELS[tag]
                date = iso(get(group, "2 DATE"))
                if tag == "BURI" and not date:
                    heading = "Gravplats"
                head = " · ".join(filter(None, (date, group[0][7:], get(group, "2 PLAC"))))
                out.append(
                    f"<section><h2>{escape(heading)}</h2>{escape(head)}"
                    + notes(group, 2)
                    + citations(group)
                    + "</section>"
                )
            elif tag in ("SOUR", "NAME"):
                out.append(citations(group))
        return "".join(out) + notes(tree.records[x], 1)

    def person(x):
        out = []
        for group in groups(tree.records[x]):
            if not group[0].startswith("1 FAMC "):
                continue
            f = get(group, "1 FAMC").strip("@")
            out.append(relations("Föräldrar", tree.parents(f)))
            if pedigree := get(group, "2 PEDI"):
                out.append(f"<p>{escape(pedigree)}</p>")
            out.append(notes(group, 2))
            out.extend(citations(g) for g in groups(tree.records[f]) if g[0].startswith("1 SOUR "))
            children = tree.fields(f, "CHIL")
            out.append(relations("Syskon i samma familj", [k for k in children if k != x]))
            half_siblings = dict.fromkeys(
                k
                for parent in tree.parents(f)
                for other in tree.fields(parent, "FAMS")
                if other != f
                for k in tree.fields(other, "CHIL")
                if k != x and k not in children
            )
            out.append(relations("Föräldrarnas barn i andra familjer", half_siblings))
        out.append(facts(x))
        for f in tree.fields(x, "FAMS"):
            out.append(f"<h2>Familj · {escape(f)}</h2>")
            out.append(" · ".join(link(k) for k in tree.parents(f) if k != x))
            out.append(relations("Barn", tree.fields(f, "CHIL")))
            out.append(facts(f))
        return "".join(out)

    menu, cards = [], []
    for tag, records in [("INDI", people), ("SOUR", sources)]:
        for x in sorted(records, key=lambda x: titles[x].casefold()):
            title = escape(titles[x])
            rows = tree.records[x]
            if tag == "INDI":
                subtitle = " · ".join(filter(None, (x, iso(tree.date(x)))))
                body = person(x)
            else:
                subtitle = "Källa · " + x
                body = "".join(
                    f"<p>{escape(t)}</p>"
                    for key in ("AUTH", "PUBL", "TEXT", "NOTE")
                    for t in values(rows, "1 " + key)
                )
            places = escape(" ".join(values(rows, "2 PLAC")))
            menu.append(
                f'<a href="{href(x)}" data-type="{tag}" data-places="{places}">{title} '
                f"<small>{escape(subtitle)}</small></a>"
            )
            cards.append(
                f'<article id="r-{escape(x)}"><small>{escape(subtitle)}</small>'
                f"<h1>{title}</h1>{body}</article>"
            )
    template = Path(__file__).resolve().parents[1] / "assets" / "viewer.html"
    person_count = "1 person" if len(people) == 1 else f"{len(people)} personer"
    source_count = "1 källa" if len(sources) == 1 else f"{len(sources)} källor"
    content = Template(template.read_text(encoding="utf-8")).substitute(
        home=href(root or people[0]),
        summary=f"{person_count} · {source_count}",
        menu="\n".join(menu),
        cards="\n".join(cards),
    )
    with destination.open("x", encoding="utf-8") as file:
        file.write(content)
