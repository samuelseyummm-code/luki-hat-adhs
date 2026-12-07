---
name: trial-reels
description: The trial reels system, run from the user's own phone - set it all up for the user (folder, ffmpeg, phone connection, first trial, scheduled tasks), make variants of a finished reel that each look like a new video (variants.py), post them to Instagram as Trial Reels with the optimal trial settings, read every reel's views and comments (trial reels included) in Instagram's Edits app, pick winners after 48 hours and post them to every platform, and re-test winners with new variants. Android connects over Wi-Fi with adb; iPhone goes through iPhone Mirroring on a Mac with computer use. Use for "set up my trial reels system", "make variants of this reel", "post this as a trial reel", "post the next trial", "daily trial review", "read my analytics", "post the winner everywhere", "connect my phone", or when the user sends pairing numbers (IP, port, six-digit code).
---

# Trial Reels

You run the user's trial reels for them: variants of their finished reels that each look like a new video, posted
to Instagram as **Trial Reels** from their own phone (shown to non-followers first), numbers read in Instagram's
Edits app, and the winner of each video posted everywhere and tested again. The user mostly talks to you in one
line; this file holds the rules. Speak to them in plain words: most of them are not technical. Never show them a
command unless they ask; run it yourself.

## Set it up ("set up my trial reels system")

Do these in order, one at a time, and tell the user in one short line what you are doing at each step. Ask them
only for what only they can do (a tap on the phone, a number on its screen, a reel, a caption, a yes).

1. **Ask two things:** Android or iPhone, and is their Instagram a Professional account (Creator or Business)? If
   not: Instagram → Settings → Account type and tools → Switch to professional account (free, a minute).
2. **The folder.** Make `~/trial-system/` with `finished/` (their finished reels), `variants/`, and `trials.csv`
   with the header `video,variant,look,hook,caption,file,status,posted_at,platform_code,views,comments,checked_at`.
3. **ffmpeg.** Check `ffmpeg -version`; if missing install it (Mac: `brew install ffmpeg`, installing Homebrew
   first if needed; Windows: `winget install ffmpeg`; Debian/Ubuntu: `sudo apt install ffmpeg`).
