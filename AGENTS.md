# AGENTS.md

Guide for coding agents and new contributors. `README.md` is for players, `CONTRIBUTING.md` is the short start for people, `docs/` explains the engine and the data.

## Project in one paragraph

Static browser game, plain JavaScript, Three.js r188 as a global `THREE`, no build step. `game/` is what gets deployed: the latest release as the game, `main` at `preview/` once its tests are green, and pull requests from a branch of this repo that change `game/` at `pr/<number>/`, with a comment with the link. Each preview has a save of its own (`tools/build_site.sh`). World data is generated from open geodata by the scripts in `tools/pipeline/` and committed, so the game runs without them.

## Commands

Recurring tasks are in the `Makefile`, `make` lists them. Use it instead of typing the commands out. When a task comes up repeatedly and has no target, add one, with a script in `tools/` or `tests/` if it is more than a line or two.

```bash
make play                          # play at http://localhost:8000
make check                         # before every commit: syntax, names (TypeScript as a checker only), translation, licences
make test                          # all browser tests, two at a time (JOBS=2), installs what they need into .venv
make test CASES="start sky"        # start picture blur shadows upscale night devices loading sound flights bench bench_phone bench_views compare sky fireworks traffic roads missions models cars glider drive view views people readme diag photo photo_views address lang hud gamepad
make test CHROME=/path/to/chrome   # use an installed Chrome
make compare                       # same picture as on main, and how much less to compute: tests/out/compare.jpg. Optional SCENE, BASE, PHONE=1
make view X=-203 Z=-1              # pictures of one place, desktop and phone: tests/out/view_*.jpg. Optional LX LZ (look at), EYE, TOD, SEASON
```

## Conventions

- Code, comments, identifiers and commit messages are in English. Everything the player reads is written in German and goes through `tr('…')` (texts in `index.html` are found by themselves); its English version stands in `game/en.js` under the German text. Join sentences with `{0}`, not with `+`. Names that are also keys, such as stamps in the save, are translated only where they are shown. Painted signs and names of streets, fields and hills stay German. `make lang` and the `lang` test find what is missing.
- Files are classic scripts that share one global scope, loaded in the order listed at the end of `game/index.html`: `season, real, models, cars, world, far, houses, gfx, fields, fx, places, stars, bus, sound, ambient, birds, wild, planes, weather, fire, fireworks, skid, block, game, flights, bench`. Do not add modules, a bundler or a framework without asking. Files loaded by hand (`new Image`, `fetch`, `Worker`) go through `ver()`, which adds the checksum on the published page (`tools/stamp.py`); `TextureLoader` does it by itself. Three exceptions: `en.js` is loaded first, only for English, `preview.js` is a worker of its own, started by the loader, and `diag.js` is loaded before the rest, only with `?diagnose`.
- The style is compact, long lines are normal. Match the file you are in and keep diffs small. Do not reformat files.
- The page must not request anything from other hosts, with one exception: `api.brightsky.dev` for the real weather (`weather.js`). Every test checks this. Whatever is asked there has to be named under „Datenschutz“ in `game/index.html` (`#credits`) and „Privacy“ in `game/en.js`, and the game must work without an answer. Fonts and libraries are in the repo.
- Player state lives in `localStorage` under `emsbachtal` (the former name of the game, do not rename it). Old saves must keep working. Reads and writes stay in try/catch.
- Tests run with the saver graphics, because CI has no graphics card. Use `page(..., full=True)` or `quality(1)` / `quality(2)` only where the picture itself is tested, with a small window. A new case also needs a place in the matrix of `.github/workflows/test.yml`. In a pull request CI runs only the cases its files need (`tests/pick.py`): all for `game/`, none for docs; on `main` it runs all.
- Release notes are made of the titles and labels of the pull requests (`.github/release.yml`). Give each one a title that says what changes, and one of the labels `enhancement`, `bug` or `documentation`. After publishing, `tools/draft_release.sh` updates the draft of the next release; the maintainer publishes it, and only that updates the game for the players.

## Coordinates

- Metres. `x` = east, `z` = south, `y` = height above sea level.
- `x = E - 457547.5`, `z = 5565148.87 - N` (EPSG:25832). The village spans about x -640..640, z -720..640, the whole map x -1584..1488, z -1424..1648 (`BX0`, `BX1`, `BZ0`, `BZ1`).
- Heading `a`: forward is `(sin a, cos a)`.

## Building from photos

Pictures sent by the user are for measuring, not for guessing sizes by eye. Only use pictures the user supplied or that are freely licensed (see below), and never commit them or crops of them. Photos that people mailed after the call in the game and the README (`#send` in `game/index.html`) count as supplied once the user passes them on. The call promises that they are only used as a reference and deleted after rebuilding: keep no copies, and name the source in `CREDITS.md` as „nach zugesandten Fotos“. Senders are named only if the user says that they asked for it, with the name they chose, all together under „Danke für Fotos“ in `CREDITS.md`, `#credits` and `EN_CREDITS` (add it with the first name), never next to a house or an address.

