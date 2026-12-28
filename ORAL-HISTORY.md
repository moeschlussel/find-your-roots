# One conversation, many family stories

Let the relative talk. The interviewer can make one recording and enjoy the conversation. The assistant does the work of finding stories afterward. Preserve the complete interview privately, keep relationship research in the case notes, and save the best stories as separate excerpts in the speaker's own voice.

## Before the visit

Read the approved family notes first. Identify which people the speaker knew, what is disputed and what only they might remember. Leave out excluded people and topics, including photos and indirect prompts. Give the interviewer a short opening and a longer, prioritized question list they can glance at. Fill in real names only in their private copy.

Ask everyone present before recording. A natural opening is “Can I record this so I can listen back and get the details right? I’ll keep it private. I’ll check with you before sharing any part.” Ask separately about transcription, keeping excerpts, who may hear them and how the speaker wants to be credited. Respect a pause, a refusal or an off-the-record request. If someone declines, use approved notes only.

A phone voice recorder is enough. Choose a quiet spot, put the recorder close to the speaker and play back a short test. Start one continuous recording with permission. If another person joins, pause and check with them. The assistant should only claim to be recording when its recording tool is actually running. If it cannot record, guide the interviewer through using their own recorder. Never ask them to start a new file for every subject.

## A question bank for a grandparent

Ask one at a time. Start with the first few that fit. Follow a good story to the end before asking how everyone is related. When a speaker says “she” or “my cousin,” wait for a natural opening to clarify. If the family is on a live call, give the interviewer short follow-ups as needed.

### Start with a scene

1. When you picture the house you grew up in, what can you see from the front door?
2. Who was usually there when you came home?
3. What did people call each other at home? Was it different at school or work?
4. If you could take me back to one family meal, who would be sitting beside you?
5. Looking at this photo, who do you recognize first? What happened that day?

### Work out who is who

6. Which cousins did you spend the most time with? Where did they live?
7. How were your parents and their parents related?
8. Was there anyone you called a cousin, aunt or uncle who was a close family friend?
9. Who shared a name or nickname? How did you tell them apart?
10. Which family members lived together, and who lived nearby?
11. Did someone change a name or spelling when they moved? Which document might show that?
12. Which of these things did you see yourself, and who told you the others?

### Invite a story in their voice

13. What’s a time you and that cousin got into trouble together?
14. Can you take me through a day at the shop, school or farm from the moment you arrived?
15. What’s something they always said? Can you say it the way you remember it?
16. What happened just before that? Who else was there? What happened next?
17. Is there a small act of kindness you still think about?
18. What would surprise someone who only knew them from a photograph?
19. Which journey, move or reunion sticks with you? What do you remember bringing along?
20. What’s one story you’d like the next generation to hear in your own words?

### Close gently

21. Who might remember this differently or have a photograph, letter or family book?
22. Did I mix anybody up? Is there a detail you’d like to correct?
23. Is there anything you’d like kept out of the family version or deleted?
24. May I come back with a few short excerpts so you can choose which ones the family hears?

## Afterward, the assistant sorts the recording

1. **Keep the master.** Put the unchanged, permitted recording in an approved private case outside the project and website. Log its interview ID, speaker aliases, interviewer, date, language, consent, exclusions and source filename. Keep a separate working copy. Respect deletion requests and retention limits. Keep the master, full transcript and index out of Git, site exports and worker briefs.
2. **Listen and index.** Use available approved local audio tools or a time-coded transcript. Ask before sending audio to any external service. Mark the start and end of each topic against the original recording, speaker changes, pauses, uncertain words and later corrections. With long recordings, work in sections and reconcile overlaps on the original clock. If only text is available, return candidate passages and request the original or timestamps. Never invent times, voices or completed cuts.
3. **Separate purpose from subject.** A relative listing ten cousins gives valuable evidence. Write names, relationships, alternate spellings, uncertainty and timestamps in the private research log. A relative describing one afternoon with a cousin gives a possible story. Save that passage in their voice and link it to the people the story is about. A story can also contain research clues. Extract the clues separately without losing the story.
4. **Choose clean boundaries.** Listen just before and after each candidate. Start with the first sentence that makes sense and end after the thought, including laughter or a natural pause. Exclude tree-building discussions, repeated prompts, interruptions and private details. A short question can stay when essential to understanding and permitted. Prefer a written title to a long setup. If a private detail interrupts the story, use two clearly labeled parts or keep it on hold. Never splice speakers together, erase a qualification or change the meaning.
5. **Preserve the voice.** Make a separate audio file for each chosen passage. Keep the actual words, dialect, pace and emotion. No voice cloning, synthetic recreation, replacement narration or automatic cleanup. Put any translation alongside the original. Keep the speaker distinct from the people being described. A story about two people can have two profile links to the same clip.
6. **Review the whole conversation before use.** Check later corrections against early excerpts. If the speaker corrects a name later, retain both time references and hold the disputed attribution for review. When an identity is uncertain, ask one short question. Preserve a family recollection as such even when the relationship itself is documented.
7. **Listen back.** Check every draft end to end against the master, especially the first and last seconds. Check for other voices, private names, misleading edits and incorrect speakers. Return one short list for the family to review after the interview. Offer to keep a story private, approve a specific audience, recut it or leave it out. Do not treat permission to record as permission to share.

