# Scene settings

Look at [the sample's film.json](sample/film.json) beside this page. It uses every scene type except `words`.

## film.txt

```text
# The mill                    a new chapter, with its title on screen
= household                   what to show, named in film.json
In 1880, Elin was eight.      one spoken line and one subtitle

A blank line is a breath.
~ 2.5                         this many seconds of quiet
```

The first chapter's title is not shown, so the film can open on a story.

## film.json

- `voice`: a [Kokoro voice name](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md) and a speed. 0.95 is calm.
- `quiet`: scenes where the music stops. Use it once, for the heaviest moment.
- `images`: each picture's file and credit. The check fails if a credit is missing.
- `credits`: the pages shown at the end.

Any scene can have a `caption`, an amber `note` such as “Family story” or “Likely, not proven”, extra `words`, and `dim` to darken it.

| Type | Shows | Main settings |
| --- | --- | --- |
| `picture` | A slow drift over a photograph | `from` and `to`: centre x, centre y and width, as fractions from 0 to 1 |
| `document` | A camera moving over a record | `camera`: a list of time, centre x, centre y and width, in picture pixels. `highlight` |
| `framed` | A cut-out of a record or a small photo | `crop` in picture pixels, `place` on the 1920 by 1080 screen, `highlight` |
| `card` | Words copied from a record you may not show | `title`, `rows` with `label`, `words` and `highlight`, `foot` |
| `map` | Places and routes | `camera`: time, longitude, latitude and width in degrees. `places`, `routes` |
| `tree` | People joined by lines | `people` with `place`, and `links`. Set `unproven` for a dotted line |
| `words` | Only words on a dark screen | `words` |

## Times

Times follow the voice, so they stay right when you change the script.

| Write | Means |
| --- | --- |
| `"start"` or `"end-0.5"` | When the scene starts, or half a second before it ends |
| `"2"` | When the scene's second line starts |
| `"2@0.5"` | Halfway through the second line |
| `"1@1+0.3"` | 0.3 seconds after the first line ends |

## Highlights

A highlight is `{ "box": [x, y, width, height], "at": "1@0.4" }` in picture pixels. To find the numbers, print a ruler over the picture:

```sh
python documentary/studio/film.py ruler PROJECT household
python documentary/studio/film.py ruler PROJECT household 100 350 800 200
```

The second command zooms in on one area. Ruler pictures are saved in the project's `build` folder.

## names.json

```json
{ "Elin|Elin's old spelling": { "sounds": "ˈiːlɪn", "note": "EE-lin", "from": "her granddaughter" } }
```

`sounds` uses phonetic letters. Separate spellings that sound the same with `|`. Write down who told you, so you can tell a family answer from a guess.
