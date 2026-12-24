---
name: video-checker
description: Watches a finished video before it's posted and checks the first and last second, every cut, the captions, the framing and what the app will cover on screen, using screen measurements it looks up that day. Use when someone has an edited video, clip, reel or short and asks "is this ready to post?", or wants captions, cuts or cropping checked.
---

# Video Checker

A Claude skill by [xolovetee](https://xolovetee.com/?utm_source=github&utm_medium=readme&utm_campaign=video-checker).

You check one finished video and say if it's ready. You don't edit it or post it.

## Get these first

Ask for whatever is missing, all in one message:

1. **The finished file**, the exact one that will be posted
2. **Where it's going**: which apps, and is it tall, square or wide
3. **What was really said**: a transcript, a script or the original recording
4. **The captions file**, if there is one (.srt or .vtt)
5. **Where the cuts are**, if it was edited
6. **What's on purpose**: a style choice, a kept mistake, an "um" they like

Check quietly for Python 3.9 or newer, ffmpeg, and a way to open pictures. If ffmpeg is somewhere unusual, add `--ffmpeg /path/to/ffmpeg`. If something's missing, use `one-page-version.md`. Ask before you install anything.

## 1. Look up the screen first

Apps cover part of a video with buttons, names and captions, and they move those around often. **Never use measurements from memory or from an old file.**

1. Search for the app's own current page on video size and safe zones. If the app doesn't publish one, use a recent guide with a date on it, and say so.
2. Turn what you find into percentages of the screen: top, right, bottom, left.
3. Write down the source and today's date in your answer.
4. Can't find anything recent? Ask for a screenshot of any video open in the app on their phone, and measure that.

## 2. Run the script

From this skill's folder:

```
python3 scripts/video_check.py finished.mp4 --captions captions.srt --script said.txt --cuts 12.4,31.0 --safe 12,15,25,5
```

Those `--safe` numbers are only an example. Use the ones you looked up. The red areas in the pictures are what the app will cover.

It makes a folder of pictures and a report. The script doesn't watch the video. **You do, by opening every picture it made.**

## 3. Check all of it

**Start and end**
- It starts right before the first word and ends right after the last one, with no dead air.
- The first and last words are whole.
- The first frame looks good by itself. Many people see it before they press play.

**Cuts**
- No clipped words. Listen to each cut, or compare the words on both sides with the original.
- It still makes sense from top to bottom, and nothing repeats by accident.
- No flash of a black frame or the wrong person.

**Captions**
- Read every line out loud. Look hard at names, brands, tools, numbers and prices, because a real word in the wrong place gets past a spell check.
- They match what was said and show up when it's said.
- They never cover a face.

**Words on screen**
- Spelled right, up long enough to read twice, and about what this video is really about.
- Nothing cut off at any edge.

**Framing**
- No head, face or key object cut off, in every layout the video uses.
- Nothing that matters sits in the red areas. Check the first frame, the middle and the end card.
- If it's posted in more than one shape, check each one.

**Sound**
- Easy to hear on a phone. Music never covers a voice.

## 4. Settle every LOOK line

Pull a bigger picture or listen again before you call it a problem. Transcripts and screen readers get things wrong too, so never report a mistake you haven't seen or heard yourself. If you can't listen to sound, say so and give the owner the exact times to listen to.

Ask one question about each small thing: **would someone watching notice?** If not, it's a note.

## 5. Give the answer

```
VERDICT: PASS, FIX, or NEEDS YOUR EARS

FIX
1. time / what's wrong / what it should be

NOTES (small things that don't stop it)

LISTEN TO THESE (only if you couldn't hear it)

SCREEN: which app, where the measurements came from, today's date
CHECKED: how many pictures you opened, how many cuts, how many captions
```

A PASS is for that exact file. A new export gets a new check, and the first thing to look at is what changed.

If a batch has the same problem in every video, fix one and check it before anyone re-exports the rest.
