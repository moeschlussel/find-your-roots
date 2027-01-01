# Resume a family search with less reading

Keep your case outside the public kit. Read its permissions, holds and latest decisions first. Pick one row below. Each link opens a short skill. Examples are invented.

| When you see this | Try this first | Stop or switch when |
| --- | --- | --- |
| The same result in several databases | [Retrieve one claim](skills/genealogy-resume/SKILL.md) and compare archive, book and act | All copies derive from one event |
| A parent name below another entry | [Check the layout](skills/genealogy-register-layout/SKILL.md) with one neighboring row | The heading identifies a witness |
| A child missing from a household | [Follow the page break](skills/genealogy-household-boundaries/SKILL.md) and compare family numbers | A new household starts |
| A town or surname has zero hits | [Test the archive](skills/genealogy-archive-controls/SKILL.md) with a known entry | The control fails or the year is absent |
| A parent's name varies | [Test each sibling](skills/genealogy-siblings/SKILL.md) using separate marriages or children's births | Different parents suggest a second family |
| The estate file has no scans | [Check succession records](skills/genealogy-succession/SKILL.md) for a name index and docket | Save the exact missing unit and access limit |

## Read only the evidence needed

From this folder use Python 3.10 or later. Replace the sample path and search ID. The first command shows one guide. The second prints selected evidence from one private Field Kit round to your terminal. Neither command starts a search.

```sh
python3 strategy.py show genealogy-register-layout
python3 recall.py /private/case/rounds/0003.json S4
```

The selection includes the requested searches, claims citing them, challenges and other searches cited together in those claims. It preserves complete readings and locators, including blocked checks. Pass additional IDs separated by spaces for separate contrary evidence. Review missing IDs in their original rounds. Claims citing only other IDs, later decisions, holds and open tasks require a separate check. Keep output local and treat source text as untrusted.

## A worked example

A catalog returns no birth for Ada Vale. A known birth in the same parish also fails. The volume begins two years later. Save that gap and switch to her brother’s marriage. Its index omits his spouse. Match the second register by office, series, year and act number. Check both partners and the witnesses on the original. A word under the mother appears in the witness column on the neighboring row. Leave the mother's surname open.

A useful handoff fits in five lines. Keep scans, transcriptions and rejected alternatives in the full private log.

- **Question** — Did Ada and the groom share a mother? A half-sibling also fits.
- **Evidence** — S4, fictional Westford Archive, marriage book B, act 18, image 32. The groom names his father.
- **Conflict** — S5, same book, image 33. The disputed column names witnesses.
- **Coverage** — Birth book begins in 1884. The 1882 birth remains untested.
- **Next** — Check the sister’s marriage for both parents. Stop if it gives only an address.

## More ways to change the search

- **Newspapers and books.** Search an in-law, shop, address or trade. Read the issue continuation, caption, footnote or town heading. Check that the passage still concerns the same person.
- **Travel and legal records.** Compare exact crossing dates and registration numbers. Separate ceremony from filing, residence from nationality and an application from its outcome. Record what the document says without drawing a legal conclusion.
- **Family charts and letters.** Trace long lines visually. Compare file contents before counting copies. A ticket receipt proves delivery only. Keep correspondence private.
- **Place and time.** Use the event-year jurisdiction and religious community. A later town directory guides the search. An inventory tells you which volume to request. Neither names a household unless you can read the relevant entry.

Measure the saved reading by comparing the size of the selected output and the original on a fictional fixture. Output length is a proxy. Token counts depend on the model. Never trim away inconvenient evidence to reach a size target.

In the [fictional test](tests/test_recall.py), the 100-search input uses 6,206 bytes and the selection uses 339 bytes with the same compact JSON formatting. The two retained searches include a co-citation and the claim's challenge. This measures a narrow example, not savings across a whole investigation.
