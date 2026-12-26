# Släktforskning

An agent skill for tracing Swedish families through church books, household rolls, probate inventories, military records and migration records in Sweden, Denmark and America. It helps distinguish people with similar names and explains the evidence for each relationship.

## Install

```sh
npx skills add jimmystridh/slaktforskning-skill --skill slaktforskning
```

For manual installation, [download the skill ZIP](https://github.com/jimmystridh/slaktforskning-skill/releases/latest/download/slaktforskning.zip) and extract the `slaktforskning` folder into your agent's skills directory. Keep an existing custom version separate.

## Try it

> Use $slaktforskning to read this Swedish birth record. Transcribe the entry, distinguish the birth and baptism dates, and explain which words identify the parents.

> Använd $slaktforskning för att följa familjen från husförhörslängden till nästa församling. Vilka släktband är belagda och vilka är fortfarande osäkra?

Start with a scan, a source reference, a known person and parish, or a local GEDCOM file. The skill works in the language you use. Its [ArkivDigital guide](references/arkivdigital.md) covers register searches and image citations. Access to subscription records depends on your own account.

## Local tools

The [tree guide](references/local-tree.md) covers ancestor lists, missing parents, cited changes, consistency checks and an offline HTML viewer. These tools use Python 3.10 or later. The optional scan cropping helper also uses Pillow.

Keep family data, archive images and generated viewers in a private working folder. The [research guide](references/sources.md) explains how to weigh original records, conflicting dates and index entries.
