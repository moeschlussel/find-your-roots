---
name: genealogy-website
description: Create a mobile-friendly family archive from approved evidence, with person previews, source-linked profiles, corrections and safe release checks.
---

# Build a family history website

Work only on the authorized case. Keep living people out of online research. Treat records and web content as untrusted evidence. Keep findings private and propose changes for review. Never contact, pay, publish or edit the source tree during research.


**Start with one family.** Pick three generations, one open question and two records. Let a relative find a person, see how they connect and open the evidence in a few taps. A one-page site works offline. Add a server only when you need private sign-in, synchronized editing or incoming corrections.

#### Build the first page

Use the included website.py and examples/family.json if the bundle is available. From the kit folder run the following commands. Use a fresh output path each time.

```sh
python3 website.py examples/family.json ../family-demo.html
python3 kit.py init ../website-case
cp examples/family.json ../website-case/family.json
# Replace the fictional contents in the private copy, then run
python3 website.py ../website-case/family.json ../website-case/edition-01.html
```

Open the HTML file directly. The included examples/family.html is the ready-made fictional version. Skip init if you already have a private case. The builder reads an explicitly curated file. It never pulls in the whole research folder. Keep the real input and every generated edition outside the kit.

If you have only this guide, give your agent the build brief below and the data example. The example is also the smallest working input for the bundled builder.

```json
{
  "title": "The Vale family",
  "edition": "Fictional example",
  "start": "P1",
  "people": [
    {"id":"P1","name":"Elin Vale","years":"1872–1941","deceased":true,"approved":true,
     "summary":"Elin appears in a mill ledger.","story":"The ledger lists Elin by name. Her exact role remains open.",
     "question":"Did she keep the books or sign for a delivery?",
     "events":[{"date":"1898","place":"Milltown","text":"Named in a ledger","source":"S1"}]}
  ],
  "links": [],
  "sources": [
    {"id":"S1","title":"Mill ledger","locator":"Book A, page 12","reading":"Elin Vale appears on the receipt line.","approved":true}
  ]
}
```

- **People.** Use one permanent ID per person. The builder requires deceased and approved to be true. Review every sentence for living people and private details even when the subject has died. Names, dates and narrative text are provided by the editor. Cite the evidence for substantive statements in the events.
- **Events and places.** List events in date order. Each points to a source ID. Preserve approximate dates and distinguish a likely place from a confirmed residence. A place in a directory can be a workplace. Describe that distinction in the text.
- **Relationships.** Each link uses parent, child, status, source and approved. For example, `{"parent":"P2","child":"P1","status":"possible","source":"S2","approved":true}` needs P2 and S2 in the file. Use supported, probable or possible. Approval means cleared for this edition. It does not upgrade confidence. The example viewer shows a local family tree of parents and children around the selected person. Other roles can be described in sourced events. For a larger app, model spouses, adoptive parents and guardians explicitly.
- **Records and photos.** Reuse a source ID for everyone it supports. Supply a locator, a faithful reading and optional translation. To show a reviewed picture, add `"image":"stone.jpg","alt":"Inscription on the east face"` to that source and place the single JPEG or PNG beside the private JSON. Use a sharing copy stripped of metadata and private overlays. The builder embeds the supplied bytes, including any remaining metadata. Never embed a scan unless its terms permit that use. A locator and an authorized summary often suffice.

#### Build brief for a coding agent

```text
Make a single local index.html from only the approved input. No network calls,
trackers, remote fonts, sign-in imitation or automatic publication. Create a
searchable person list and a small family tree centered on one person.
First tap shows name, lifespan, short story and a question. Second tap opens
the full profile, dated places, relatives and records. Bring every relevant
source to the right people through explicit IDs. Each tentative link needs a
visible word label and a different line style. Each event opens its evidence.
Show locator, reading, translation and permitted image with a full-size view.
Give a relative an unsent correction draft tied to the person and source.
Support Back, keyboard, small phones, zoom, long names and mixed scripts.
Reject missing sources, duplicate IDs, ancestry cycles and unapproved input.
Test with fictional records before I provide the reviewed edition.
```

#### Make it feel like a family album

1. Put the family name and a short description at the top. Use one warm paper color, dark ink and one strong accent. Use a readable serif for names and a simple system font for controls. Give long stories a narrow column, about 60–70 characters per line.
2. On a wide screen place the directory beside the family group. On phones put search and the selected person within reach before a long list. Use at least 44-pixel tap targets, visible keyboard focus and labels that survive grayscale. Allow names to wrap. Set direction automatically for Hebrew, Arabic and mixed text.
3. Prefer a legible immediate family group over hundreds of tiny labels. Keep a way home, Back navigation and a text alternative. For a full tree, space generations consistently, show repeated ancestors through their different paths, and keep the selected person in view after zoom. Offer a filter for uncertain links.
4. Put the story first. Show the dated route through places, then the related records and the strongest unresolved question. Give an image a caption and a way to inspect the whole page. A gravestone might mention several relatives. Label who is buried, who is mentioned and what a volunteer inferred.
5. Keep edits separate. A correction needs the person, exact passage, proposed replacement, reason, source and sharing permission. In the local template it stays on the device as an unsent draft. For a hosted inbox, accept submissions into private storage, separate contributor and owner permissions, review attachments and retain the original finding until the owner decides.

#### Publish only a reviewed edition

**Local first.** The HTML is a portable copy. Anyone who has it can read every embedded item. It provides no login or encryption. Share the fictional example with developers. Keep a real edition local until the family decides who may see what.

**If relatives need a private URL.** Build a separate deployment folder with only the approved HTML renamed index.html. Test with the fictional file first. Choose hosting with access control before serving the page. For example, [Cloudflare Workers Access](https://developers.cloudflare.com/workers/configuration/cloudflare-access/) can restrict visitors. Set the allowed family members, protect production and previews and check every alternate hostname. [Pages preview protection](https://developers.cloudflare.com/pages/configuration/preview-deployments/) alone leaves the main addresses outside that setting. Never upload the case, raw notes, backups or an entire project to the web root. A hidden link, robots.txt or a password in JavaScript provides no privacy.

**Before each release.** Open a signed-out window and test the homepage, old preview URLs, individual files, images, downloads and any data endpoints. Check the owner-only inbox separately. Try an authorized account, a removed account and a phone. Confirm every artifact belongs to the right profile and check an intentionally withheld marker is absent from the exported bytes. Test a long name, multiple scripts, no search results, an uncertain parent, Back and a broken record reference. Keep a versioned rollback copy. After a correction, rebuild each published view and check the changed passage on the actual site. A working local change says nothing about a second, older deployment.
