# One Branch: a square family mini-documentary

Use this preset for an evidence-led 20-second film: start wide on a pale tree, trace one dark branch, pause on three dated discoveries with real record crops, sweep yellow across the line being read, then pull back. The tree around the chosen branch is schematic, not an export of a family database.

Ask your assistant:

> Use the One Branch preset. Pick three already-verified moments on one family branch. Put one plain first-person sentence on each beat and show me the script, the exact record crops and their credit lines before using my material. Render a silent preview first. When I give you my recording, line up each yellow sweep with the phrase it supports and export locally. Do not publish.

## Run the preset

Use Node 20+ and FFmpeg. From the repository root:

```sh
npm ci --prefix documentary/studio
node documentary/branch-film/render.cjs documentary/branch-film/sample.json /tmp/branch-demo.mp4
```

This exports a 1080×1080, 24 fps H.264 MP4 and matching SRT timing guide. The demo is silent and explicitly fictional. Choose a fresh output name each run.

## Make your own

1. Copy `sample.json` into a **private folder outside this repo**, name it `story.json`, and make three short beats. Keep the whole script around 35–45 words. Narrate like you’re telling a friend what surprised you.
2. Set `fictional: false`. Each beat needs `approved: true` (only after approval), `record` (a relative path to the approved local image crop), `credit` (what should appear on screen), and `source` (collection, exact locator, and contributor if known). Use only verified relationships. The opener can also show a local `rootPortrait` when `rootPortraitApproved: true`. The renderer checks that these fields are present; it cannot verify approval or genealogy.
3. In each beat, `at` is the time in seconds when the camera starts moving to that stop. `highlightAt` is when the important phrase is spoken. Set `highlight` to `[left,top,width,height]` as fractions of the actual crop, measured from its upper-left corner. The last four seconds are reserved for the pullback.
4. Render silently and check the dates, credits and highlighted lines. Record your voice in one take using the timing guide; adjust the beat times to fit the take. The optional third argument is an audio path **relative to the story folder**, not the current terminal directory.

```sh
node documentary/branch-film/render.cjs /path/to/private/story.json /path/to/private/preview.mp4
node documentary/branch-film/render.cjs /path/to/private/story.json /path/to/private/final.mp4 narration.m4a
```

It uses only the audio you give it. The track starts at zero; shorter takes end in silence and long takes stop at the film length. It does not generate music or send files anywhere. Keep your recording, source crops, JSON, SRT, and output private until separately approved for sharing.
