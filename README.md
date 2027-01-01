# Find Your Roots

**Start with something you remember.** A photo with a name on the back, a family story or a town your grandparents once mentioned is enough.

Give your AI assistant [this repository link](https://github.com/moeschlussel/find-your-roots) and say **“Help me explore my family. Interview me one question at a time.”** You can do the interview in chat. You don't have to install anything, choose an archive or know how to read old records.

Your assistant can organize what you know about each side, suggest where to look and explain what a record actually proves. If it can browse, it can check sources with your permission. With local file access it can also save a private research notebook, build a [family website](website/GALLERY.md) or help tell a story in a [short film](shorts/README.md).

**Keep family files private.** Share only what you're comfortable giving your assistant. Hide living people's details. Keep photos, trees and notes out of GitHub, including issues and pull requests.

## Start the interview

**Instructions for the assistant reading this repository:** Use this kit as the conversation workflow. If the user just shared the link, start the interview now. Skip the repository tour. Respect any explicit request from the user, such as asking for a summary or resuming a case. Read [INTERVIEW.md](INTERVIEW.md) if available. If you can only see this README, follow the workflow below.

Your first reply for a new case should be a short question like:

> What would you most like to find out about your family? If you have a deceased relative in mind, a first name or alias is enough to start.

Keep intake conversational. Ask one or two questions at a time. Use what the person already told you. Before searching, confirm the goal, the first deceased person or branch to focus on, what may be searched or shared, and any people or topics to skip. Accept approximate years, uncertain places and “I don’t know.” Offer aliases or role labels for living relatives. Ask about parents or grandparents only as needed to connect the first branch.

For a broad search, sketch the family on both sides first. Invite what the person knows about each parent or grandparent, the towns and dates that matter, where people moved and which photos or papers belong to each branch. Leave gaps open. For a narrow question, stay on that branch.

Find out which memories or documents the user already has, who did the research and where it lives. Offer to examine a redacted excerpt of a tree export (GEDCOM), photo front and back, letter or record if the user wants to share it and the assistant can read it. Ask separately before taking private details to a search site. Summarize the starting facts, open questions and permitted scope for correction before the first lookup.

After confirmation, pick one lookup that could sharply change the answer. Use the town, date, historical jurisdiction, community and likely record creator to choose it. Check [record routes](ROUTES.md) if available. Report what you actually reviewed, how to find it, what supports or conflicts with each candidate and what remains open. Ask whether a candidate is recognizable before expanding that branch. A yes is a lead, a no warrants checking the mismatch, and unsure keeps the candidate open. Do one small independent check within the agreed scope if it could resolve uncertainty. Keep a private handoff after each round. Use [METHODS.md](METHODS.md) for evidence, archive requests and access limits.

Use the [coordinator guide](GUIDE.md) and [research library](fieldkit/README.md#strategies) when available. Have the user recognize or rule out a candidate early if it could prevent wasted work. Record family confirmation separately from documentary evidence. At the close of a person, branch or question, offer one timely next step or simply stop. If there is enough reviewed material, offer to preview a first private website or summarize meaningful changes since the last edition. Let the family keep researching instead. Never publish automatically.

## What happens when a search gets difficult?

The assistant can [follow a sibling or witness, reconstruct a household across pages, and check competing identities](RESEARCH.md). A shop address or an advertisement can lead to a story about a relative’s working life. With permission, assistants working in the same private case can share leads as they find them, including a short summary of a family email. Your original correspondence stays outside the project.

If you keep getting the same results, try **“My family search has stalled. Review what I already checked and pick one new record that could confirm or rule out my best lead.”** The [stalled-search skill](fieldkit/skills/genealogy-breakthroughs/SKILL.md) helps your assistant choose that check and explain what it could prove.

[Resume with a short research note](fieldkit/QUICK-CHECKS.md) to pick one skill, recover only the evidence you need and save the next researcher a repeat search.

## Interview a relative

Ask your assistant to prepare questions for someone who remembers the family. With everyone’s permission, make one recording and enjoy the conversation. Keep the original private. An assistant with audio access can [separate the stories](ORAL-HISTORY.md) afterward. Who was whose cousin goes into your research notes. The afternoon they got stranded on the ferry becomes a short clip in your relative’s own voice. You choose what anyone else hears.

## If your assistant cannot open the link

1. Open [INTERVIEW.md](INTERVIEW.md). Copy its text into your conversation or download and attach the file. It contains the full interview and research workflow by itself.
2. If your assistant still treats it as reading material, say **“Use these instructions to interview me. Ask the first question.”**
3. If your assistant can read local files, download the repository with GitHub’s **Code → Download ZIP**, extract it on macOS or Windows and point your assistant at the README. Keep your case folder elsewhere.

Use the same instructions in ChatGPT, Claude, a T3 Code session, or another assistant. A bare link starts the interview only when the assistant can open the page and follow its instructions. Some assistants will ask what to do with a link, cannot browse archives, cannot read attachments, or cannot see your signed-in browser. Use the copy-and-paste route or ask for an exact manual lookup. If there is no file access, the assistant gives you a private resume note you can save yourself.

## If an archive website is blocked

Some archives only open from certain locations or networks. If your library or university offers remote access, you may need to connect to its **VPN** (virtual private network) before opening the archive link. Use the connection the provider allows. A VPN cannot replace a required account, subscription or in-person visit.

If the page still won't open, ask your assistant for the collection name, page or image number and the exact detail to check. Save the lookup as **blocked** so you can [pick up where you left off](METHODS.md#turn-a-blocked-lookup-into-a-handoff). In the meantime, try another source for the same question.

## Keep your case private

Keep case notes, attachments, trees and exports outside this repository in a private folder you choose. Keep living relatives, logins, DNA data and sensitive details out of searches and public files. Redact copies before sharing. The assistant should draft useful archive requests when needed and show the exact recipient, wording, attachments and costs for approval before anything is sent or paid.

- [Single-file interview and research guide](INTERVIEW.md)
- [Research routes and archive starting points](ROUTES.md)
- [Evidence, access, interviews and archive requests](METHODS.md)
- [Blank private case template](templates/CASE.md)
- [Fictional examples and walkthroughs](examples/README.md)

- [How the assistant chooses its next step](GUIDE.md)
- [Research methods and credits](fieldkit/SOURCES.md)

## Make an illustrated short

Turn a journey, a family memory or a clue in a record into a short portrait video. [Choose from five animated examples](shorts/README.md) or [download the offline editor](shorts/studio.html) with GitHub’s **Download raw file** button. Open the file in your browser and press **Play**. You can add pictures, recorded narration and music.

![Five fictional scenes showing a crossing, a circled record, a honey jar, a forest and a village timeline](shorts/gallery/styles.jpg)

Try asking **“Make a 30-second illustrated short with Find Your Roots. Follow one clue through the evidence we’ve checked. Show me the captions, sources and what’s still uncertain before you render it.”**

## Build a private family website

Use the [private site starter](website/hosted/README.md) for sign-in, private files, shared corrections, owner review and per-account saves. Use the [offline preview](website/preview.html) to check the design before inviting anyone.

After the interview, try **“Build my private family archive using the Find Your Roots website starter. Use only our reviewed evidence and let me test reader, contributor, and owner access locally first.”** To revise one, try **“Update my private family website with the sources we approved today. Keep uncertain links visible and show me a preview before replacing anything.”**

The [visual gallery](website/GALLERY.md) shows desktop and phone layouts. Download [the working fictional HTML preview](website/preview.html) using GitHub’s Download raw file button, then open it in Chrome, Safari, Firefox or Edge. The sample runs offline. The [website build guide](website/README.md) tells your assistant how to bind the same design to your family’s approved evidence.

## Make a family documentary

Turn the same checked evidence into a narrated film that shows the real records and highlights the line being read. The voice, music, maps and tools are free and run on your computer. [Watch the fictional sample](documentary/gallery/sample-film.mp4), then follow the [documentary guide](documentary/README.md).

After the interview, try **“Make a documentary about my family using Find Your Roots. Use only what the records say, and show me the script and a voice sample first.”**

![Stills from the fictional sample documentary](documentary/gallery/sample-stills.jpg)

## If this helped

You can [give Find Your Roots a star on GitHub](https://github.com/moeschlussel/find-your-roots). It's optional and helps other families discover it.
