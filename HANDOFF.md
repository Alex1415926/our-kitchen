# Handoff: our-kitchen 3D model

You are picking up a project built in an earlier Claude Code session. Read this file fully before doing anything.

## What this is
An interactive, browser-based 3D model of the owner's planned rear extension: an open-plan kitchen, dining and family room, plus (via a toggle at the top of the menu) the new **bath / laundry** behind the kitchen's east wall and the new upstairs **master bedroom with its walk-in robe**. Each room is its own baked scene. The owner shares it with his wife, who views it on a Windows laptop and sometimes on her phone. It is served by GitHub Pages from **`index.html` at the repository root**. That file is a single, self-contained build of about 10 MB.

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
  blender/build_master.py  <- the same for the upstairs master bedroom + walk-in robe (floor at Z 3.30; lightmap groups LM_M_*)
  viewer/                  <- three.js viewer (Vite). src/main.js (ROOMS config at the top), src/dims.js, dims_laundry.js, dims_master.js (measurement labels), src/ui.css, index.html
    src/assets/scene.glb   <- optimised scene (output of the bake pipeline)
    src/assets/lm/*.webp   <- baked lightmaps + meta.json (scales, white balance)
    src/assets/tex/*.webp  <- textures
    src/assets/laundry/    <- the bath / laundry: scene.glb + lm/*.webp + lm/meta.json
    src/assets/master/     <- the master bedroom: the same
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
6. **The Christmas version** is the same script with `xmas=1` and its own outputs. Re-bake it too whenever the room itself changes (another ~45 minutes):
   `tools/blender-4.5.18-linux-x64/blender -b --factory-startup -noaudio --python blender/build.py -- out=/home/user/reno3d/out/xmas/final/scene.glb lmdir=/home/user/reno3d/out/xmas bake=1 furn=1 xmas=1 > out/xmas/bake.log 2>&1`
   then `bash tools/finalize_xmas.sh` (to `viewer/src/assets/xmas/`). Both bakes can be chained in one `nohup` (about 1.5 hours).
7. Run `publish_site.sh`, test (including `xmastest.js`), then commit and push.

**C. Bath / laundry geometry (about 15 minutes; the kitchen is untouched).**
1. `bash source/tools/setup.sh --full` (once per session).
2. Edit `source/blender/build_laundry.py` (from `source/`). Quick check without baking:
   `tools/blender-4.5.18-linux-x64/blender -b --factory-startup -noaudio --python blender/build_laundry.py -- out=/home/user/reno3d/out/laundry/test.glb`
3. Full bake (about 12 minutes; add `samplescale=0.12` for a 2-minute test bake):
   `tools/blender-4.5.18-linux-x64/blender -b --factory-startup -noaudio --python blender/build_laundry.py -- out=/home/user/reno3d/out/laundry/final/scene.glb bake=1 > out/laundry/bake.log 2>&1`
4. `bash tools/finalize_laundry.sh` (denoise, encode, split thin faces, optimise, copy to `viewer/src/assets/laundry/`, build), then `publish_site.sh`, test, commit and push.
- The laundry is lit by daylight through its frosted window **and three downlights switched on** (spot lights in the bake, `lightw=` sets their power). Its viewer exposure is 2.2 eye / 2.0 dollhouse (`ROOMS.laundry.exposure` in `main.js`), tuned so its white walls match the kitchen's.

**D. Master bedroom geometry (about 20 minutes; the other rooms are untouched).**
1. Edit `source/blender/build_master.py`. Quick check without baking (12 s):
   `tools/blender-4.5.18-linux-x64/blender -b --factory-startup -noaudio --python blender/build_master.py -- out=/home/user/reno3d/out/master/test.glb`
2. Full bake (about 15 minutes; `samplescale=0.25` gives a 4-minute test bake):
   `tools/blender-4.5.18-linux-x64/blender -b --factory-startup -noaudio --python blender/build_master.py -- out=/home/user/reno3d/out/master/final/scene.glb bake=1 > out/master/bake.log 2>&1`
3. `bash tools/finalize_master.sh`, then `publish_site.sh`, test (`mastertest.js`), commit and push.
- Daylight only (fan light, downlights and lamps are off). Light portals sit outside every window; the landing glimpse (`STUB_`) has a soft 10 W panel (`stubw=`).

Adding another room: add a `ROOMS` entry in `main.js` (scene, lightmaps, views, spots, dims, box, probe, exposure, `floorZ` if it isn't on the ground floor), a button in `#rooms` in `index.html`, and a build script like `build_master.py`.

## Auto-update
Each build gets an id (a hash of `viewer/src` and `viewer/index.html`, set in `vite.config.js`). It is compiled into the page and written to `dist/version.json`; `publish_site.sh` copies both to the repository root. On the live site the page fetches `version.json` (no-store, cache-busted) on load, when the tab becomes visible and every minute while visible. If the id differs it reloads from `?v=<id>` (a fresh URL, so no cached copy is reused), keeping the view in the hash. It never reloads more than once per build every 2 minutes, and it is off for `file://` copies and inside the artifact viewer. **Always commit `version.json` together with `index.html`.**

## Hard-won rules (don't relearn these)
- **Bake every lightmap group in a single run, then export from that same run.** UV packing is not reliably deterministic between runs. Never pair lightmaps from one run with a GLB from another. `tools/uvcmp.mjs` can check this.
- **Thin faces** (cornices, reveals, panel edges) bake as streaks. `tools/splitthin.mjs` moves triangles under 13 cm to `<material>__thin` primitives, and the viewer lights those from the reflection probe instead. Keep this step in `finalize.sh`.
- **Lightmaps use no mipmaps** in the viewer (`generateMipmaps=false`). Mipmaps bleed neighbouring islands into thin faces.
- **Box-projected reflections** only apply inside the room box. Exterior objects use the garden environment.
- **Glass** is additive reflection only (cheap on integrated GPUs).
- **Christmas mode (kitchen):** the Everyday / Christmas switch under the room toggle swaps the kitchen for a second, separately baked scene (`ROOMS.xmas`, a variant of `ROOMS.kitchen` with its own GLB, lightmaps, measurements `XDIMS`, and its own Dining table and On the sofa spots). The switch keeps the camera where it is, except at those two spots. The kitchen button remembers Christmas mode; the hash is `#room=xmas`. Everything Christmas is in the `if XMAS:` block of `build.py` (objects prefixed `XM_`, probe-lit).
- **Exposure:** kitchen eye level 4.3, dollhouse 3.4, deck 2.3; laundry 2.2 / 2.0; bedroom 2.4 / 2.1, walk-in robe spot 3.3 (`ROOMS.*.exposure` in `main.js`; a spot can have its own, like `deck` and `robe`).
- **Eye height:** standing spots are 1.68 m above the floor (eye level of a 1.8 m person, the owner's request); the stool and sofa spots are seated. Walking keeps the height.
- **Moving parts need an explicit pivot in the viewer.** The GLB optimiser (meshopt quantisation) re-centres node origins, so a part exported with its origin on a hinge arrives centred. `hangDoors()` in `main.js` re-parents each door leaf under a pivot group placed on the hinge line from `ROOMS.laundry.door`.
- **The laundry is baked with the doorway open.** The door leaves (`DOOR_L`, `DOOR_R`) are invisible to bake rays and lit by the probe in the viewer; keep the living-room light modest or it floods the laundry through the doorway (120 W over-brightened it).
- **Lightmap margins:** when several objects bake into one image, Blender fills each object's margin on its own, so margins paint over neighbouring objects' islands or get wiped by them (dark or sky-coloured lines along seams and corners, a wall lit like sky). `build_master.py` bakes each group from a single temporary merged copy of its objects (same lightmap UVs), so there is one margin pass (16 px) over the whole atlas. The kitchen (`build.py`) now bakes the same way; the laundry still bakes object by object, so if its seams ever look streaky, port `bake_group` from `build_master.py`.
- **Welded surfaces (bedroom):** walls, floors and ceilings are built on a grid with shared vertices and no T-junctions (`Surf`, `pwall`, `grid_surface`), so each plane bakes as one island with no seams. Wall faces buried in a neighbouring wall are left out (`hide=`), and outside faces go to the exterior lightmap (`outer=`). `splitthin.mjs ... islands` then only moves patches that are thin everywhere (reveals, skirting) to probe lighting, not narrow strips of a big welded wall.
- **Probes are captured only after every file has loaded** (`whenIdle()` in `main.js`). Captured early, they record a black room and every probe-lit surface (brass, mirrors, ceramics, thin faces) renders black.
- **Coordinates:** in Blender, X = east, Y = north, Z = up, origin at the inside SW corner (deck wall × south wall). The viewer converts with `B(x,y,z) = (x, z, -y)`.
- **Key sizes:**
  - Room: 8.15 × 9.02 m, ceiling 3.0 m.
  - Island: X 3.63–6.13, Y 1.50–2.50.
  - Bench depth: 620 mm everywhere.
  - Cabinet height: 2.4 m.
  - Lounge (owner's choice after comparing eight layouts): an L-sofa facing the TV, X 2.6–5.6 with a 1.75 m return on the stairs end (facing the deck), and a 1.8 m loveseat on the deck side (X 1.6–2.55) facing the stairs; rug; no coffee table (owner: none). Everyday the sofa back is at Y 5.15 (eyes about 3.4 m from the screen, at the owner's request); at Christmas the whole lounge sits 0.85 m nearer the TV (sofa back Y 6.0) so the long table and its walkway fit. `LDY` in `build.py`. The three figures sit on the sofa everyday only.
  - TV: 80" (1,771 × 996), centred at X 4.1 on the north wall, 900 off the floor, on a 2.0 m oak unit.
  - Christmas lunch (`xmas=1`; owner: lunch, white / gold / red with a little green, no food, no people, no new spots): a second 2.0 m table at the north end makes 4.3 m (Y 0.97–5.27); white cloth with a gold runner; 14 matching Queen Anne chairs (6 a side, one each end); place settings (gold charger, white plate, red napkin with a sprig, cracker, gold cutlery, wine and water glasses, name card); a greenery garland with berries, baubles and six gold candlesticks with white tapers; nine gold stars hanging over the table. Garlands with fairy lights on the stair handrail (three stockings) and along the tops of both runs of overheads; a bowl of baubles and gingerbread stars on the island; red and gold cushions and a red throw on the sofa; poinsettias in gold pots either side of the TV unit and three pillar candles on it; Christmas cards on a string over the dining window; a wreath on the deck doors; fairy lights along the deck's louvre roof. No vase on the table.
  - Table: 2.3 × 0.95 m.
  - South bench run: X 2.93 (dining end, no pantry) to 7.78. South overheads: X 2.93–4.43. All overhead doors have brass bar handles along the bottom edge.
  - Sink (facing the window): prep bowl X 5.40–5.67 (right), steel divider, main bowl X 5.70–6.16 and tap (left).
  - Stair: 18 risers of 183 mm to 3.3 m. Four winders about a newel at (7.22, 8.09), so the bottom step faces west, then 13 straight treads (280 going) to Y 4.45. Cream carpet; solid wall below the string, white balustrade above (`build.py`, stair section).
  - Floorboards run north–south. That is a texture rotation on `M_Floor` in `main.js`, not geometry.
  - Bath / laundry (A-05 "BATH/L'DRY"): inside X 7.89–9.987, Y 0–3.62, ceiling 3.0. Door from the living room in the north wall: 820 × 2,100 white 1930s "1 over 3" door with a dark antique knob on a long backplate, swinging into the laundry. The menu has Door (closed / open) and Hinges (vanity side / washer side) toggles, and a dotted swing arc always shows on the floor. Hinged on the vanity side it opens 90°; on the washer side it only reaches about 69° before it hits the washer/dryer door (the unreachable part of the arc is red). Behind it is a glimpse of the existing living room (`LIVX_` objects, lightmap group `LM_L_LIV`, east-west floorboards `M_FloorLiving`, lit by a soft ceiling panel `livw=` 25 W), hidden in the dollhouse. Window EW-11 (1170 × 1100, frosted) in the south wall inside the shower.
    West wall (kitchen side): shower mixer + brass rain head (Y 0.5); open tile; 900 × 500 timber vanity with grey stone top, undermount basin, brass wall spout and arched brass mirror (Y 1.995–2.895, basin at Y 2.445); open tile to the door (the plan's broom cupboard was removed).
    East (laundry) wall, owner's re-arrangement for a wider walkway: back-to-wall WC suite with a visible ceramic cistern (not in-wall) and brass push button, rounded in plan, centred at Y 1.47 in the 940 between the shower glass and the bench (1,440 clear in front of it); a 1,000 bench (Y 1.94–2.94, 620 deep) with drawers and the deep stainless laundry tub at its north end; the built-in tower with the washer below the dryer beside the door (Y 2.94–3.62, panels and top just above the dryer at 1,860, no cupboard; 1,400 clear in front). Walkway between the vanity and the bench: 975. No overheads. Inside the shower, at the end away from the head: a brass towel rail (700 long, 1,300 high) with two striped towels, and a quarter-round step (R 420, 450 high) in grey mosaic with a stone top.
    Shower: 1,000 deep across the full width, fixed frameless glass both sides with a 640 opening; the glass is lightly tinted in the viewer (`ROOMS.laundry.tweak`) so it reads as glass. Finishes match the owner's existing bathroom: white 600 × 200 wall tiles to the ceiling, grey finger mosaic on the shower (window) wall, grey stone floor and tops, brushed brass.
  - Master bedroom (A-07 first floor, sections A-14 / A-15; owner: "raked all the way up to the peak", 15° roof): first floor Z 3.30 (RL 84250). Bedroom inside X −0.152 (west gable, flush with the ground floor's west face) to 6.528 (bathroom wall), Y 1.246 (south wall) to 5.694 (north wall); the passage X 4.23–6.528 and the vestibule to the landing door (X 6.528–7.088, Y 3.38–4.313) are part of it. Walls 2,175 high; the ceiling rises 15° from the north wall to a ridge at Y 2.45 (about 1.2 m in from the south wall), peak 3,044 (outside ridge RL 87580 = 3.33 m, less the roof build-up), then about 36° back down to the south wall. Walk-in robe X 4.358–7.088, Y 4.429–7.782, its own gable (26°, peak about 2.84) with W-06 in the north gable. Robes run the full length on both sides (600 deep, 1,530 between; owner's note): from the entrance, each side has four drawers with a bench top and two shelves over them (1,000) then double hanging; the left (west) side starts with a full-length mirror bay (550) by the entrance. Cavity slider (shown open). Windows: W-07 3,000 × 1,250 (sill 900; the label says 1600 but the drawing shows about 1,250 above the lower roof), EW-18 1,430 (existing), W-04 / W-05 1,500 × 400 high over the bed head, W-08 1,200 × 1,040 in the west gable, W-06 680 × 1,200 in the robe gable; white frames with glazing bars, white roller blinds rolled up. Bedroom door from the landing in the east wall (Y 3.47–4.29): the same 1930s door, shown open against the robe wall. Queen bed (1,530 × 2,030) centred between W-04 and W-05 in honey timber like the owner's photo (square posts, slatted bedhead to 1,250, low footboard), with the bedding from the first version (white ribbed quilt and pillows, grey and caramel cushions, caramel knit throw); matching three-drawer bedside tables with round knobs and small cream-shade lamps; white three-blade fan over the bed. No armchair (removed). Desk (1,400 × 600, light oak) in the corner between the bathroom wall and the south wall, in front of EW-18 (first thing on the left through the bedroom door), with a timber chair, an open laptop (`M_LaptopScreen`, a document, self-lit), a mug and a notebook. Cream loop-pile carpet (`M_LoopCarpet`). Lower tiled roofs (`ROOF_`, terracotta) outside the windows; a glimpse of the landing (`STUB_`) through the door. Outside, a modelled generic suburb (`OUT_`, owner's request; hidden in the dollhouse): lawn (`LM_M_GROUND`), our deck and paling fences (backyard to a rear fence at X −18), ten brick or rendered houses with terracotta or grey tiled hip roofs (`LM_M_OUT`), and trees (probe-lit), under a painted sky dome (`skyDome()` in `main.js`, `ROOMS.master.dome`). The bake samples the open sky (portals off) for those two groups.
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
- `xmastest.js <html> <outdir>`: kitchen Everyday / Christmas switch, every Christmas spot and measurements, the kitchen button remembering Christmas, and back. It must print `errors []`.
- `mastertest.js <html> <outdir> [views]`: switches to the master bedroom with the toggle, screenshots its dollhouse, spots and measurements, and switches back. It must print `errors []`.
- `mobile_laundry.js <html> <outdir>`: iPhone 13: opens the menu, switches room with the toggle and opens a laundry spot. It must print `errors []`.

`interact.js` is obsolete; it targets the removed finishes panel. Look at the screenshots before you push.

## Owner preferences
- He likes progress updates during long jobs, and a short summary of what changed when you're done.
- He reviews on a laptop and an iPhone, and may send notes in batches.
