# Make a family documentary

Turn checked family research into a narrated film. It shows the real records, highlights the line being read, and says out loud when something is not proven.

[Watch the sample film](gallery/sample-film.mp4) · [Read the full guide](GUIDE.md) · [Every scene setting](SCENES.md)

![Stills from the fictional sample film](gallery/sample-stills.jpg)

Everything runs on your own computer. The voice, music, maps and drawing tools are free. The sample family, places and records are invented.

For a 20-second square film that follows one branch and reveals three records, use the [One Branch preset](branch-film/README.md).

## Ask your assistant to make one

You need an assistant that can read files and run commands on your computer. Give it this repository and say:

> Read documentary/GUIDE.md. Make a documentary about my family, 10 to 20 minutes long, from the evidence we have checked. Pick the best stories. Use only what the records say, and if something is not proven, say so. Show the real documents and highlight the line you are talking about. Use my family's pictures, and old free-to-use pictures of the towns, streets and ships, each with a caption. Do not make fake pictures of my family. Add subtitles and music. Show me the script and a voice sample before you make the whole film.

Expect to approve two things before the long build: the script, then how the voice says the names.

## Make the sample yourself

You need [Python 3.10 to 3.13](https://www.python.org/downloads/), [Node.js 20 or newer](https://nodejs.org/) and [FFmpeg](https://ffmpeg.org/download.html). These steps were tested on a Mac. Start in the repository folder.

1. Install the tools once.

   ```sh
   python3 -m venv documentary/studio/.venv
   source documentary/studio/.venv/bin/activate
   pip install -r documentary/studio/requirements.txt
   npm install --prefix documentary/studio
   ```

   On Windows, use `documentary\studio\.venv\Scripts\activate` for the second line.

2. Download the voice once. It is about 350 MB.

   ```sh
   python documentary/studio/film.py setup
   ```

3. Make the film.

   ```sh
   python documentary/studio/film.py voice documentary/sample
   python documentary/studio/film.py check documentary/sample
   python documentary/studio/film.py stills documentary/sample
   python documentary/studio/film.py build documentary/sample
   ```

The finished film, a smaller phone copy and a subtitles file are in `documentary/sample/build`.

**No voice?** Skip step 2 and add `--silent` to the `voice` command. You get the same film with subtitles and music.

## Make your own

Copy the `sample` folder to a **private folder outside this repository**. Then change three files:

| File | What it holds |
| --- | --- |
| `film.txt` | The words, one subtitle per line, sorted into chapters and scenes |
| `film.json` | The pictures, credits, and what each scene shows |
| `names.json` | Exactly how the voice should say each name |

Run the same commands with the path to your folder. When you change a few words, only those lines are spoken again.

## Privacy

The film tools use the internet only when you install them and download the voice. Your assistant is separate. Anything you show it may go to the company that runs it. A finished film can name living people, so ask them before you share it. Never put your film, records or scans in this public repository.
