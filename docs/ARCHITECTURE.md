# Architecture

| File in `game/` | Task |
|---|---|
| `index.html` | HUD, menu, credits, loader (geodata, models, materials, then the scripts in order) |
| `season.js` | Season by date or menu, leaf atlas and bare trees per season |
| `real.js` | Realistic desktop look: texture arrays, materials, leaf-card trees, sky light |
| `models.js` | Realistic look: cars, bus, tractor and people, read from `cars.bin` and `people.bin`. Sheep (`realSheep`: fleece made of shells with holes, one skeleton) and glider (`realGlider`) are made in code with `Skin` |
| `world.js` | Terrain, roads, pavements, collision, lamps, house placement, `buildWorld` |
| `houses.js` | Roofs, windows, doors, garages, solar panels on the surveyed house shapes. `SEEN` holds colours and materials of houses on the main road as they really look, by index in `D0.B`, `FACES` draws hand-made fronts of businesses (car workshop, Collegium); everything else is random per house |
| `gfx.js` | Painted look, shared shaders and noise, forest, grass, cars, garden details |
| `fields.js` | Arable fields through the year: colour in the ground material, plants near the camera, round bales |
| `fx.js` | Picture finishing: averaging of several pictures (all levels but 0), desktop effects (occlusion, bloom, mirrors) at level 2 only |
| `places.js` | Hand-built places: town hall, fire station, church, kindergarten, inn, playgrounds, signs, stops; pylons and substation (`buildPower`) |
| `stars.js` | Star catalogue, planet positions, star shader |
| `bus.js` | Bus 223: model, simplified departures, stops, public holidays |
| `ambient.js` | Sounds of the surroundings: birds, crickets, leaves, water, sheep, church bell |
| `birds.js` | Birds you can see: sparrows, crows, buzzards. One draw call |
| `xmas.js` | Christmas decoration: tree, chains of lights, stars on the street lamps |
| `game.js` | Player, vehicles, traffic, missions, clock, sun and moon, camera, input, HUD, main loop |
| `bench.js` | Benchmark from the menu: measures, reloads into the other look, writes the report |
| `data.json`, `osm.json`, `fields.json` | World data, see [DATA.md](DATA.md) |
| `models.json` | KayKit models as base64 GLB with vertex colours: cars and people of the painted look, pines |
| `cars.bin`, `cars.webp`, `bus.webp`, `people.bin`, `people0-8.webp` | Realistic cars and people, made by `tools/models/`. Only loaded in the realistic look |
| `map.jpg`, `p*.jpg`, `v.jpg` | Painted ground: overview, eight tiles, detail of the village |
| `mat_d.webp`, `mat_n.webp`, `leaf.webp`, `sky.webp` | Materials, leaves and clouds for the desktop look |
| `three-r188.js` | Three.js, GLTFLoader and SkeletonUtils as one global script |

## Main ideas

