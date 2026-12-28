# Handoff: our-kitchen 3D model

You are picking up a project built in an earlier Claude Code session. Read this file fully before doing anything.

## What this is
An interactive, browser-based 3D model of the owner's planned rear extension: an open-plan kitchen, dining and family room, plus (via a toggle at the top of the menu) the new **bath / laundry** behind the kitchen's east wall. Each room is its own baked scene. The owner shares it with his wife, who views it on a Windows laptop and sometimes on her phone. It is served by GitHub Pages from **`index.html` at the repository root**. That file is a single, self-contained build of about 10 MB.

**Standing instruction from the owner:** he wants to iterate a lot. When a change is finished and tested, **commit it and push it straight to `main`** so the GitHub Pages site updates; he has explicitly authorised this. If a push to `main` is refused (branch protection or permissions), push a branch, open a pull request, and tell him to tap **Merge** in the GitHub app. Always tell him when the site will reflect the change (Pages takes 1–3 minutes). Open copies of the page reload themselves: see *Auto-update* below.

## First run in a new session (do this now)
1. The zip is already unpacked into the repo root (that's how you're reading this). Delete `reno3d-source.zip` from the repo.
2. `bash source/tools/setup.sh`
   - This links `source/` to `/home/user/reno3d`; every script uses that path.
   - It also installs npm deps.
   - Add `--full` only when you need to rebuild or re-bake the 3D scene. That downloads Blender 4.5 LTS and the CC0 textures and models, which takes about 5 minutes.
3. Check that the viewer rebuilds: `cd source/viewer && npx vite build`. The output should be `dist/index.html`, about 9.8 MB. Then run `bash source/tools/publish_site.sh`.
4. Commit everything (the `.gitignore` excludes downloads, Blender, `node_modules` and bake outputs) and push to `main`.
5. Tell the owner the site URL: `https://<github-username>.github.io/<repo-name>/`. Check Settings → Pages is set to *Deploy from a branch, main, / (root)*. If it isn't, ask him to set it; that's a one-time, 30-second job.

## Repository layout
```
index.html                 <- the live site (built output; GitHub Pages serves this)
version.json               <- build id of index.html; open pages reload themselves when it changes
HANDOFF.md, README.md, .gitignore, .nojekyll
source/
  blender/build.py         <- builds the kitchen / family scene from the DA plan dimensions, bakes lightmaps (Cycles), exports GLB
  blender/build_laundry.py <- the same for the bath / laundry (self-contained; same coordinates; its own lightmap groups LM_L_*)
  viewer/                  <- three.js viewer (Vite). src/main.js (ROOMS config at the top), src/dims.js + src/dims_laundry.js (measurement labels), src/ui.css, index.html
    src/assets/scene.glb   <- optimised scene (output of the bake pipeline)
    src/assets/lm/*.webp   <- baked lightmaps + meta.json (scales, white balance)
    src/assets/tex/*.webp  <- textures
    src/assets/laundry/    <- the bath / laundry: scene.glb + lm/*.webp + lm/meta.json
  tools/                   <- pipeline scripts (setup, finalize, denoise, encode, optimise, split-thin, screenshot tests)
  spec/crop_room.png       <- crop of the floor plan (A-05) used to trace dimensions (1 px = 6.35 mm)
  out/hdri_rot.json        <- sun direction of the garden HDRI (used by build.py and encode_lm.py)
  USER_GUIDE.md            <- the owner-facing how-to
```

## Two kinds of change
**A. Viewer-only (minutes, no re-bake).** Covers UI, menu, viewpoints, measurement labels, exposure, material colours/roughness and text.
- Edit `source/viewer/src/*`.
- Run `npx vite build`, then `publish_site.sh`.
- Test (see below), then commit and push.

**B. Anything that moves or adds geometry (about 45–50 minutes, mostly unattended).** Covers walls, kitchen, furniture, people and props.
1. `bash source/tools/setup.sh --full` (once per session).
2. Edit `source/blender/build.py`.
3. Run a quick geometry check without baking:
   `tools/blender-4.5.18-linux-x64/blender -b --factory-startup -noaudio --python blender/build.py -- out=/home/user/reno3d/out/test.glb furn=1`
   The scripts `tools/preview3.py` and `tools/preview.py` render quick Cycles previews.
4. Run the full bake in the background (about 44 minutes on 4 CPUs). Tell the owner it's running.
   `nohup bash -c "tools/blender-4.5.18-linux-x64/blender -b --factory-startup -noaudio --python blender/build.py -- out=/home/user/reno3d/out/final/scene.glb bake=1 furn=1" > out/bake.log 2>&1 &`