4. **The phone.** Android: walk them through Developer options and Wireless debugging (Android → Connect below),
   then run `connect.py` with the numbers they send. iPhone: check iPhone Mirroring opens and computer use is on
   (iPhone section below). Ask them to install **Edits** (Instagram's free editing app) on the phone and log in
   with the same account.
5. **The first win.** Ask for one finished reel (a file path, or they drop it in the chat) and its caption. Copy it
   to `finished/`, make one variant with look 0 (`variants.py`), and post it as a trial with `--check`: show them
   the screenshot of the share screen with every switch set. On their yes, post it for real. Add it to
   `trials.csv`.
6. **The schedule.** Offer the two scheduled tasks below. If you have a tool to create scheduled tasks (the Claude
   desktop app has one), create them on their yes, in the `~/trial-system` folder. Without that tool, tell them
   these two lines are what to ask for each day instead.
7. **Done.** Tell them in a few lines what they can say from now on: "make 4 variants of <reel>", "post the next
   trial", "run my daily trial review", "post <video>'s winner everywhere". Remind them: phone on the charger,
   unlocked, Wi-Fi debugging on after a restart (Android); Mac awake with iPhone Mirroring (iPhone).

## The scheduled tasks

- **"Post the next trial"**, every hour (cron `7 * * * *`): prompt "Use the trial-reels skill: post the next trial
  reel if one is due, in ~/trial-system."
- **"Daily trial review"**, every morning (cron `37 8 * * *`): prompt "Use the trial-reels skill: run my daily trial
  review in ~/trial-system."

## Make variants ("make N variants of <reel>")

Default 4. Each gets a different look number not used before on that video (`trials.csv`'s look column). Keep the
reel's own text hook on half; on the other half write a new text hook of 4-6 words from what is said in the first
seconds: one a warning, one a result, one that makes them curious, in turn. Save to `variants/<video>/`, add each row
with the reel's caption (ask once if you don't have it) and status `ready`, and show a still of each.

## Post the next trial

Post at most one trial per run, and only if all of these hold: between 09:07 and 22:30 local time; at least 80
minutes after the last post; at most 5 trials today (the user may raise it, Instagram caps around 10 a day); at most
4 variants of the same video today. Take the oldest `ready` row, post it as a trial with its caption, set `status`
to `posted` and `posted_at` to the time. If Instagram says the trial limit is reached, stop for today. Nothing due:
say so in one line and stop.

## Daily trial review

1. Read Edits (`insights.py`) and fill `views`, `comments`, `checked_at` in `trials.csv`, matching by `posted_at`
   (within 10 minutes).
2. A trial at 0 views 6 hours after posting was never shown to anyone: queue it again with a new look number.
3. For each video whose last variant went up 48 hours ago and has no winner yet: the winner is the variant with the
   most comments, then the most views. If every variant is under 200 views, wait one more day.
4. Post each winner as a normal reel on Instagram, TikTok, YouTube Shorts, LinkedIn and X (Other platforms below), as
   a new look, never the trial file. The first time on each app, stop before posting and show the user.
5. Re-test winners: for each video that has won, queue 2 new variants with looks it hasn't used, one with its best
   hook and one with a new hook.
6. Tell the user in five lines: winners, their numbers, what's queued.

Judge on comments first (they are people talking to the user, and with a keyword in the reel they are leads), then
views. Trials mostly stay at a few hundred views and some break out past a thousand for reasons the variant didn't
change: judge a hook or a look across several posts, never one. Score a video by its best variant, never the average.

## The optimal settings (every post, both phones)

- **Trial: on.**
- **Trial settings → Share to everyone automatically: off.** The user shares the winners themselves.
- **Your story: off.** **Facebook: off for this reel** (choose "Don't share this reel", never the account-wide
  "Stop sharing all reels").
- **More options → Upload at highest quality: on**, any translation switch on that page on, every other switch
  off. (Where Instagram puts translations on a page of their own, `post.py` leaves them at Instagram's default;
  open that page yourself during a `--check` run if the user wants them changed.)
- The caption exactly as the user gave it. No caption given: ask once, or post with none if they say so.

Post only the videos the user named or queued, only as trials (normal posts only for winners, below). Never share a trial to followers unless the user names it, delete a post, change
account settings or post the same video twice unless they ask. Instagram caps how many trials an account can post
per day; when it says the cap is reached, stop and tell the user.

## Which phone?

Ask if you can't tell. The Claude desktop app's Code tab works for both and can run the scheduled tasks. **Android** needs a computer (Mac, Windows or Linux) where you can run commands (Claude Code,
or the Code tab of the Claude desktop app). **iPhone** needs a Mac with iPhone Mirroring and computer use.

## Android

The scripts are in this skill's `scripts/` folder. Use `python3` (Windows: `python` or `py`). If the computer has no
Python 3.9+, install it first (Mac: `brew install python` or python.org; Windows: `winget install Python.Python.3.12`;
Debian/Ubuntu: `sudo apt install python3 python3-venv`).

### Connect (once per phone, again only if it stops connecting)

1. The phone and the computer must be on **the same Wi-Fi**.
2. If the user hasn't done it yet, walk them through it on the phone:
   - Settings → About phone → tap **Build number** seven times (Xiaomi: MIUI/HyperOS version; Samsung: Software
     information → Build number). This turns on Developer options.
   - Settings → (System →) **Developer options** → turn on **Wireless debugging** → tap **Pair device with pairing
     code**. Keep that screen open.
3. They send you the three numbers on that screen: the **IP address**, the **port** (together as `IP:port`) and the
   **six-digit Wi-Fi pairing code**. Then run:

   ```bash
   python3 scripts/connect.py --pair 192.168.1.23:37045 --code 482913
   ```

   It installs what's missing (Google's adb, a Python environment with uiautomator2, all in `~/.trial-reels/`),
   pairs, finds the connection port, pins it to port 5555 and checks the screen and Instagram.
4. Read its last line:
   - `READY <model> <serial>`: done.
   - `NEED_PAIR`: the code expired or was mistyped. Ask for a fresh code (they tap Pair device with pairing code
     again) and rerun.
   - `NEED_CONNECT_PORT`: paired, but the computer can't discover the phone. Ask for the **IP address & port** on
     the main Wireless debugging screen (a different port from the pairing one) and run
     `python3 scripts/connect.py --connect IP:PORT`.
   - `FAILED`: tell the user what it says (different Wi-Fi, Wireless debugging off, Instagram missing) and retry
     once it's fixed.

