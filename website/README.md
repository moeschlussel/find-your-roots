# Build a private family website

[Run the private site](hosted/README.md) · [Open the visual gallery](GALLERY.md) · [Download the working preview](preview.html) · [See the data model](DATA.md)

Give your assistant this request after you have checked the interview summary and evidence:

> Build a private family archive with the Find Your Roots website starter from our approved case. Ask me where to save it and who it is for. Keep proposed links visible and let me test reader, contributor and owner roles locally before inviting anyone.

For a revision:

> Update the private case JSON from the approved evidence. Preserve the existing IDs and citations, rebuild a separate preview, and show me the changes for review.

## Run the sample

Download the repository ZIP and extract it or download only `website/preview.html`. Double-click `preview.html` on macOS or Windows. No install, server, account or internet is needed to view it. GitHub’s own file screen shows the file and its raw-download control. The interactive page runs after you open the downloaded HTML in a browser.

## Change to a different family

1. Ask for the private folder, audience and approved people, claims and artifacts. Use role labels or omit living people. Translate the approved checkpoint into a **new** case JSON using [the data model](DATA.md). Keep the new JSON and finished HTML outside this repo and shared or auto-publishing folders.
2. Use the existing source and the private JSON to build the HTML. Python 3 is needed only to build a new version. From the extracted repository root, with private paths specific to your computer:

   macOS:
   ```sh
   python3 website/build.py "/path/to/private-case/case.json" "/path/to/private-case/family.html"
   ```

   Windows PowerShell:
   ```powershell
   py -3 website\build.py "C:\PrivateCase\case.json" "C:\PrivateCase\family.html"
   ```

   To prove clean data substitution, build `website/sample/rowan.json` to a separate temporary HTML file using the same command pattern. It should show Ena Rowan, a single record, and appropriately empty views. It includes none of the Vale family data. The build reads only the input case and the template files and the bundled map outline.
3. Verify navigation, record crosslinks, picture captions and places. Inspect the exported HTML for demo names, missing citations, or any data the audience has not approved. Test a mobile viewport around 390px wide, desktop, keyboard focus, and a sparse view. Check the page in offline mode.
4. For chat-only use, return the page outline, example profile with its citations, data model, and exact export instructions. Describe what was possible with the available tools.

## What each edition does

| Feature | Offline HTML preview | Private site |
| --- | --- | --- |
| Tree | Branch picker, branch expansion, re-rooting, zoom, pedigree, documented ancestor fan, descendants, big tree, Sky and Circle | Same charts after sign-in |
| Profiles and directory | Preview, full dossier, life events, linked stories, photos, gravestones, records, parent links and search | Deep links within the signed-in archive and private file access |
| Cousins, timeline and places | Documented cousin calculations, degree and removed filters, lifespan bars, event-year filter, schematic and geographic route maps and cities | Same views from the approved shared edition |
| Stories, research and archive | Source-linked stories, guided tour, Whiteboard, evidence confidence, record filters, annotations and open questions | Per-account saved profiles, sources and stories |
| Contributions | Session-only local correction drafts and JSON export | Contextual submissions, attachments, persistent owner inbox, review history, mark reviewed or resolved, reopen |
| Accounts and storage | Files shared by the owner outside the application | Reader, contributor and owner roles, protected media, access checks, sign-out and revocation, local case updates and backups |

See the [feature coverage checklist](FEATURES.md) for the differences from the reference archive and how to test them.

## Privacy

An offline HTML copy contains all exported evidence in its own source. Anyone with the file can read it. Keep it in a private folder and review media metadata before sharing. The [private site](hosted/README.md) serves one approved edition after sign-in, keeps submissions and files private, and separates owner review from tree edits. Use a new private directory for each family. For a remotely hosted edition, configure HTTPS and test the deployed access policy before inviting relatives.

The bundled geographic view uses [Natural Earth’s public-domain 1:110m land outline](https://www.naturalearthdata.com/downloads/110m-physical-vectors/110m-land/). The example places and journeys are fictional.
