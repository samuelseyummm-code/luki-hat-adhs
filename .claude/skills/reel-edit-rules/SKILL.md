---
name: reel-edit-rules
description: The editing rules for short talking-head reels (Instagram Reels, TikTok, Shorts) and a review pass that checks any finished or draft edit against them beat by beat, whatever app made it. Use when editing or planning a reel, adding captions, graphics or text, or for "review my edit", "check this reel", "what should I cut", "why does this feel busy", "is this edit good".
---

# Reel edit rules

Short reels lose people when the screen asks too much of them. An AI editor's instinct is the opposite: pack in as
much information and value as it can. On screen that isn't value, it's noise. These rules come from reviewing
hundreds of edits; apply them when you edit, and run the review pass on every draft before it's posted.

## The rules

1. **One place to look.** Every moment has one focus: the thing being said right now. Remove what isn't needed;
   dim or blur the rest. If the viewer has to choose where to look, the beat failed.
2. **Budget information per second.** One idea every 3 to 5 seconds. At most 8 words in a line of on-screen text,
   and up long enough to read twice. When a visual is more complex, it holds longer, and complex is rare.
3. **Cut what an AI editor keeps adding:** a label naming what the picture already shows; a sentence where a
   picture belongs; a second line where one says it; a third or fourth item where two carry it; grey secondary
   text; a caption under a word the screen already shows big.
4. **The face is the frame.** The speaker fills the frame most of the time; graphics are small cards on the chest.
   Never cover the face with text, a hook or a graphic. Go full screen only for something that must be read.
5. **Every change lands on its word.** A graphic, a zoom or a cut arrives on the word it shows, not before or after.
   On a cut, everything changes together: the framing, the old graphic out, the new one in.
6. **Move like a camera operator.** A slow push in (about 1 % a second), a small zoom on an ease. Cuts jump in time,
   not in size. No spinning, sliding or bouncing for its own sake.
7. **Real proof, not a designed copy.** Show the real app, the real article, the real result. A recreation reads
   as fake.
8. **One font, one accent colour, few highlights.** One heavy font for every word you add; one accent colour for the
   whole video; at most about 6 highlighted words per video, never two close together.
9. **Captions: 1 to 3 words, heavy, just under the chin**, out of the face, the key term a little bigger.
10. **Sound with every visible change, never loud.** A soft cue on each graphic and cut; music under the voice,
    never over it.
11. **Plain and non-technical.** No terminal windows, no dense screenshots without a spotlight, no jargon on screen
    the video doesn't explain. No gimmicks: no fake urgency, no clickbait words, no emoji pile-ups.
12. **The hook is the opening picture, not just words.** The first second shows the result or the problem big, and
    the text hook is 4 to 6 words that say what the person is saying.

## The review pass ("review my edit")

1. **Frames.** Take 2 frames a second and lay them out 10 to a sheet (each sheet = 5 seconds):
   `ffmpeg -i edit.mp4 -vf "fps=2,scale=270:-2,tile=5x2" review/sheet-%02d.png`
   Read every sheet. Look at a full-size frame (`ffmpeg -ss <s> -i edit.mp4 -frames:v 1 f.png`) wherever something
   small matters: a caption, a screen, a face near the edge.
2. **Words.** Get what is said and when: the user's script, the captions file, or a transcript if a transcription
   tool is available. Without timing, judge rule 5 only where the frames make it obvious.
3. **Check every 5-second sheet** against these failures, the ones that cost the most re-edits:
   - **Two places to look** (rule 1): two things competing, or text and a graphic both asking to be read.
   - **Off its word** (rule 5): a change early, late, or with no word behind it.
   - **No time to take it in, or a dead wait** (rule 2): text gone before it can be read twice, or nothing changing
     for 6 seconds while it should.
   - **Bloat** (rule 3): anything from that list.
   - **The face covered or cut off** (rule 4).
   - **The picture doesn't make the point**: you could mute it and not know what this beat is about.
   - **Off-style** (rules 8-9, 11): a second font, a second colour, too many highlights, a technical screen.
   - **A defect**: a jump in the footage, a frozen frame, a black flash, a word cut in half.
4. **Report** one line per problem: the time, what's wrong, the rule, and the smallest fix ("0:12-0:15: label
   'Email assistant' under the inbox screenshot, rule 3: cut it"). Fixes first, then what works, in one line. Prefer
   cutting over adding. If the user edits with you, make the fixes and run the pass again.
