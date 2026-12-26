# Working with a local tree

Follow the project's existing format, language, research log and source layout. The optional helpers below work on UTF-8 GEDCOM files with Python 3.10 or later. Run commands from the skill folder. The tree tools use only the standard library, so `python3` also works in place of `uv run --no-project python`. If the project uses a database or another encoding, work on a fresh UTF-8 export and keep the original.

## Inspect the current copy

Set `GED` to the actual GEDCOM path and `ROOT` to a person ID from that file. Omit the ID to list people. Select the starting person from the user's question or project, especially when an export contains several branches.

```bash
uv run --no-project python scripts/tree.py "$GED"
uv run --no-project python scripts/tree.py "$GED" "$ROOT"
uv run --no-project python scripts/tree.py "$GED" "$ROOT" --stops
uv run --no-project python scripts/tree.py "$GED" --check
```

The branch view gives ancestor numbers, IDs, dates, places and occupations. `STOPP` marks a dead end or missing parent. Review qualifications and pedigree tags on parent links. Check the original file and log for other ways the project marks uncertainties. A repeated ancestor is expanded once. For multiple parent families, establish the type of relationship before treating a branch as biological.

## Prepare a research pass

For an update, start with a private working folder outside the project. Preserve the export, log, existing sources and any hand-edited viewer. If combining research passes, reconcile IDs, dates, places, spouses and family links against one current base before assigning new IDs.

```bash
umask 077
export WORK="$(mktemp -d)"
export GED ROOT
```

For each source, record the archive, series, volume, dates, page or AID, side, row or entry, and the reading that supports or contradicts the link. Include a stable public address or reference, retrieval date and search terms where useful. Keep permitted copies in the project's source archive, for example `kallor/`. Save the full spread alongside any extract. Exclude credentials, session links, tracking parameters and unrelated personal data. Record unsuccessful searches and inaccessible material separately.

## Stage a change

Prefer the project's own updater when available. Otherwise, write a short local `$WORK/pass.py` using [gedkit.py](../scripts/gedkit.py). The following **fictional example** adds a single known parent to a person with no parent family. Replace every example value with verified evidence and use only the relevant calls.

```python
import os
from pathlib import Path
from gedkit import Tree

tree = Tree(os.environ["GED"])
child_id = os.environ["ROOT"].strip("@")
sid = tree.arkivdigital("v123a.b45.s67", "Exempels socken C:1, 1870–1890")
evidence = [(sid, "S. 67, vänster, nr 8. Modern anges som Brita Exempel.")]
mother = tree.person("Brita /Exempel/", "F")
family_id = tree.family(None, mother, evidence)
tree.child(child_id, family_id)
tree.write(Path(os.environ["WORK"]) / "updated.ged")
```

- Reuse existing records and source IDs. Omit an unknown surname. For an existing one-parent family, use `tree.parent(family_id, person_id, "HUSB", evidence)` or `"WIFE"`. Put children from separate marriages in their own families. Adding a parent to a family affects **all** its children.
- For another archive, use `sid = tree.source(title, stable_reference)`. Make the reference specific to the saved page or extract. Add a relative file locator with `tree.note(sid, relative_path)` if useful. Each citation pairs the source ID with a short locator and observation.
- `tree.ev(person_id, "BIRT", when, place, evidence)` adds an event. Other supported tags include `CHR RESI OCCU EVEN DEAT BURI`, and `MARB` (lysning) or `MARR` on a family. Use `val="Utflyttning till"` with `EVEN` for a declared move. Leave the date empty for a grave without a supported burial date.
- Use ISO dates or GEDCOM precision such as `ABT 1711`, `BEF 1777`, `NOV 1722` or `1779`. ISO dates use the modern calendar. For an exceptional historical date, preserve the literal reading and calendar in a note and use only supported precision in the date field.
- `tree.edit(person_id, "BIRT", evidence, when=correct_date, place=correct_place, note=explanation)` replaces supplied values. A changed place removes its old coordinates and subordinate fields. Preserve the old reading and explain the correction. Use `match=` to disambiguate repeated events. Review older citations and search for outdated claims in the log and viewer.
- `tree.hand(family_id, name, sex, when, place, evidence)` adds a child from an original page. `tree.sib(family_id, record, sex, sid, locator)` uses a verified ArkivDigital birth register dictionary with `aid`, `first_name`, `birth_date`, `birth_parish` and `links[0].aid`. It also copies `birth_place` and `baptism_date` if present. Check the parents, dates and linked page first. For an indexing error use the original reading and cite the spread.
- For a qualified relationship, `tree.child(child_id, family_id, probable=explanation)` marks the link. State the missing evidence. If an importer hides link notes, also put the qualification on the child. For an open lead, use `tree.lead(person_id, explanation, sid, locator)` without creating a factual event.

## Verify and deliver

```bash
PYTHONPATH="$PWD/scripts" uv run --no-project python "$WORK/pass.py"
uv run --no-project python scripts/tree.py "$WORK/updated.ged" --against "$GED"
diff -u "$GED" "$WORK/updated.ged"
```

Review the diff, including earlier notes and citations. `--against` checks for lost records, family links and source references, missing reciprocal links, cycles and unsourced new relatives. Examine `KOLLA` warnings about ages, event order and birth intervals against the pages. The checks cannot establish identity. The helpers refuse to overwrite a file. For another attempt use a fresh output name.

If a local viewer is wanted, generate a separate, searchable Swedish summary. It includes personal information and uses no remote resources. The GEDCOM remains the full record, including custom tags and attachments.

```bash
uv run --no-project python scripts/tree.py "$WORK/updated.ged" "$ROOT" --html "$WORK/index.html"
```

Check names, search, relative links and citations. Update the research log with the conclusion, decisive evidence, rejected alternatives, unresolved links and next check. Before applying an update, compare the live tree with the base again. If it changed, reconcile and restage. Deliver the verified files in the requested location, keep source paths usable, and leave the original intact. Keep research files private unless sharing was explicitly requested.