- **Two looks, one world.** `REAL` is the realistic look: the default, switched in the menu (`painted` in the save). `LOWEND` (touch devices) is independent of it and means fewer objects, smaller materials and no anti-aliasing. If a phone dies while starting in the realistic look, the next start is painted again (`emsbachtal-try`).
- **Cars and people.** In the realistic look they come from `models.js`: one draw call per person and per car body. In the alpha channel of `cars.webp` and `bus.webp` 1 is paint (takes the vertex colour), one half is glass, 0 the rest. All people share one skeleton and the movements for men or women; `walk` in `realPerson` mixes standing, walking and running by speed. Which car has which shape comes from its colour (`realKind`). If the files do not load, the KayKit models take over.
- **Roads** are ribbons laid over the terrain. `ROADS` holds centre lines, `roadAt(x, z)` the distance to the nearest road edge (negative = on the road), `surf(x, z)` the drawn height. Where walls are close, the ribbon gets narrower.
- **Forest.** Trees near the camera are real meshes, all others are cards showing a picture of the same mesh. The picture is taken at start-up, so seasons work for both.
- **Fields** (`fields.js`). `fields.json` gives outline, row direction and crop (wheat, barley, rapeseed, oats). `CROPS` is the calendar: plants, height, colour, cover and bales until a day of the year (`FDAY`: today, or a typical day when another season is picked). `fieldGround` puts this into the ground material: the texture `uFi` holds field number and distance to the edge, `uFp` the values of each field. The painted map stays as it is. The code goes in front of the snow line of `GROUND_R` and `GROUND_FC`; if that line changes, `fieldGround` writes an error to the console and the `roads` test fails. `makeCrops` plants tufts in the rows around the camera (nothing at quality 0; rapeseed is a picture drawn at start-up, `rapeTex`); walkers and vehicles press them down. `fieldAt`, `fieldEdge` and `cropHeight` answer questions about a place, `fieldRGB(x, z)` the mean colour seen from afar. Arable land that is green in the painted map counts as meadow. Crops, dates and bales are invented.
- **Shadows.** The static shadow map is cached and only redrawn when the light or the area moves.
- **Clock.** `live` follows the real time in Europe/Berlin. The time button leaves it, then a day passes in 15 minutes. `astro(ms)` gives sun and moon, `planet()` and `horizon()` the rest.
- **Traffic.** `NPC` vehicles follow the poly-lines `main` (village) and `bund` (B 8). `paceOf` holds speed limits, bends and braking distances. Beside the parking strip one side gives way (`STRIP`, `inStrip`).
- **Quality** 0/1/2 (`quality(q)`). Desktops start with 2, phones with 1. On phones 2 is for strong devices and only picked by hand: ambient occlusion, bloom, finer shadows and a second, thicker meadow (`grassR`), but no mirrors in wet streets; lost graphics take it back to 1. The resolution adapts to the frame rate. So does the view distance for gardens, fences, parked cars and house details (`viewDist(up)`, objects in `world.near`), unless a level is picked in the menu (`S.vd`). Phones keep the level that held (`S.lv`, for each look) and start with it next time; lost graphics delete it. It grows with the height of the camera. At its edge things dissolve for half a second (`fadeTo`, `fades` in `gfx.js`) in a copy of their material; real trees and their pictures change over in the same dot pattern (`dissolve`).
- **Far shadows.** The fine shadow map covers 75 m around the player. Beyond it one coarse map (1.1 km wide, houses and tree pictures) takes over: `farShadow` in `game.js`, `farS` in `gfx.js`. It is drawn again every 120 m or about four minutes of game time.
- **Air.** `air()` in `gfx.js` replaces the fog of Three.js: thinner with height, coloured like the sky behind, brighter towards the sun. Materials from `LMat` and `patch` have it.
- **Rooms behind windows** are computed in the glass shader (`ROOM`). `Panes` stores place, size and a random number of the window in the vertex colour. The rooms are invented.
- **Calm picture.** `makeFx` in `fx.js` shifts every picture by a part of a pixel and mixes it into the last one, so fine branches and fences do not flicker and phones get smooth edges. The depth buffer tells where a spot was before; players, vehicles and animals (`movers`) are followed by their box. Colours that do not fit their surroundings are pulled back, so nothing smears. What is too fast for this (rain, snow) goes into the scene `late` and is drawn afterwards. If the game runs too slowly, `adapt` switches the averaging off before it goes below full resolution. Without half float targets it stays off.
- **Snow flakes** (`flakes` in `game.js`) fall in a box of 28 m around the camera, moved by the vertex shader and never smaller than about two pixels.
- **Brightness.** `EYE` in `fx.js` works like an eye: one pixel with the mean brightness of the picture is read back every tenth picture (`meter`), the exposure follows slowly, faster towards dark. It only makes up for a part of the difference, so the forest stays darker than the square and night stays night. The sky keeps its brightness. Without `fx` (saving power) the factor is 1.
- **Smoke** (`smoke` in `game.js`) rises from the chimneys of the survey (`CHIM`, filled by `roofItems`), from most in winter, few in spring and autumn, none in summer. Only the nearest ones are drawn, moved by the vertex shader in the scene `late`. Which houses heat is invented.
- **Rain.** `weather()` in `game.js` moves `uRain` (how hard it rains) and `uWet` (how wet the ground is, dries slowly). Materials with `wet` in `patch()` get dark, form puddles with rings and mirror the sky and the four nearest street lamps (`WETF` in `gfx.js`). On desktops with effects on, the wet surfaces also write the strength of the mirror into the alpha channel (`uMir`) and `fx.js` mirrors houses and cars by following the ray through the depth buffer. Phones only mirror sky and lamps. Where puddles lie is invented.
- **Surroundings.** `ambient()` in `game.js` tells `ambient.js` twice a second where the player is, which trees, water, sheep and the church are near, and season, sun and weather. Birds depend on season and time of day, crickets sing on summer evenings, an owl calls in the forest at night, the bell strikes the full hours from 7 to 21. A car shuts most of it out. Which bird sings where and when the bell strikes is invented.
- **Birds** (`birds.js`). Flocks of sparrows on squares in the village and crows on open fields peck and hop until somebody comes close, then fly to another place (`F`: `at` = where the flock lives now). Crows out of sight move to a field near the player. Buzzards (`soar`) circle in the thermals `TH`, at the height of a glider close by. They all roost at night, buzzards also in rain. Everything is one instanced mesh in the scene `late`, drawn after the averaging, so it has its own simple light. Where they live is invented.
- **Christmas** (`xmas.js`). `XMAS` in `season.js` is true from the first Sunday in Advent to 6 January, or as chosen in the menu (`S.xmas`: 1 on, 0 off, unset = by date). Every lamp is a point in one cloud, drawn in `late`. The chains hang on `EAVES` from `houses.js`, stars and candle arches in windows are part of `ROOM`. All of it is invented, it does not show how the village is really decorated.
- **Sound** is synthetic (`audio()`): engine, wind, tyres by surface, and the three nearest vehicles with direction and Doppler shift (`traffic`). The audio context is suspended while the game is paused or in the background (`hush`).
- **Photo** (`photo()` in `game.js`, button or F). Pauses the game, draws one more picture and puts it on a postcard with place, date and the attribution of the geodata. The attribution must stay on it. Shared with the share menu of the system where it takes files, else saved. Nothing is uploaded.
- **Lost graphics.** On `webglcontextlost` the page loads again and puts the player back at the same place. Twice within two minutes a phone in the realistic look falls back to the painted one.
- **Benchmark** (`bench.js`, menu: "Leistung messen"). Every quality level in both looks at three fixed places (village, forest, air) and in the village in rain, with fixed resolution, view distance and time of day; `adapt` is off. The state is in `sessionStorage` under `emsbachtal-bench`, and `todo[0]` overrides the look while loading, so the save stays untouched. If the page dies, the next start notes it and goes on. Nothing is sent, the player copies the report.

## Reading a benchmark report

- `Bilder/s` and `ms Mittel / 95% / max` are what the player sees. They cannot beat the refresh rate given as `Bildschirm … Hz`.
- `Belastungstest` and the lines `Last x…` show the reserve: the highest level in rain with more and more pixels until the pictures per second drop below 60 (or the refresh rate, if lower). It stops at 16 million pixels. It loads the graphics chip per pixel, so it says how much costlier the surfaces may get, not how many more objects fit.
- Reports 1 and 2 had `ms ungebremst` and `ms möglich`. Ignore both: reading a pixel back makes browsers wait, the values were higher than the real time per picture.
- `ms Logik` (`step`, `hud`) and `ms Zeichnen (CPU)` (draw calls) are processor time. If they are small and the pictures per second are low, the graphics chip is the limit.
- `voll` is the best the automatic can reach on the device: finest resolution, widest view. The other levels use the values the game starts with.
- `Regen` is the way through the village again, with wet streets.
- `ms Ruckler beim Umschalten` is the longest picture while warming up, mostly shaders being compiled.
- Compare the resolution too: levels and devices draw different numbers of pixels. Safari reports neither the exact graphics chip nor the model, hence the field for the device name.
