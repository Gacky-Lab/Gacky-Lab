# From a Suno song to a Hatsune Miku V6 dance video

**Kimi ga Utsutteru (君がうつってる) · Gacky feat. Hatsune Miku**

Gacky-Lab production report · 14 December 2026 · [日本語](README.md) · [Watch the music video](https://youtu.be/h4TrPnIPL4k) · [20-second comparison](https://raw.githubusercontent.com/Gacky-Lab/Gacky-Lab/main/docs/music-videos/suno-miku/measurement-comparison.mp4)

The chorus rises in pitch partway through a vowel. Starting on the higher note gets the destination right but loses the gesture. We transcribed the Suno vocal into an editable score, then used VOCALOID7 to have Hatsune Miku V6 sing the melody. **How much closer did the beginning of each note come to the reference after we edited the pitch contours?**

[![Pitch at the attack moved closer to the reference by more than 20 cents for 63 of 73 measurable edited notes.](comparison.png)](https://raw.githubusercontent.com/Gacky-Lab/Gacky-Lab/main/docs/music-videos/suno-miku/measurement-comparison.mp4)

[Watch the silent data comparison (MP4, 20 seconds)](https://raw.githubusercontent.com/Gacky-Lab/Gacky-Lab/main/docs/music-videos/suno-miku/measurement-comparison.mp4) · [Download the data](pitch-errors.csv) · [Recalculate the table](recount.py)

## GPT-6.3 Astra, Codex and VOCALOID7

We generated the song in Suno on 12 December, produced vocal revision 5 and video revision 8 on 13 December, and recalculated the comparisons on 14 December. All dates use Japan Standard Time.

![The Suno vocal guides transcription. An editable score drives Miku. Listening and pitch measurements guide further edits. The new vocal joins the original backing stem in the final mix.](signal-flow.svg)

| Stage | What we did |
|---|---|
| Stem separation | We used the separated Suno vocal as a reference and kept the backing stem for the mix. We left the original vocal track out of the new vocal mix. Some vocal residue may remain in the accompaniment. |
| Transcription and lyric alignment | We matched Japanese readings to Suno word timestamps and used signal processing to examine the fundamental and harmonics. We edited the pitches, within-note movement, syllable boundaries and rests for 648 lead notes. We saved an editable MIDI file and a VOCALOID project (VPRX). |
| Vocal synthesis | We rendered the lead parts with Hatsune Miku V6 ORIGINAL and SOFT in VOCALOID7 Editor 7.0.1.1. We kept the harmonies and interlude voices from revision 4 and refined breath, vowel tone and ambience outside the editor. |
| Review | We matched excerpts and playback levels across the reference and both revisions. When the pitch tracker appeared to follow a harmonic or another singer, we checked the repeated choruses and listened in the full mix. |
| Picture and sound | We timed the facial performance, mouth movements, choreography and cuts against the same song start. The WAV used for the video and the distribution master had identical SHA-256 hashes. |

**What we can attribute to the model.** The production notes identify Codex. The same project thread showed `gpt-6.3-astra` when we prepared this report. The production files document separate routines for pitch analysis, lyric alignment, score editing and measurement. We could not verify the model used for each earlier step, whether Persistent mode was active, or whether Astra transcribed the audio directly. Full phoneme-level forced alignment remains unverified. Our [current production guide](../WORKFLOW.md) also covers steps we ask future projects to document.

## Three moments in the finished video

| Playback | What to listen and watch for |
|---|---|
| [0:28 · Before the smile](https://youtu.be/h4TrPnIPL4k?t=28) | We shortened the preceding note to leave a gap of about 0.17 seconds. Listen to the next phrase land and watch the expression in the following close-up. |
| [0:50 · The chorus](https://youtu.be/h4TrPnIPL4k?t=50) | The pitch shifts within a sustained vowel. In the close-up around one minute, one eye starts smiling before the other. |
| [2:35 · Phrase endings](https://youtu.be/h4TrPnIPL4k?t=155) | We lengthened one ending by about 0.12 seconds and kept the next phrase short. |

The music video carries the final mix. The short comparison visualizes measurements without audio. This report does not distribute the reference or earlier vocal recordings.

## What changed between revisions 4 and 5

We edited the internal pitch contours of 74 of the 648 lead notes. Of the 73 edited notes with measurable attacks, **63 moved closer to the reference by more than 20 cents and six moved farther away by more than 20 cents**. Four changed by 20 cents or less. One attack lacked sufficient data. A semitone is 100 cents.

| Notes | Phase | Paired | Closer | Within ±20 | Farther | Missing | Median error V4 → V5 (cents) |
|---|---|---:|---:|---:|---:|---:|---:|
| 74 edited | Attack | 73 | 63 | 4 | 6 | 1 | 165.2 → 27.5 |
| 74 edited | Sustain | 73 | 20 | 50 | 3 | 1 | 11.2 → 4.7 |
| 74 edited | Release | 56 | 2 | 52 | 2 | 18 | 57.5 → 55.35 |
| All 648 | Attack | 607 | 66 | 532 | 9 | 41 | 13.5 → 12.1 |
| All 648 | Sustain | 627 | 21 | 603 | 3 | 21 | 3.7 → 3.4 |
| All 648 | Release | 376 | 4 | 366 | 6 | 272 | 43.45 → 47.5 |

The full set includes the 74 edited notes, many of which started with large deviations. Across the song, the median attack error fell by **1.4 cents**. Median release error increased among measurable notes, and 272 releases lacked sufficient data. The next listening pass should focus on transitions into consonants and places where the tracker may have followed another voice.

### Measurement details

- **Pitch.** We aligned 228.8 seconds of audio on a 5 ms grid (45,760 timestamps). We used Praat autocorrelation over 142–985 Hz. Within the overlap of the two score intervals, the attack covers the shorter of 70 ms and 28% of the interval. The release covers the shorter of 55 ms and 19%. The sustain covers the remainder. Each phase needs at least three timestamps where all three signals are voiced.
- For each revision we took the median of `1200 × log2(synthesized F0 / reference F0)` over the paired timestamps, then took its absolute value. F0 is the fundamental frequency. The rightmost column reports the median of those note-level errors across the available pairs. [Additional measurement settings in Japanese](../CASES.md)
- **Onset timing.** Mean absolute timing deviation estimated around 648 starts went from 6.34 to 6.38 ms. Breath and frication can move the detected boundary. The pitch result gives us no evidence of more precise timing.
- **Video.** The 228.8-second video contains 6,864 frames at 30 fps. Estimated lag between the master and decoded video audio was zero samples at eight checkpoints. Facial synchronization and choreography require separate visual review.

## Recalculate the six rows

Save [pitch-errors.csv](pitch-errors.csv) and [recount.py](recount.py) in the same directory. Run this command there using Python 3 and its standard library.

```bash
python recount.py
```

1. The CSV has 648 rows for each `section` (attack, sustain, release), or 1,944 rows in total. A `contour_changed` flag of 1 marks edited contours. We sorted each section independently. The two values on each row cover the same note and phase.
2. The columns `v4_abs_cents` and `v5_abs_cents` hold the absolute errors defined above. Two blanks indicate missing data. Subtract V5 from V4. Values above 20 mean closer, values below −20 mean farther, and the middle group includes both endpoints. The script checks the CSV checksum and counts, then reports the six rows.
3. The public data supports reaggregation of the measured pitch errors. Extracting pitch from the audio, linking notes across phases and repeating the timing or sync tests require other production files. We omit source audio, lyrics, scores and character assets.

[Production guide in Japanese](../README.md) · [Gacky-Lab](../../../README.md)
