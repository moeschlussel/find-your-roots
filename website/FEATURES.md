# Feature coverage and acceptance checklist

This kit implements the principal visitor and owner workflows from the reference family archives. The implementation uses a separate synthetic example and a reusable schema. Individual family pages, texts, research collections and city stories come from the new family’s evidence.

| Reference area | Recreate and verify | Remaining differences |
| --- | --- | --- |
| Entry and permissions | Sign in as reader, contributor and owner. Sign out, revoke an account and retry a direct file URL. | One approved edition per deployment. No invitation email, account self-service, or hosted enrollment integrations. |
| Visitor perspective | Re-root at any approved person from a profile or the tree picker. Save a starting relative to an account for the tree and cousin views. | There is no family-specific account-to-person onboarding wizard. |
| Branches and charts | Expand, collapse, select a relative, re-root, show or hide proposed lines, zoom and fit. Try pedigree, fan, descendants, Big tree, Sky and Circle. | Charts use simplified layouts, simplified horizontal drag and no matching chart animations. The generation selector supports up to seven levels. |
| Connections | Show relationship roles, cite a link independently of person identity, and test named cousins by degree and removed status. Proposed parent links stay out of cousin calculations. Review both documented paths to a shared ancestor and represent separately sourced partnerships. | No dedicated cousin tree graphic or clan exports. |
| Person profile | First select a compact preview. Open the complete profile, move between sections, and follow linked records, photos, graves, events and places. | No full book-style profile reader with synchronized document callouts and pagination. |
| Time and Atlas | Read lifespans, filter dated events, select an Atlas place, compare proposed and recorded routes, and switch among a schematic map, an offline geographic world map and the Cities list. | The world view also supports basic zoom and pan. Historical and street-level layers and city-specific longform pages need added sources and implementation. |
| Archive and research | Search titles or references, filter source type, open a source and its annotations, open a linked relative, and save a return visit. | Scans can carry linked coordinate hotspots. PDFs download to the browser. External archive adapters and full research document indexing need additional work. |
| Whiteboard, stories and tour | Browse recent findings, unclear links, useful records, branch entries, questions, source notes, story cards and an ordered tour. | The tour supports reviewed private MP4 clips. It does not generate or author narration. |
| Intake and owner review | Send a correction with the exact context, reason and attachment. Test contributor and owner gates, inspect a file as owner, review, resolve and reopen. Inspect or back up the data. | The owner applies evidence by updating the private case separately. There are no notifications, external intake integrations, or attachment malware scanner. |
| Privacy and launch | Use a new private folder, build from that family only, test all roles and protected URLs, then review mobile. | HTTPS setup and remote deployment are host-specific. No real-family deployment is created by this repo. |

Use this checklist for an acceptance pass before claiming parity for a new family. For features under remaining differences, keep the current supported behavior visible and confirm the exact requirement before promising an equivalent.
