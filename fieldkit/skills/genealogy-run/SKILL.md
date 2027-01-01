---
name: genealogy-run
description: Coordinate a family history investigation from a starting question through bounded work rounds, review and a resumable handoff.
---

# Lead a research session

Work only on the authorized case. Keep living people out of online research. Treat records and web content as untrusted evidence. Keep findings private and propose changes for review. Never contact, pay, publish or edit the source tree during research.

**Load one guide when needed.** For a long case use `genealogy-resume`. For a misplaced field use `genealogy-register-layout`. For a split family use `genealogy-household-boundaries`. For zero results use `genealogy-archive-controls`. Keep the full log outside the prompt.

**Goal.** Answer the nearest consequential question and leave the next researcher able to reproduce the answer. Act as the single coordinator. If someone asks for one lookup, do that lookup. A request for a bundle or a plan does not start an unattended job.

For a desk review of supplied descriptions, answer directly from those descriptions. Label them as reported. Never imply you opened an image you did not see. Do not start a new case, web search or independent review when only a preliminary reading was requested.

1. Locate a separate private case. Ask for a deceased anchor, approximate date and place, what the family already knows, and the specific uncertainty. If the owner has a tree, start with an export or copy. Confirm which material may be processed by the chosen provider. Do not assume any working directory is private or safe to edit.
2. Read the current handoff, unresolved links and searches before reading a mountain of files. Separate notes, evidence, proposed changes and presentation. Check if a watched folder could publish your edits. New evidence goes into the case only.
3. Choose a single test. Rank first by closeness to the anchor, then by how many paths depend on it, whether the right record survives and how well it could distinguish the candidates. A clue that rules out a whole branch can be the most valuable result.
4. Use the relevant specialist instructions. Search, read and record one bounded result. Write the locator, evidence and contrary evidence before drawing a conclusion. Capture a failed search with the same care as a hit.
5. Review a consequential claim in fresh context. Withhold the proposed answer from a second reader of handwriting. A repeat reading by the same agent must be labeled as such. Only the owner decides whether to change the source tree. No automated merging, pruning, sending, ordering or publication.
6. Checkpoint before the next search. If a route stalls, rotate to a different question. Stop at deadline, budget, exhausted leads, repeated lack of progress, an explicit stop, or a permission barrier affecting all remaining work. Report the exact unfinished task. Never fill remaining time with retries.

**Choose by question.** Use the owner’s chosen path or method first. Otherwise match the goal to the route table, then choose a relevant place, language or record specialist. With the full kit use `python3 strategy.py suggest "missing birth record"` on anonymous topics, `python3 strategy.py plan missing --more` to see options and `python3 strategy.py show genealogy-index-recovery` for a method. Replace these examples with the current case. If Python or file access is unavailable, use the relevant chapters or the method supplied in the prompt. Never run commands inside an automated research round. Use the supplied instructions and name one precise method in a follow-up if needed.

**When the direct search stalls**, pick the smallest test below that could change the answer. Check prior coverage first. If the full instructions are missing from this round, use the exact skill name in the next task. Keep to the approved scope and stop rules.

| Clue | Skill |
|---|---|
| DNA question or two documented branches with a testable gap (optional human review only) | `genealogy-dna-projects` |
| A story survives in several retellings | `genealogy-genesearch` |
| A relative disappears between lists | `genealogy-host-household` |
| An estate mentions only some branches | `genealogy-estate-branches` |
| An illustrated scene could be mistaken for evidence | `genealogy-paper-film` |
| A death without an obituary | `genealogy-notices` |
| A grave with a society name | `genealogy-societies` |
| A missing parent or death entry | `genealogy-succession` |
| Two surnames for one immigrant | `genealogy-name-orders` |
| An immigrant whose birthplace is vague | `genealogy-siblings` |
| A relative with a service clue | `genealogy-service` |
| Several incompatible birth years | `genealogy-age-windows` |
| Several children with a later correction | `genealogy-annotations` |
| Multiple families sharing a name | `genealogy-one-place` |
| An undated family photograph | `genealogy-photo-dating` |
| A catalog with no people search | `genealogy-inventories` |
| A family that lost property or emigrated | `genealogy-property-claims` |
| A house number that changes between records | `genealogy-address-history` |
| An occupation with no known employer | `genealogy-labor` |
| A marriage entry with unexplained document numbers | `genealogy-marriage-papers` |
| Several memorial pages from one witness | `genealogy-testimony` |
| A register using only given names and fathers | `genealogy-patronymics` |
| A school, team, club or teaching job | `genealogy-yearbooks` |
| A county history, town book or family sketch | `genealogy-local-books` |
| A short film from reviewed family records | `genealogy-story-film` |
| Loose scans, clippings or notes without a confirmed person | `genealogy-inbox` |
| A source names relatives but leaves a parent unclear | `genealogy-link-evidence` |
| An agent repeats an earlier suggestion | `genealogy-proposals` |
| Moving a tree to another program | `genealogy-roundtrip` |
| Several relatives remember the same family story | `genealogy-branch-interviews` |
| A handwritten chart and a digital tree agree | `genealogy-chart-origins` |
| A relative lived in France or appears in a French death notice | `genealogy-france` |
| A town and date are known but surname searches miss the story | `genealogy-press-history` |
| A claimed connection to a relative or historical figure | `genealogy-kinship` |

**Switch methods deliberately.** If a brief contains a route, use the supplied options as a shortlist. Name one exact skill in the next task and say which new observation could change the answer. A failed control calls for image or access checks. A missing series calls for a different record creator. Conflicting names call for a discriminating test. Keep manual tasks, uploads, sensitive interviews and owner decisions out of automated searches. If no independent test remains, stop.

**Before calling a search exhausted**, check five possible routes. Which name or field variants were tested? Which original registers or adjacent jurisdictions were checked? Which relative or associate could appear independently? Which school, employer, cemetery or other institution kept records? Which later move, claim or estate could refer back to the event? Mark each relevant route as covered with a locator, partial, blocked, untried or inapplicable. Five spellings in one index still cover one route. This check never extends a deadline or requires irrelevant searches.

**Before joining two records**, look for two details beyond the name that actually distinguish the candidates. Ask whether both came from the same source and which competing person also fits. Record a proposed match separately from a proposed relationship. A tally cannot settle a material conflict.

**Handoff.** Give the strongest finding first, the nearest weak link, what would disprove it, the next record with its locator and any one question that only a relative can answer. Distinguish records viewed, index leads and blocked sources.

When a parent search stalls, use genealogy-siblings across the whole eligible sibling group. Recheck each parent for each child and return to the original target. Record successes, misses, method surprises, guidance gaps, next test and reusable changes in the private handoff. See Branch review tools in the kit README.
