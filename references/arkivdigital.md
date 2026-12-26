# ArkivDigital

Use [ArkivDigital](https://app.arkivdigital.se/) through the user's authorized access, or inspect a supplied image or register extract. Keep the online tree and account settings untouched. If sign-in or a particular collection is unavailable, state the limitation and continue with saved records, Riksarkivet or another relevant archive. Distinguish blocked access from a search without results.

## Choose a register

The numbers in [the research guide](sources.md) are register collection numbers. Use the register name if numbers are hidden. Check geographic and date coverage before interpreting an empty result.

| No. | Register | Good for |
|---|---|---|
| 5 | Befolkningen i Sverige 1800–1947 | Birth dates, other household members and page references |
| 11 | Födda | Baptism, parents, farm and mother's age |
| 13 | Vigda | Bride's and groom's farms, previous marriages |
| 12 | Döda | Age at death and surviving relatives |
| 7 | Bouppteckningar | Heirs, surviving spouse and guardians. Search the spouse's name too |
| 37 | Generalmönsterrullor | Age, home province, patronymic, service and changes of name |
| 32 | Flyttattester | Compare the certificate with both parishes' moving lists |
| 29 | Population registers 1940–1990 | Later households, subject to privacy and access limits |
| 26 | Emigrants | People who vanish after about 1850 |

## From a search hit to the image

1. Start with a date and given name, then try the date and parish or the farm alone. Try spellings such as Staffan, Stephan and Staphan. If several words narrow the search too far, remove one at a time. For machine-read court books (HTR), start with one rare name or farm.
2. Open the full post. Compare everyone in the household and record its register ID separately from the linked image. For births and deaths, check parents, occupation, mother's age, dates and farm. An index can group neighbours into one household, read 7 as 17 or give a mother the wrong first name.
3. Open the linked image. Check the volume title, years, printed page, column headings, side and row. Read neighbouring images if the index points to the wrong spread. Look for continuations, ditto marks, crossed-out entries and later additions.
4. For partial coverage (“delar av Sverige”), browse the parish archive, volume list and image index. Try the parent parish of an annex and neighbouring parishes. A small parish can occupy a section of a volume labelled for a different parish or period.
5. Keep a locator even if the image cannot be saved. If permitted, keep the full spread locally and use a separate crop to read details. Reopen the relevant page before quoting it. Save only record data, without login details or temporary download links.

## Cite the right page

In an illustrative AID `v123a.b45.s67`, `v123a` is the volume **version**, `b45` the image and `s67` the printed page. Keep the version suffix. A different version can number images differently. The page number can refer to the right side when the entry is on the left. Record the side you actually read.

For that example the viewer link would be `https://app.arkivdigital.se/volume/v123a?image=45`. Use the image number after `b` in the link. Verify the opened spread against the AID before citing it. If only a printed page is known, locate it in the volume index first.

A useful citation combines parish and archive, series and volume, years, image AID, printed page, side and entry, the reading that supports the claim, and the date consulted. Keep any register ID alongside it. If you have only a register extract, say so and identify the original still needed.

## Read a saved spread

From the skill folder, use the optional local crop helper with Pillow. Supply the actual filenames. It writes a new image and leaves the original intact.

```bash
uv run --no-project --with pillow python scripts/see.py "$SPREAD" "$WORK/left.jpg" L
uv run --no-project --with pillow python scripts/see.py "$SPREAD" "$WORK/row.jpg" 1400x900+300+1200 --width 1600
```

Use `L` or `R` for halves with a small overlap, `A` for the whole page, or `widthxheight+x+y` in original pixels. Compare uncertain letters with the same hand elsewhere on the page.