Later sessions: `python3 scripts/connect.py` with no arguments reconnects to the saved phone. After the phone
restarts, Wireless debugging is off again: ask the user to turn it back on, then run it again.

### Post

The phone should be unlocked (or have no screen lock) and stay awake: Developer options → **Stay awake** keeps the
screen on while it charges. Instagram must be logged in to the account the user wants, as a Professional
(Creator or Business) account, because Trial Reels only exist there.

```bash
python3 scripts/post.py "/path/to/video.mp4" --caption "the caption"
```

- `--caption-file caption.txt` for long captions, `--cover-ms 1500` to take the cover from 1.5 s into the video.
- The first time, or whenever the user wants to see it first, add `--check`: it sets everything and stops on the
  share screen without posting. Show the user the screenshot it names; post with `python3 scripts/post.py` again
  (it starts over cleanly).
- Several videos: post them one at a time, each with its own caption, and wait for `POSTED` before the next.

It prints a `CHECK {...}` report of every switch as read back from the phone, then ends with one of:
- `POSTED`: done. Tell the user it's in Profile → Reels → Trial reels.
- `CHECK_OK` (with `--check`): everything is set and the reel waits on the share screen.
- `UNSURE`: it shared but couldn't open the trial list. Ask the user to look before you post again.
- A line starting `FAILED at <step>`, followed by a dump of what is on screen; the line names a screenshot in
  `~/.trial-reels/evidence/`. Read both. `FAILED at check - … not posting, wrong on the phone: <switches>` means a
  setting didn't stick (the CHECK report above it shows the values); nothing was posted. Fix that switch by
  hand-tapping through uiautomator2 if you can, otherwise rerun.
  `FAILED at trial - … no Trial switch on the share screen`: the account has most likely used today's trials;
  nothing was posted, tell the user and try tomorrow.
  The usual causes: the phone locked, a pop-up Instagram added (close it and rerun), or the phone isn't in English
  or Spanish (the labels don't match: switch the phone or Instagram to English, or read the screen and adapt the
  label table `L` at the top of `post.py`).

Instagram moves its screens now and then. When a step fails the same way twice, drive the phone yourself from the
venv (`~/.trial-reels/venv/bin/python`, `import uiautomator2 as u2; d = u2.connect("<serial>")`, `d.dump_hierarchy()`
to read the screen, `d(text=...).click()` to tap), finish the post with the settings above, and tell the user which
step changed.

## variants.py (how a variant is made)

Instagram flags trial reels that repeat a video, and a new hook alone isn't enough. Every variant of one video gets
its own look number:

```bash
python3 scripts/variants.py finished/reel.mp4 variants/reel/v1.mp4 0
python3 scripts/variants.py finished/reel.mp4 variants/reel/v3.mp4 2 --hook "Stop posting reels like this"
```

- A look is a speed change of 2-5 % (pitch kept), a punch-in zoom, a light tint and a very light filter. Looks 0-7
  are hand-tuned, any number past that makes its own. Never reuse a look number on the same video; a winner's normal
  post is a new look too, never the trial file.
- `--hook "TEXT"` draws a text hook (white on red, near the top) for the first `--hook-secs` seconds (default 3).
  Write it 4-6 words, the plain summary of what the person says while it shows. **Look at a still of the reel's
  first second before you place it.** No text up there: the default is fine. The reel has its own hook or title
  there: cover it fully (`--hook-y` at its top edge as a share of the height, `--hook-full` for a full-width box,
  `--hook-secs` as long as the old one shows), or put the new hook where nothing is (`--hook-y`). Never leave two
  hooks overlapping; check a still of every hook variant before it's queued. Never place it over the face.
- `--no-zoom` for reels whose text runs to the edge of the frame; `--draft` makes a fast 480p check.
- Needs ffmpeg (install it if missing: Mac `brew install ffmpeg`, Windows `winget install ffmpeg`, Debian/Ubuntu
  `sudo apt install ffmpeg`). `--hook` needs Pillow; it uses the environment `connect.py` made, or `pip install pillow`.