5. Run `bash tools/finalize.sh /home/user/reno3d/out/final`. This denoises (OIDN), encodes the lightmaps, splits thin faces, optimises the GLB and builds the viewer.
6. Run `publish_site.sh`, test, then commit and push.

**C. Bath / laundry geometry (about 15 minutes; the kitchen is untouched).**
1. `bash source/tools/setup.sh --full` (once per session).
2. Edit `source/blender/build_laundry.py` (from `source/`). Quick check without baking:
   `tools/blender-4.5.18-linux-x64/blender -b --factory-startup -noaudio --python blender/build_laundry.py -- out=/home/user/reno3d/out/laundry/test.glb`
3. Full bake (about 12 minutes; add `samplescale=0.12` for a 2-minute test bake):
   `tools/blender-4.5.18-linux-x64/blender -b --factory-startup -noaudio --python blender/build_laundry.py -- out=/home/user/reno3d/out/laundry/final/scene.glb bake=1 > out/laundry/bake.log 2>&1`
4. `bash tools/finalize_laundry.sh` (denoise, encode, split thin faces, optimise, copy to `viewer/src/assets/laundry/`, build), then `publish_site.sh`, test, commit and push.
- The laundry is lit by daylight through its frosted window **and three downlights switched on** (spot lights in the bake, `lightw=` sets their power). Its viewer exposure is 2.2 eye / 2.0 dollhouse (`ROOMS.laundry.exposure` in `main.js`), tuned so its white walls match the kitchen's.
- Adding a third room: add a `ROOMS` entry in `main.js` (scene, lightmaps, views, spots, dims, box, probe, exposure), a button in `#rooms` in `index.html`, and a build script like `build_laundry.py`.

## Auto-update
Each build gets an id (a hash of `viewer/src` and `viewer/index.html`, set in `vite.config.js`). It is compiled into the page and written to `dist/version.json`; `publish_site.sh` copies both to the repository root. On the live site the page fetches `version.json` (no-store, cache-busted) on load, when the tab becomes visible and every minute while visible. If the id differs it reloads from `?v=<id>` (a fresh URL, so no cached copy is reused), keeping the view in the hash. It never reloads more than once per build every 2 minutes, and it is off for `file://` copies and inside the artifact viewer. **Always commit `version.json` together with `index.html`.**