### Example of a single fictional interview

| Time | What the speaker says | What the assistant keeps |
| --- | --- | --- |
| 00:00–06:14 | Which cousins belong to which side | Private tree notes with timestamps |
| 06:14–07:25 | How Ada hid the birthday cake in the mill | A 71-second voice draft linked to Ada and the storyteller |
| 07:25–09:05 | The interviewer checks names and asks about a living person | Private notes or hold according to permission |
| 09:05–10:20 | The day the ferry got stuck in the ice | A separate 75-second voice draft linked to the people in that story |

The original recording remains intact. The family version contains only approved stories. An interview with no suitable stories can still produce excellent research notes.

## Private clipping tool for the assistant

Use [the local cutter](tools/story_clips.py) with Python 3.10+ and FFmpeg when available. The assistant selects passages by listening or reviewing a timed transcript. The cutter applies those selections. It does not recognize speech, infer permission or publish anything. If FFmpeg is unavailable, keep the reviewed cut list for later and explain what remains. Do not make the family edit the audio.

Use the actual private recording path. Run the first command to get the source fingerprint. Use it in a private log modeled on the example. All times are seconds from the beginning of the same file. Decimal seconds are allowed. A recording can have gaps in the log. Only explicitly selected story ranges are exported.

```sh
python3 tools/story_clips.py ../private-family/interviews/i01.m4a
python3 tools/story_clips.py ../private-family/interviews/i01.m4a ../private-family/interviews/i01.json ../private-family/interviews/i01-review
```

```json
{
  "interview": "i01",
  "sha256": "replace with the fingerprint of the approved original",
  "private_edit_allowed": false,
  "segments": [
    {"kind": "research", "start": 0, "end": 374},
    {"kind": "story", "id": "cake", "start": 374, "end": 445, "speaker": "s1", "people": ["ada", "nora"], "cut": true},
    {"kind": "hold", "start": 445, "end": 545},
    {"kind": "story", "id": "ferry", "start": 545, "end": 620, "speaker": "s1", "people": ["elin"], "cut": true}
  ]
}
```

Set the private editing flag only after checking permission. Use a new folder for each revision. Keep the WAV drafts and their private `clips.json` index with the case. The index links each clip to its fingerprint, recording, speaker, subjects and exact interval. Use [the private case template](templates/CASE.md) for titles, credits, audience, corrections and review decisions. If the owner changes an interval, check the new cut again.

## Use the existing family archive

Keep the [existing website starter](website/README.md), [layouts](website/GALLERY.md) and [data model](website/DATA.md). Make a separate private preview from reviewed material. Reuse the profile, story, source and tour features. Never add an interview inbox or redesign the family website for this workflow.

A permitted story can appear as a short attributed memory linked to its subjects and source. Credit the speaker as requested, interviewer, date and permitted excerpt. Leave private paths, raw interview IDs, full transcripts, unrelated family facts and unapproved names out of the shared edition. Include only approved deceased profiles. Keep the WAV separately with the family, even if no film is made.

For an approved voice story on the hosted site, use just the selected excerpt in a [short film](shorts/README.md) with a permitted photograph or scene and accurate captions. Test the resulting MP4 in the [existing private tour](website/hosted/README.md) before proposing an update. The offline website can show the attributed story text. It has no built-in WAV player. Never embed the master, even if the player would play only a few seconds. Get separate approval for the audience and any live update.
