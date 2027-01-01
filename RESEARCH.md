# Research as a team

The family should never need to pick a research method, manage a queue or type a command. The lead assistant chooses the next test from the evidence. Use these rules on every approved case, including when working alone. A question about the project never starts a search.

## Keep clues available while work is in progress

Write down a useful clue as soon as you encounter it. An uncertain reading, old advertisement, rejected namesake or family email can give a second researcher a different way in. Keep the actual observation separate from your interpretation. Preserve enough detail to find the item again and say what would make the clue useful. A weak lead stays a lead.

Use the case owner's approved private folder. All agents with access to this notebook can read it. Branch filters organize work and do not provide access control. Use separate cases for separate audiences. Never include excluded branches, living identities, contact details, credentials, private URLs, raw correspondence, unapproved recordings or genetic data. Never put the notebook on GitHub or the family site.

**Email and correspondence.** Only use material the owner has authorized for this purpose. Record a private source alias, date, relevant historical claim, who first supplied it by role, whether it is firsthand or repeated, and the next test. A forwarded account and its original share an origin. A short reply saying a volume is missing can prevent many wasted searches. Do not ingest a mailbox, copy signatures, send messages or expose the material to a worker. For example, a recollection in a private email might suggest an approved public search for a mill in a particular town. Send the collector only that neutral question.

**Advertisements and small discoveries.** Record newspaper, issue, page, column, exact business spelling, date, location and credit. Keep the advertised product, shop address, proprietor and employee distinct. Check adjacent years in a directory or local register. Multiple printings of one ad do not establish multiple independent witnesses. Record a general street photo as context unless there is evidence identifying the actual building or person.

## Five default research decisions

### 1. Use the shared record of prior work

Before every lookup, review prior attempts, spelling variants, dates, filters, pages, columns, limits, active work and unresolved conflicts. If another agent has the assignment, choose a different one. Review the original source ID across providers. If two sites reproduce one certificate, count it once. A second reading of that certificate is a check on interpretation.

Distinguish **blocked**, **not covered**, **partly read**, **no match within the checked pages**, and **ruled out by evidence**. Only mark a coverage gap after verifying the catalog or holding institution. A missing digitized year says nothing about film, a separate index or the family's presence there. Save exactly where to resume. A changed spelling cannot fill a missing volume.

### 2. Work sideways when a direct search stalls

Start with the best-supported deceased relative or associate who left a different paper trail. Rank by whether a specific field could answer the question, strength of association and access. Check a sibling's marriage for the parents, a child's birth for a previous surname, a spouse's death for an informant, a witness's own marriage for a home town, or a neighbor's naturalization for a shared origin. Try a cemetery plot register where it fits.

Choose the strongest one or two tests within scope. Establish the association independently before borrowing information from another household. Keep possible half-siblings, unrelated boarders and family friends separate. Never copy both parents across a proposed sibling link. See [siblings](fieldkit/skills/genealogy-siblings/SKILL.md) and [witnesses](fieldkit/skills/genealogy-witness-chain/SKILL.md).

For a question that keeps returning the same clues, use the [stalled-search skill](fieldkit/skills/genealogy-breakthroughs/SKILL.md) to compare possible pivots before choosing a test. Save the old dead end, the locator or clue that opened a new route, and exactly what the new record adds.

### 3. Reconstruct the group behind every census or passenger entry

Read the column headings and the original before relying on an index. Check both halves of a manifest, reverse pages, repeated marks and continuation rows. Match the last three rows to the first three on the next page using page numbers, dwelling, family or ticket numbers. If out of scope or inaccessible, record exactly which part remains unread.

Write one dated household observation per group. Include the head, each permitted occupant, age, occupation, role as written and who it refers to. Note neighbors, sponsors, destination contacts, companion travelers and any people omitted from the transcription. Preserve variants. Never assume everyone on one ticket is related. An in-law label may refer to the head, not the person of interest.

Compare with an earlier and a later record if available. Follow the building through changes in numbering and district boundaries. Try the other side of the street when a map locates only odd or even numbers. Calculate birth ranges independently from each census reference date. Compare spouse, children and occupations before merging namesakes. See [page boundaries](fieldkit/skills/genealogy-page-joins/SKILL.md) and [age ranges](fieldkit/skills/genealogy-age-windows/SKILL.md).

### 4. Give major connections a fresh reader

