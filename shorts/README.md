# Illustrated shorts

**[Download the offline editor](studio.html)** using GitHub’s **Download raw file** button. Open the saved HTML file in a desktop browser and press **Play**. All five examples, 34 animated scene choices and the instrumental music are inside that file. No account, installation or internet connection is needed to edit a film.

![Five fictional examples, from a sunset crossing to a village timeline](gallery/styles.jpg)

## Watch and remix a style

Click a film title to watch or download a small MP4. In the editor, **Try a fictional example** loads its entire story. **Visual style** changes the lettering, decoration, transitions and musical pace while keeping your scenes. Choose **Drawing** to change what moves.

| Style | Watch | How to use it | Editable project |
| --- | --- | --- | --- |
| Journeys | [One last crossing · 18s](gallery/sea.mp4) | Follow a letter from a ship to a train. Reveal the postmark just as the traveler realizes the mistake. | [sea.json](examples/sea.json) |
| Paper trails | [Who was Ena? · 20s](gallery/ink.mp4) | Type a name into an index, open the book, then circle the word that establishes the relationship. | [ink.json](examples/ink.json) |
| Family tales | [The Sunday jar · 18s](gallery/warm.mp4) | Open the kitchen curtains and follow an object's story through bees, coins and musical notes. | [warm.json](examples/warm.json) |
| Landscapes | [The missing orchard · 18s](gallery/green.mp4) | Travel through layers of forest, find a carved year and compare it with a notebook. Leave the missing location open. | [green.json](examples/green.json) |
| Illustrated timeline | [The bell at North Pier · 18s](gallery/timeline.mp4) | Follow one object across generations. Four-digit headings animate year by year. Finish with a decorative constellation. | [timeline.json](examples/timeline.json) |

## Make your first film

1. Choose **New film** for a clean project, or try a fictional example. Save your edits before switching. For a real story, replace every fictional detail and credit before clearing the fictional example label.
2. Pick one question and the detail that answers it. Give each scene a heading, a short spoken caption and enough time to read it aloud. Select a thumbnail to preview that scene. **Play** starts there. Drag the time slider to check a cut.
3. Add a **Visible source label** like “Family recollection · 1982” or “Marriage register · page 8”. In **Source credit for the script**, include the archive or site, creator, photographer or transcriber when known, page or item number, and a link when available. Include both the story and picture sources.
4. Use **Record close-up** to type an exact line or add a redacted scan. A typed line is marked as a transcription. For a scan, click the small picture where the circle should land, then set **Zoom**. **Photograph** fills the frame. **Kitchen window** reveals the picture behind curtains. Check the beginning and end of the crop.
5. Choose **Save recording script** for a timed text file with full credits. To narrate, record the captions in order, leaving space for scene changes. Add one finished recording under **Voiceover** and credit it. The score gets quieter under narration. For a silent movie, remove any recording and turn off the score.
6. **Save project** downloads an editable JSON file. **Open project** restores it. **Export video** always records from the beginning. Keep the tab visible until **Download video** appears. Then click that link. Chrome on macOS was tested. Browsers can produce MP4 or WebM, and slower devices may drop frames. For a precise MP4 use the command below.

**Keep your project private.** The JSON contains full copies of imported pictures and audio, including parts outside the visible crop. Redact before importing. Keep projects and downloads outside the public repository. There is no automatic save or upload. Check consent, picture rights, names and captions before sharing. The movie shows the short source labels. Keep the full credits beside it.

## Ask an assistant to make one

> Read shorts/README.md. Make a 30-second illustrated portrait short from the evidence we reviewed. Choose one question, show the clue that changes the answer, and end with what remains unknown. Pick a style and tell me why. Show me the timed captions and source credits first. Keep the project in my private folder. Give me an editable project, a preview and an MP4. Do not upload anything.

For the assistant, start from a copy of the closest example outside this repository. If you cannot run commands, return the edited JSON as a file the user can open in the offline editor. Leave images and audio for local import. Do not ask the user to paste a private archive into chat.

- **Write to the evidence.** Use “The register lists…” for a document, “She remembered…” for testimony and “We still need…” for a missing link. A shared surname alone cannot establish a relationship. Label an illustrated journey, reconstruction or symbolic tree where a viewer could mistake it for a source.
- **Plan the motion.** For a 30-second paper trail, allow 5 seconds for the question, 5 for the search, 7 for the page, 7 for the relationship word and 6 for the conclusion. Use a diagram or a transcription when you lack a usable scan. Never invent a document or a likeness.
- **Use a relative’s original voice.** Follow [the interview guide](../ORAL-HISTORY.md). Import only the approved excerpt under Voiceover. Fit the scenes to the speaker’s pace and review the final captions and credits. Keep the master out of the project.
- **Match each cut to a sentence.** The caption is also the recording script. Listen for pronunciation, especially surnames, and check the caption with the sound off. The editor accepts a recording you supply. It does not synthesize a voice or contact a speech service.

## Exact MP4 export

Install Node.js 20 or newer and FFmpeg with the libx264 encoder. On Linux, install a serif and a sans-serif system font. From the repository root, run the following commands. Use a new directory under an existing private folder for the output.

```sh
cd shorts
npm ci
npm test
npm run render -- examples/ink.json ../../ferry-film
```

For your own project, replace the two paths. For example, on macOS or Linux use `npm run render -- "$HOME/Downloads/film.short.json" "$HOME/my-first-short"`. The renderer creates **film.mp4** (1080 × 1350, 24 fps, H.264), **storyboard.jpg**, **captions.srt** and **script-and-credits.txt**. The video has visible captions. Turn off player subtitles if you see them twice. The gallery uses smaller 576 × 720 copies.

The renderer refuses existing destinations or folders inside this repository. If an audio format fails, try a PCM WAV recording. If narration runs long, lengthen the scenes or shorten the recording. Different system fonts can change the way captions wrap.

## Edit the format or add a drawing

- [The examples](examples/) show each required field. Use version 1, a style key and 1–32 scenes. Each scene can last 1–30 seconds in quarter-second steps, up to 180 seconds total. Keep the saved project below 48 MB including embedded media.
- [Project settings](src/project.js) lists every drawing key and text limit. The `detail` field holds the transcribed line, search term, headline, date, postmark, book title or inscription. The optional display text in `stamp` sets the search stamp or calendar month. Keep unused text fields as empty strings. A picture's `x` and `y` range from 0 to 1 starting at the top left. Zoom ranges from 1 to 6.
- [The renderer](src/draw.js) draws every frame on a 720 × 900 design grid. Use `t` for continuous motion, `s` for seconds since the cut and `u` for progress from 0 to 1 in this scene. Register the drawing in `art` and route its key in `scene()`. The editor and CLI share the same drawing code.
- Edit the [editor layout](src/editor.html) or [controls](src/editor.js), then run `npm run build` and `npm test` inside this folder. Commit the rebuilt `studio.html`. Run `npm run gallery` only to regenerate the public previews after reviewing the fictional examples. Keep personal projects out of the examples and gallery.

## Credits

The illustrated timeline took visual inspiration from [Allie’s Roots promo](https://x.com/designwithallie/status/2137230024948301959), especially the large dates and branching constellation. Find Your Roots draws its own scenes and synthesizes the instrumental score locally. No footage or audio from that reference is included.

The ferry book excerpt comes from the kit’s [fictional Rowan archive](../website/sample/rowan.json), High Fen Archive, leaf 3. The other four stories and sources are invented for practice. The optional command-line renderer uses [@napi-rs/canvas](https://github.com/Brooooooklyn/canvas) and [FFmpeg](https://ffmpeg.org/).