- Show the user a still of every variant (`ffmpeg -ss 1 -i v.mp4 -frames:v 1 still.png`) before they're queued.

## Read the analytics (Edits app)

Instagram's public grid leaves trial reels out. **Edits** (Instagram's free editing app, `com.instagram.basel`)
lists every reel with its numbers, trials marked. It must be installed on the phone and logged in to the same
account.

Android:

```bash
python3 scripts/insights.py --out reels.csv
```

Read-only. It opens Edits → Insights, scrolls the Reels list and prints one JSON line per reel, newest first:
`code`, `url`, `posted_at`, `trial`, `views`, `likes`, `comments`, then `DONE <count>`. From 1K up Edits rounds
(1.9K), so views move in steps of 100. Edits lists only the newest 200 or so reels; older ones drop off the list, which is fine for
the daily review. `FAILED at insights - … set to '<span>'`: the list is filtered to a time span;
ask the user to tap it and pick **All** (or do it yourself with uiautomator2), then rerun.

Match a reel to the user's own records by `posted_at` (within a few minutes of when it was posted) or by opening its
`url`. Judge trials on comments first, then views: a reel that gets views is shown to more people, so its other rates
move with its reach. A trial still at 0 views 6 hours after posting was never shown to anyone: it says nothing about
its variant; make it again with a new look.

iPhone: open Edits in iPhone Mirroring → **Insights** → the Reels list, and read it the same way from screenshots,
scrolling until nothing new appears.

## Other platforms (winners)

When the user names winners to post everywhere, or a review they set up picks them, post them from the phone apps that are logged in (TikTok, YouTube
(Shorts), Facebook, LinkedIn, X, Threads), one app at a time, with the user's caption, as a normal public post, each time as a new look of the winner (variants.py), never the trial file.
Android: copy the video to the gallery first (`adb push <file> /sdcard/DCIM/Reels/` then
`adb shell am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d file:///sdcard/DCIM/Reels/<name>`), then
drive each app with uiautomator2 (`dump_hierarchy()` to read, `d(text=...).click()` to tap). iPhone: import it into
Photos on the Mac (see below) and use iPhone Mirroring. The first time on each app, stop on its last screen before
posting and show the user a screenshot. On Instagram, a winning trial is shared to followers from the trial itself
(Profile → Reels → Trial reels → the reel → the option to share it to everyone); only do that when the user names it.

## iPhone (Mac with iPhone Mirroring)

Needs macOS 15 or later, an iPhone on iOS 18 or later signed in to the **same Apple Account** as the Mac, and the
Claude desktop app with **computer use** turned on (Settings). iPhone Mirroring can't receive files, so the video
reaches the iPhone through **iCloud Photos** (on for both: iPhone Settings → [name] → iCloud → Photos; Mac Photos
→ Settings → iCloud).

1. **Video to the iPhone.** Import it into Photos on the Mac (drag it into Photos, or with a shell:
   `osascript -e 'tell application "Photos" to import POSIX file "/path/to/video.mp4"'`). Wait until it shows as
   the newest item in the Recents album on the iPhone (usually under a minute on Wi-Fi).
2. **Open iPhone Mirroring** (Applications or Spotlight). If it asks to unlock, the user does that on the Mac.
3. In the mirrored iPhone open **Instagram** → **+** → **Reel** → pick the newest video → **Next** (skip edits) →
   **Next**.
4. On the share screen, in this order, taking a screenshot after each and checking it:
   1. Tap the caption field, type the caption, tap **OK** / **Done**.
   2. Turn on **Trial**. If a notice opens, close it.
   3. Tap the **trial settings** link under Trial and turn **Share to everyone automatically** off → **Got it**.
   4. **Also share on…** (or the rows on the main sheet): **Your story** off; **Facebook** off → **Don't share
      this reel**. Go back.
   5. **More options** → **Upload at highest quality** on, auto-translate on if offered, everything else off. Go
      back.
5. Scroll back up and read every setting once more. All right: tap **Share**. Then Profile → Reels → **Trial reels**
   and confirm it's the newest one.

Mirroring is slower than a real phone: wait for each screen to settle before the next click, and keep clicks off
the bottom bar until you mean to Share.