Before proposing an important parent, spouse, sibling or cross-country identity, assign a separate reader a neutral locator and the exact fields to inspect. Withhold your preferred answer, existing tree, prior transcript and other agent's reasoning. Use a fresh context with no case-file access. Never put the proposed answer in a file title or locator.

Have that reader transcribe the relevant words, identify each role and test the strongest rival explanation. Compare the two readings only after both are recorded. List agreement, conflicts, alternatives and the next decisive check. Resolve a difference through a better scan, a separate record or a family question. Never vote a relationship into existence. If an independent reader is unavailable, label the review pending. A single agent's second pass is a self-check. Family confirmation can guide further work without establishing documentary proof.

### 5. Investigate a life, not just birth and death dates

Once a record places a person in a town and year, assign a historical investigator a narrow search based on the best available clue. A job title might lead to a union list, shop advertisement, business directory or trade journal. A move might lead to shipping notices, naturalization files or maps. Consider school, military, court, probate, land, religious and community records, local photographs and newspapers.

For each event capture **who, when, where, source, exact observation, alternative explanation and what it adds to the person's story**. Check that an apparent court participant really is the relative. Verify the outcome separately. A school catalog may give totals without listing teachers. Preserve leads that did not make the story. Credit every site, original institution and known author, transcriber or photographer. Never invent motives or attach a general historical event to a person without support. See [labor history](fieldkit/skills/genealogy-labor/SKILL.md) and [local newspapers](fieldkit/skills/genealogy-press-history/SKILL.md).

## How agents share work

