# Case data model

Start from a new JSON object. The fictional [Vale case](sample/vale.json) is the complete example. The [Rowan case](sample/rowan.json) shows how an early investigation can work with sparse data. Add reviewed evidence to the private case file and retain stable IDs across exports.

| Field | What it contains |
| --- | --- |
| `title`, `edition`, `fictional` | Display title, audience-facing edition label, and a boolean marking invented demo content. Use `false` for real research. |
| `root` | ID of the initial tree person. |
| `people[]` | `id`, `name`, nullable `birth` and `death` integer years, `birthplace`, short attributed `summary`, optional `aliases` and optional `place` ID. Every person in a real export must have `approved: true` and `deceased: true`. |
| `relations[]` | `parent`, `child`, `certainty`, `source` and `note`. Use `documented` or `proposed`. The optional role is parent, biological, adoptive, step, or guardian. Display the role and keep biological and unspecified parent links separate from other roles when calculating cousins. Put more complex roles and competing explanations in notes where relevant. Proposed edges stay out of the ancestor fan and cousin calculations. |
| `partnerships[]` (optional) | Two `people` IDs, a displayed `role`, `certainty`, `source` and `note`. Partners appear in Family; they do not add parent links. |
| `sources[]` | `id`, `kind` such as Document, Photo or Gravestone, `title`, `date` display string, `credit`, `locator`, `excerpt` and `people` IDs. An optional `image` can contain a reviewed JPEG, PNG or WebP as a base64 data URI. Add its accessible `alt` text. For protected server media, use `asset` and `assetType` (image or document). Optional `marks` contains objects with a `label`, `text`, and related `people` IDs. For interactive scan pins, add both `x` and `y` as percentages from 0 to 100. |
| `stories[]` | `id`, `title`, `year`, narrative `text`, linked `people` and `sources` IDs. Attribute memories within the text. |
| `events[]` | `title`, `year`, `people` IDs, optional `place` and optional `source` IDs. |
| `places[]` | `id`, `name`, `text`, and `x` and `y` from 0 to 100 on a schematic map. These are display positions. For the world view, add `latitude` and `longitude` in decimal degrees to each approved place. |
| `routes[]` | `id`, `title`, `year`, `fromId` and `toId` place IDs, `people`, `source` and `certainty`. |
| `tour[]` (optional) | Ordered stops with `title`, `text`, `people` and `sources`. A stop can reference a private MP4 ID as `media`. If the tour is omitted, the site uses reviewed story cards. |
| `questions[]` | `id`, `title`, `text` explaining the next test, `people` and `sources`. |

IDs use lowercase ASCII letters, digits and hyphens. Supply empty arrays for sections without content. The builder checks IDs, linked references, years, approved deceased-person flags, relationship cycles and the accepted embedded image formats. These checks do not establish that material is accurate, that a flag reflects real permission, or that a media file is safe to distribute. Review the sources and each exported item with the family owner.

Save rendered artifacts to the private case folder. Include only the synthetic previews and samples if you are contributing to this public repository.

### Source links

For each source, include `url` for the stable original and `collectionUrl` for browsing nearby pages whenever available. Use reviewed HTTP or HTTPS links only. Keep the provider, contributor and exact page or image locator even with a link. Leave missing links blank or null. Check both the record card and the full item, and cite the source ID for every related claim. The website opens external archives only when the reader follows a link.