1. **Look at all pictures first** and work out for each where the camera stands and which wall it shows. A wall that runs towards the camera has slanting edges, one that faces it has level ones. This decides whether a part continues a wall or stands at a right angle to it. If it stays unclear, or the picture contradicts what is built, ask before moving anything.
2. **Work with the files at full size.** The preview in the chat is scaled down, so its pixel positions do not fit the file. Draw a grid with pixel numbers over a crop and read the points from that.
3. **Solve the camera.** Take at least six points whose place is known (window and wall corners from the building plans or the survey, already in the code) and fit position, direction and focal length with least squares (`scipy.optimize.least_squares`, robust loss). Leave out points hidden by branches. The remaining error should be below about 1 % of the picture width.
4. **Measure by rays.** Cut the ray through a pixel with a known plane: the wall, the ground, or an upright plane through the point where the part touches the wall. A single picture gives no depth without such a plane.
5. **Check with a second picture** solved on its own. The sizes should agree within 5 to 10 cm. Also check against usual sizes (door about 2 m high, handle about 1 m).
6. **Compare from the same place.** Render the game with the solved camera (position, direction, field of view, picture shape) and put it next to the photo. Outlines have to match before the work counts as done.
7. Build heights from the frame of the house, not from `H(x, z)`, when the part is fixed to the house. Take colours from evenly lit spots. Seasonal things (leaves, flowers) depend on `SEA`.
8. **Check the ground and the small things too**: go over the whole picture, not only the part in question. What lies in front of, beside and below it (lawn, paving, gravel, soil, edging), and where does one end and the other begin? Measure these edges as well and fix what the game shows differently.
9. Pictures can be years apart. If something is missing in one of them, it may be newer or gone: the most recent state counts. Ask if the order is not clear.
10. Leave out names, brands, number plates and people. Say in the code or in the answer what was measured and what is guessed.

## Things that broke before

- **Look at pictures, not only numbers.** Traffic once had `NaN` heights and was invisible for many versions while every position test passed. After any visual change, render the place and look at it (`make view X=... Z=...`, or `make views` for all streets).
- `H(x, z)` is the terrain, `surf(x, z)` the drawn road or pavement. Vehicles and people need `surf`.
- Houses from the survey (`D0.B`) and hand-built places (`places.js`) are placed separately. Check both against the roads (`roads` test).
- New vehicles need a valid `y` before the first `pose()`.
- `packGeo` returns indexed geometry. Code that reads vertices must respect `geometry.index`.
- Shadows are cached: layer 1 = moving casters, layer 2 = static casters. Set `SH.stale = true` when something static changes.
- `LOWEND` = touch device, `LITE` = economy mode for weak devices (`LOWEND` with tiny pictures and quality 0: picked in the menu, the default on the Xbox, the safety net after a crash). Check desktop, phone and `page(..., lite=True)`.
- `alphaToCoverage` materials glitter white when anti-aliasing is off. Phones have none, so it is off there. On a desktop it is a test artefact, not a bug.
- In vertex shaders use `textureLod`, not `texture2D` with a bias.
- `game/data.json`, `osm.json`, `fields.json` and the `.bin` files are generated. Fix the script in `tools/` and rerun it, do not edit them by hand.

## Data and licences

- Every new source goes into three places: `CREDITS.md`, the credits page in both languages (`#credits` in `game/index.html`, `EN_CREDITS` in `game/en.js`) and `REUSE.toml`. The attribution line on the start screen must stay visible.
- `data.json`, `osm.json` and `fields.json` are ODbL, ground maps, far land and animals CC BY 4.0, code MIT; the recordings are CC0 but for the siren (CC BY 4.0) and the hello (CC BY-SA 4.0); the rest is in `REUSE.toml`. Do not mix in sources that forbid this.
- Do not take anything from Google Maps, Google Earth or Street View, neither pictures nor facts read from them.
- No photos of real houses, no names of residents (but for senders of photos who asked to be named, see above). Cadastral data is used without parcel numbers and owners. Do not commit raw OpenStreetMap extracts, they contain user names.
- Say what is invented. Do not present guesses as facts (bus times, facades).

## Definition of done

1. `make check` passes. A new global set in `game/index.html` is declared in `tests/globals.d.ts`.
2. The matching test cases pass. For changes to the world, roads or vehicles: `make test-world`.
3. You looked at a rendered picture of the change, on desktop and phone if both are affected.
4. Docs and credits are up to date, also the names of menu items and reports quoted in `.github/ISSUE_TEMPLATE/`. When the look of the game changes, so do the pictures in `README.md`: `make readme`, look at them, `make readme-copy`.