The following details are for the assistant. With local files, use the same private case created by [the coordinator](GUIDE.md#assistant-only-tools). Use a local disk on the same machine. Avoid syncing live SQLite files across computers. If the host cannot run tools, keep the same fields in the approved private handoff. Do not promise concurrent access without a common store.

1. Read open assignments and search the notebook before starting. Check the approved case history too, especially older sessions that predate this notebook. A lead should summarize useful earlier results with their original locators and mark them as earlier readings.
2. Keep each assignment small. Claim an existing follow-up before working on it. When a new observation suggests a different route, save the clue with its next step while the first search continues. Other authorized agents can claim it immediately. Never send an entire case to a collector.
3. Use one lead for batch dispatch. Read-only workers return structured notes for the lead to save as each worker finishes. They cannot see the notebook or other workers' messages. Approved local agents can use the notebook independently during a running batch. A notebook claim reserves work, it never expands permission or spends money.
4. Finish with the record locator, pages read, outcome, next gap and contradictions. Cite entry IDs in the private handoff. State which results come from the same source. Before the next batch read new entries and review each return. Follow promising leads automatically inside agreed limits. Ask a short question instead of starting another long search when the answer would change the direction.

### Local notebook

Run `python3 research.py ACTION CASE` from the project root. Pass **one JSON object on standard input**. Use a private file or pipe for real data. The tool creates `research.sqlite3` inside the case. It does not read inboxes or initiate searches. These examples are invented.

```json
{"agent":"lead","branch":"mill","kind":"email","approved_summary":true,"origin":"memory-04","locator":"mail-07, 12 March, paragraph 2","note":"A relative recalled a violet shop near the ferry. The owner was not identified.","next":"Check the 1901 trade directory for flower sellers."}
```

```json
{"agent":"papers","branch":"mill","kind":"ad","origin":"milltown-violet-campaign","locator":"Fictional Milltown Weekly, 4 May 1901, p. 3 column 2, Town Library","note":"Vale Flowers advertised deliveries from Mill Road. No proprietor named.","next":"Compare shop number with the rate book."}
```

| Action | Input and effect |
| --- | --- |
| `add` | Save a short sourced entry like the examples. Kinds include email, ad, interview, clue, record, context, household, history, collateral, independent, followup and assessment. A next step opens the item for work. Use aliases for agents and branches. Save separate notes for separate tasks. |
| `find` | `{"branch":"mill","query":"violet"}` searches private entries. Filter by kind, origin, agent, owner or status. Use `{"status":"open"}` for work and `{"status":"active"}` for current reservations. Use `after` with the last ID for the next page. Recheck active tasks for changes to existing entries. |
| `claim` | `{"id":7,"agent":"books","minutes":45}` reserves one open entry atomically. The default is 60 minutes. After expiry another worker can take over. Check ownership before resuming. |
| `close` or `release` | Give the ID and agent. Close with a short `outcome` and cite the new evidence entry. Release unused work without an outcome. Only the current assignee can do so. |
| `gap` or `check` | Check uses country, place, collection, years and route. For a confirmed gap add those to a sourced note, then use gap. Use a stable route like `city-scans` and years like `1901-1908`. A matching overlap blocks that batch job. Split the years or use another verified route. An empty check only means no known rule. Recheck uncertain dates manually. |
| `households` | `{"branch":"mill"}` returns dated groups sorted by year. A manual household entry also needs year, address, group, members, neighbors and continuation. Use strings and mark unknowns. |
| `origins` | `{"branch":"mill"}` groups record IDs by normalized origin. Use a consistent original-record label even when the provider changes. Check for differently labeled duplicates by hand. |
| `archive` or `restore` | Give the entry ID. Archive irrelevant notes to hide them. Use `{"archived":true}` in find to include them. Never discard a conflict because it is inconvenient. |
| `delete` | For a dispensable standalone note, archive first. Then give `{"id":7,"agent":"books","confirm":true}`. Another agent's note also requires actual owner permission and `owner_approved:true`. No deletion of active work or automatic receipts. This removes the note only, not emails, originals, other entries or backups. |

The notebook trusts local agents with case access. Aliases and confirmation fields document intent, they do not authenticate people. Review a note before saving. Contact-pattern checks cannot catch every private detail. Keep private email and voice excerpts out of automated jobs. A redacted, approved historical fact can become a separate clue.

### Coordinator integration

Use the [existing session plan](examples/fictional-plan.json). Set `provider` to the same short ID for jobs on the same service so the coordinator keeps them in separate batches. Set `route` for each access path. Match the names and year ranges from coverage checks. Use `task_id` to take an open notebook assignment as part of dispatch. Do not claim it manually as well. For a different agent's redacted public-source clue, give `lead_ids` and `approved_leads:true` only with permission. The coordinator limits this to selected same-branch records, context, ads, household entries and clues. Never paste raw email into a brief.

The coordinator automatically chooses methods from the topic, collection and brief. Use `stalled:true` for a direct dead end or `relationship:true` for a consequential connection. A miss queues a collateral test. A census or manifest calls for the whole group. A hit can open a historical task and a proposed link queues a second reading. Each return, including a failed worker, has a receipt. A follow-up remains a proposal until the lead assigns an eligible check. Use the next approved batch to give open history or collateral tasks a specific collection and field. Keep the same budget. Never start another round just to empty a queue.

For a new independent reading, use a job like this after reviewing the first return. Replace both sample IDs with actual case IDs. Use `--review-model MODEL` on the run command if the host supports a different approved model. Otherwise the tool starts a fresh process using the same model. The reader receives a neutral question and the record coordinates. Keep these coordinates free of theory. No earlier result, collector brief or notebook clue is passed.

```json
{"branch":"mill","topic":"independent","check_of":1,"task_id":7,"country":"USA","place":"Milltown","years":"1901","collection":"Practice census","field":"District 3, sheets 9A and 9B, lines 49–52","brief":"Independent reading","route":"original","provider":"town-library"}
```

After reviewing the two returns, use `python3 guide.py compare CASE` with the two attempt IDs. Separate source support, contrary evidence and an alternative. Use `open`, `disputed` or `propose`. For a proposal, also supply `link` with the exact relationship being tested, `original_source` and `reader_source` with each attempt’s local source ID, such as `S1`. Both must point to inspected original images in this tool. Even agreement is one underlying record if both read the same image. The tool never updates a family tree.

```json
{"id":1,"reader":2,"decision":"disputed","support":"Both readers found household 21.","conflict":"The relationship word is unclear.","alternative":"The second surname may belong to the next family.","next":"Read the next sheet and check the household number."}
```

For an unresolved parent, follow [the sibling method](fieldkit/skills/genealogy-siblings/SKILL.md). Test each child and parent separately. Capture method feedback on every handoff. At kit review use [Branch review tools](fieldkit/README.md#branch-review-tools) to check upstream changes before adopting tested improvements.

## Source links

Record the permanent record or image viewer link in `url` and the surrounding register or search collection in `collectionUrl` as soon as you find them. Keep `origin` consistent across copies. Include repository, contributor, series, volume, page, frame and line in `locator` when known. Describe whether you inspected an index, transcription or original. Check adjacent images for related entries and log what you checked.

The notebook keeps these fields in the entry’s `details`. Carry both into the approved website source and cite its ID beside each relevant claim and image. Put the link next to the evidence in every handoff and answer. For offline items, give the credit and locator and omit unavailable URLs. Verify each destination and access level before release. Never use session links, signed downloads or private correspondence URLs.