## Hard-won rules (don't relearn these)
- **Bake every lightmap group in a single run, then export from that same run.** UV packing is not reliably deterministic between runs. Never pair lightmaps from one run with a GLB from another. `tools/uvcmp.mjs` can check this.
- **Thin faces** (cornices, reveals, panel edges) bake as streaks. `tools/splitthin.mjs` moves triangles under 13 cm to `<material>__thin` primitives, and the viewer lights those from the reflection probe instead. Keep this step in `finalize.sh`.
- **Lightmaps use no mipmaps** in the viewer (`generateMipmaps=false`). Mipmaps bleed neighbouring islands into thin faces.
- **Box-projected reflections** only apply inside the room box. Exterior objects use the garden environment.
- **Glass** is additive reflection only (cheap on integrated GPUs).
- **Exposure:** eye level 4.3, dollhouse 3.4, deck 2.3 (`main.js`).
- **Moving parts need an explicit pivot in the viewer.** The GLB optimiser (meshopt quantisation) re-centres node origins, so a part exported with its origin on a hinge arrives centred. `hangDoors()` in `main.js` re-parents each door leaf under a pivot group placed on the hinge line from `ROOMS.laundry.door`.
- **The laundry is baked with the doorway open.** The door leaves (`DOOR_L`, `DOOR_R`) are invisible to bake rays and lit by the probe in the viewer; keep the living-room light modest or it floods the laundry through the doorway (120 W over-brightened it).
- **Probes are captured only after every file has loaded** (`whenIdle()` in `main.js`). Captured early, they record a black room and every probe-lit surface (brass, mirrors, ceramics, thin faces) renders black.
- **Coordinates:** in Blender, X = east, Y = north, Z = up, origin at the inside SW corner (deck wall × south wall). The viewer converts with `B(x,y,z) = (x, z, -y)`.
- **Key sizes:**
  - Room: 8.15 × 9.02 m, ceiling 3.0 m.
  - Island: X 3.63–6.13, Y 1.50–2.50.
  - Bench depth: 620 mm everywhere.
  - Cabinet height: 2.4 m.
  - L-sofa: X 1.78–4.78. Side sofa back: X 6.23, leaving a 0.9 m walkway to the stair dwarf wall at X 7.13.
  - Table: 2.3 × 0.95 m.
  - South bench run: X 2.93 (dining end, no pantry) to 7.78. South overheads: X 2.93–4.43. All overhead doors have brass bar handles along the bottom edge.
  - Sink (facing the window): prep bowl X 5.40–5.67 (right), steel divider, main bowl X 5.70–6.16 and tap (left).
  - Stair: 18 risers of 183 mm to 3.3 m. Four winders about a newel at (7.22, 8.09), so the bottom step faces west, then 13 straight treads (280 going) to Y 4.45. Cream carpet; solid wall below the string, white balustrade above (`build.py`, stair section).
  - Floorboards run north–south. That is a texture rotation on `M_Floor` in `main.js`, not geometry.
  - Bath / laundry (A-05 "BATH/L'DRY"): inside X 7.89–9.987, Y 0–3.62, ceiling 3.0. Door from the living room in the north wall: 820 × 2,100 white 1930s "1 over 3" door with a dark antique knob on a long backplate, swinging into the laundry. The menu has Door (closed / open) and Hinges (vanity side / washer side) toggles, and a dotted swing arc always shows on the floor. Hinged on the vanity side it opens 90°; on the washer side it only reaches about 69° before it hits the washer/dryer door (the unreachable part of the arc is red). Behind it is a glimpse of the existing living room (`LIVX_` objects, lightmap group `LM_L_LIV`, east-west floorboards `M_FloorLiving`, lit by a soft ceiling panel `livw=` 25 W), hidden in the dollhouse. Window EW-11 (1170 × 1100, frosted) in the south wall inside the shower.
    West wall (kitchen side): shower mixer + brass rain head (Y 0.5); open tile; 900 × 500 timber vanity with grey stone top, undermount basin, brass wall spout and arched brass mirror (Y 1.995–2.895, basin at Y 2.445); open tile to the door (the plan's broom cupboard was removed).
    East (laundry) wall, owner's re-arrangement for a wider walkway: back-to-wall WC suite with a visible ceramic cistern (not in-wall) and brass push button, rounded in plan, centred at Y 1.47 in the 940 between the shower glass and the bench (1,440 clear in front of it); a 1,000 bench (Y 1.94–2.94, 620 deep) with drawers and the deep stainless laundry tub at its north end; the built-in tower with the washer below the dryer beside the door (Y 2.94–3.62, panels and top just above the dryer at 1,860, no cupboard; 1,400 clear in front). Walkway between the vanity and the bench: 975. No overheads. Inside the shower, at the end away from the head: a brass towel rail (700 long, 1,300 high) with two striped towels, and a quarter-round step (R 420, 450 high) in grey mosaic with a stone top.
    Shower: 1,000 deep across the full width, fixed frameless glass both sides with a 640 opening; the glass is lightly tinted in the viewer (`ROOMS.laundry.tweak`) so it reads as glass. Finishes match the owner's existing bathroom: white 600 × 200 wall tiles to the ceiling, grey finger mosaic on the shower (window) wall, grey stone floor and tops, brushed brass.
- **Finishes are fixed:** soft grey cabinets with a Carrara benchtop. The owner removed the colour picker; `palettes.js` is kept only for those defaults.
- **Keep the file under about 20 MB.** The owner may also email it.
- **Don't add names, the street address or the DA plan PDF to the repo.** It is public.
- The CC0 sources are ambientCG and Poly Haven. Don't add assets with restrictive licences.

## Testing (do this before every push)
Headless Chromium plus Playwright is in the image. Run scripts with `NODE_PATH=$(npm root -g) node <script>` from `source/tools`:
- `shoot.js <html> <outdir> dollhouse enter sink stool dining sofa deck`: screenshots of every view.
- `uitest.js <html>`: menu, minimise and sofa view. It must print `errors []`.
- `dimtest.js <html>`: the measurement overlay.
- `mobile2.js <html>`: iPhone 13 emulation; checks pinch zoom and tap-to-walk.
- `shotcam.js`: a custom camera view, useful for close-ups.
- `laundrytest.js <html> <outdir>`: switches to the bath / laundry with the toggle, screenshots its dollhouse, spots, the door open on each hinge side, and measurements, and switches back. It must print `errors []`. (`shoot.js` also works for the laundry with `HASH='#room=laundry'` and the views `door vanity shower washer`.)
- `mobile_laundry.js <html> <outdir>`: iPhone 13: opens the menu, switches room with the toggle and opens a laundry spot. It must print `errors []`.

`interact.js` is obsolete; it targets the removed finishes panel. Look at the screenshots before you push.

## Owner preferences
- He likes progress updates during long jobs, and a short summary of what changed when you're done.
- He reviews on a laptop and an iPhone, and may send notes in batches.
