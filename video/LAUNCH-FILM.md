# Launch film recipe

How to make a product launch film in the style of the four examples (Bloom, Atrium, Firecrawl, Kite), for any product. The Work Glance film in this folder is the worked example. Finished films go out in two shapes, 1920x1080 and 1080x1920.

Copy the grammar below. Never copy the examples' logos, names, sentences, photos or music.

## 1. Fill in the product sheet first

Read the product's own files, then write this down before any design:

- **One line:** what it is, in under ten words.
- **The pain:** three short questions its user asks today ("Done yet?", "Stuck?", "Still going?").
- **The promise:** one sentence that answers them.
- **Three to five features:** only what works today, each with a real screen to show.
- **One signature moment:** the thing only this product does.
- **Look:** its logo, one accent colour, one light and one dark ground, one headline font.
- **Ending line:** a tagline of up to four words, and what it runs on.

No invented numbers, users, prices, reviews or web addresses. Made-up sample content is fine if it is plainly sample content.

## 2. The shape of the film (45 to 60 seconds)

Music runs at 120 beats a minute, so a beat is 0.5 s. Every cut and every landing sits on the beat.

| Part | Seconds | What happens |
|---|---|---|
| Hook | 0-4 | Light ground. Words pop in one by one, one word in the accent colour |
| Three hits | 4-6 | One thought per beat, full screen, colour flips each time |
| The pain | 6-10 | Dark ground with light glowing through ribs. The questions fly past the camera |
| The turn | 10-12 | Quiet. "There's a calmer way." Light floods the frame |
| Reveal | 12-20 | The product's own screens as 3D cards, spinning into the logo. Name rises letter by letter |
| The way in | 20-24 | Extreme close-up of the first thing the user touches. Cursor, click, rings |
| Features | 24-38 | One screen per feature, tilted in 3D, short title beside it. Something changes on each beat |
| Signature moment | inside the features | The accent or alarm colour floods the whole frame |
| Three lines | 38-40 | "No ... / No ... / Just ...", one per hit |
| Finale | 40-47 | Wall of cards zooms out, the logo's own shape swallows it, logo, tagline, platform |

## 3. Motion rules

- Words arrive one at a time, 0.06 to 0.12 s apart. On light grounds they spring up from small. On dark grounds they float up out of a blur and cool down from a glow.
- Two to six words on screen at once. One coloured word per line.
- Nothing stands still: held text grows by 4 to 7 percent, held screens keep turning slowly.
- Fast camera moves carry real motion blur (`Shutter`).
- One transition belongs to the product: a shape from its logo grows into the next scene.
- Light and dark sections alternate. No section runs longer than about 8 seconds.
- Vertical gets its own layout: bigger type, text above the picture, nothing important in the top 250 or bottom 400 pixels.

## 4. Parts to reuse

| File | What it gives |
|---|---|
| `src/launchkit.tsx` | Moving type, ribbed light, dotted paper, motion blur, springs, grain, cursor. Colours are in `L` at the top |
| `src/launch.tsx` | The scenes, each with a wide and a tall layout |
| `src/kit.tsx` | The Work Glance popup, imported by `launch.tsx`. Replace it with the new product's own screens |
| `src/launch.json` | Every time in the film. Picture and sound both read it |
| `launch_sound.py` | Original music and effects, made from `launch.json`. Costs nothing |
| `stills.mjs` | Draws chosen moments of either shape onto one sheet |
| `check_launch.py` | Finds odd, blank and frozen frames in a render |
| `sheet.py` | Frame sheets with times: `python sheet.py film.mp4 out_prefix start end step columns width` |

Copy these from `C:/Users/Dell/claude-status-widget/video` into a `launch-film/` folder inside the new product's folder and change the copies. Leave the Work Glance files alone. Replace the `Mark`, the colours, the sample projects, the popup and the phone with the new product's own. Change the key, chords and melody in the sound file, so two films never share a tune.

`launch_sound.py` and `check_launch.py` name this film's own cues (`cuts`, `three`, `calm`, `burst`, `disc`, `popup`, `red`, `phone`, `wall`, `logo` and more). When you rename, add or drop a cue in `launch.json`, change both files too, or they stop with a `KeyError`.

### Set up the new folder

Needs Node, Python with `numpy` and `opencv-python`, `ffmpeg`, and Microsoft Edge (all on this PC already).

1. Do not copy `node_modules` from the Work Glance folder. It is a link to another project, and an install through it would change that project. In `launch-film/`, save this as `package.json` and run `npm install`:

   ```json
   {
     "name": "launch-film",
     "private": true,
     "dependencies": {
       "@remotion/bundler": "4.0.550",
       "@remotion/cli": "4.0.550",
       "@remotion/google-fonts": "4.0.550",
       "@remotion/renderer": "4.0.550",
       "react": "19.3.1",
       "react-dom": "19.3.1",
       "remotion": "4.0.550"
     }
   }
   ```

2. Do not copy `src/index.tsx`, it also loads the first Work Glance film. Write this one:

   ```tsx
   import React from 'react';
   import {Composition, registerRoot} from 'remotion';
   import launch from './launch.json';
   import {Launch} from './launch';

   registerRoot(() => (
     <>
       <Composition id="LaunchWide" component={Launch} width={1920} height={1080} fps={60} durationInFrames={launch.seconds * 60} />
       <Composition id="LaunchVertical" component={Launch} width={1080} height={1920} fps={60} durationInFrames={launch.seconds * 60} />
     </>
   ));
   ```

3. Make the folders `public`, `stills`, `draft` and `out`. Run `python launch_sound.py` once: it writes `public/launch.wav`, which the film plays.

### Commands (Git Bash, inside `launch-film/`)

```bash
EDGE="C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
# stills
node stills.mjs LaunchWide stills/wide.png 1 5 9 13 18 25
# half-size draft, about 10 minutes a shape
npx remotion render src/index.tsx LaunchWide draft/LaunchWide.mp4 --codec=h264 --crf=20 --scale=0.5 --concurrency=8 --timeout=180000 --log=error --browser-executable="$EDGE"
# final
npx remotion render src/index.tsx LaunchWide "out/PRODUCT - Launch Wide v01.mp4" --codec=h264 --crf=16 --image-format=jpeg --jpeg-quality=96 --audio-bitrate=320k --color-space=bt709 --concurrency=8 --timeout=180000 --log=error --browser-executable="$EDGE"
python check_launch.py "out/PRODUCT - Launch Wide v01.mp4"
```

Use `LaunchVertical` for the other shape. Run renders in the background, and change nothing in `src/` until both shapes are done: each shape reads the code again when it starts, so a change halfway makes two different films.

## 5. Order of work

1. Product sheet, then the script as a table: time, words on screen, picture, sound.
2. Six stills in both shapes. The client approves the look here.
3. Build all scenes. Check stills in both shapes: nothing cut off, no overlaps, readable on a phone. Check the story too: counts, clocks and progress shown in a later scene must follow from the earlier ones.
4. Make the sound from the same times.
5. Half-size draft. Run `check_launch.py`, and look at frame sheets of every transition (`sheet.py`, one frame each 0.15 s).
6. Full renders at 60 frames a second, loudness about -14 LUFS. New version number each time, never overwrite.
