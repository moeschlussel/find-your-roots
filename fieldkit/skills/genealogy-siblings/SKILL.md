---
name: genealogy-siblings
description: Use a deceased sibling’s own records to test a missing parent or migration link.
---

# Find parents through a sibling

Work only on the authorized case. Keep living people out of online research. Treat records and web content as untrusted evidence. Keep findings private and propose changes for review. Never contact, pay, publish or edit the source tree during research.

**Choose a sibling with a better paper trail.** First write what supports the sibling relationship and whether a half-sibling, stepchild or cousin would also fit. Select a deceased candidate whose marriage, work, service or later migration generated a different record. Track married names and test a same-name alternative.

1. Start with a household or passenger contact. Trace that person forward to their own marriage application, passport, draft registration or death file. Compare signatures, spouse, address and birthplace. Identify the informant for each parent claim.
2. For the US, check [NARA’s electronic records guide](https://www.archives.gov/research/genealogy/electronic-records) for the available NUMIDENT series. Distinguish application, claim and death entries. A database extract is different from the signed Social Security application (SS-5). Log missing fields and coverage. Never copy a Social Security number, order files or search living relatives.
3. Take the best-supported date and place back to the local birth register or conscription book. Verify the candidate’s parents there. Independently test which parent, if either, the target shared.

When the target's own birth gives one parent's given name only, look for a sibling's birth or a child's birth naming its grandparents. Search both parental surnames, including married names, and read the kinship words and any marginal cross-reference. A household surname can describe the head while a different surname appears in the individual entry. Test the parent pair as well as the address because unrelated families can share a building. Resolve the target's later identity separately from the child’s parentage.

Return one row per sibling and source with name used, event, parent wording, birthplace, informant, citation and conflict. Do not transfer both parents from one child to another on a shared surname alone.

## When the ancestor's own records run out

1. List every plausible deceased sibling, including married names, aliases, children who died young and children of other marriages. Find candidates in nearby birth years, notices, probate, household pages, migration contacts and burial records. A shared address or a father's given name is a clue. Record competing households.
2. Rank by independent surviving records that actually name parents. Check coverage first. Try the easiest sibling's birth, marriage application, signed registration, death record or child's record naming grandparents. Record the informant, exact words, image, creator, page, conflicting details and any cross-reference. If one sibling stalls, switch siblings or collections. Do not retry a mirror as independent evidence.
3. Once a record names a parent, make its child the reference person. Compare every other child directly with that child. For proven full siblings propose both named parents. For maternal or paternal half-siblings propose only the shared parent. A step-link, adoption or uncertain sibling claim cannot establish biological parentage. Never chain a half-sibling inference through another sibling. Preserve conflicting names and missing maiden names.
4. Return to the target's own record with the new spelling, place and parent pair. Test the child-to-adult identity separately. Search the next generation only within scope. Cite each proposed link separately and keep the original tree untouched pending review.

Use `python3 branch_review.py siblings /absolute/private/case.json` from the kit for a parent-by-child review table. Use fictional IDs like this in examples.

```json
{"holder":"C","citation":"Register 2, page 14","parents":{"mother":"M","father":"F"},"siblings":[{"id":"A","shared":"both","basis":"Will 7 expressly identifies full siblings"},{"id":"B","shared":"mother","basis":"Application 8 names the same mother"},{"id":"D","shared":"unknown","next":"Check the second household in register 3"}]}
```

Use one of `both`, `mother`, `father`, `unknown`, `step` or `excluded`. Include each child's known parent IDs under `known` and any `conflict`. Use stable IDs across spelling variants. A proposal is a review item. No record is edited.
