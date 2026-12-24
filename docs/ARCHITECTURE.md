# Architecture

| File in `game/` | Task |
|---|---|
| `index.html` | HUD, menu, credits, loader (geodata, models, materials, then the scripts in order) |
| `season.js` | Season by date or menu, leaf atlas and bare trees per season |
| `real.js` | Realistic desktop look: texture arrays, materials, leaf-card trees, sky light |
| `world.js` | Terrain, roads, pavements, collision, lamps, house placement, `buildWorld` |
| `houses.js` | Roofs, windows, doors, garages, solar panels on the surveyed house shapes. `SEEN` holds colours and materials of houses on the main road as they really look, by index in `D0.B`; everything else is random per house |
| `gfx.js` | Painted look, shared shaders and noise, forest, grass, cars, garden details |
| `fx.js` | Optional desktop effects (occlusion, bloom), quality level 2 only |
| `places.js` | Hand-built places: town hall, fire station, church, kindergarten, inn, playgrounds, signs, stops |
| `stars.js` | Star catalogue, planet positions, star shader |
| `bus.js` | Bus 223: model, simplified departures, stops, public holidays |
| `game.js` | Player, vehicles, traffic, missions, clock, sun and moon, camera, input, HUD, main loop |
| `bench.js` | Benchmark from the menu: measures, reloads into the other look, writes the report |
| `data.json`, `osm.json` | World data, see [DATA.md](DATA.md) |
| `models.json` | KayKit models as base64 GLB with vertex colours |
| `map.jpg`, `p*.jpg`, `v.jpg` | Painted ground: overview, eight tiles, detail of the village |
| `mat_d.webp`, `mat_n.webp`, `leaf.webp`, `sky.webp` | Materials, leaves and clouds for the desktop look |
| `three-r188.js` | Three.js, GLTFLoader and SkeletonUtils as one global script |

## Main ideas

- **Two looks, one world.** `REAL` is the realistic look: default on desktops, off on phones, switched in the menu (`painted` in the save). `LOWEND` (touch devices) is independent of it and means fewer objects, smaller materials and no anti-aliasing. If a phone dies while starting in the realistic look, the next start is painted again (`emsbachtal-try`).
- **Roads** are ribbons laid over the terrain. `ROADS` holds centre lines, `roadAt(x, z)` the distance to the nearest road edge (negative = on the road), `surf(x, z)` the drawn height. Where walls are close, the ribbon gets narrower.
- **Forest.** Trees near the camera are real meshes, all others are cards showing a picture of the same mesh. The picture is taken at start-up, so seasons work for both.
- **Shadows.** The static shadow map is cached and only redrawn when the light or the area moves.
- **Clock.** `live` follows the real time in Europe/Berlin. The time button leaves it, then a day passes in 15 minutes. `astro(ms)` gives sun and moon, `planet()` and `horizon()` the rest.
- **Traffic.** `NPC` vehicles follow the poly-lines `main` (village) and `bund` (B 8). `paceOf` holds speed limits, bends and braking distances. Beside the parking strip one side gives way (`STRIP`, `inStrip`).
- **Quality** 0/1/2 (`quality(q)`); the resolution adapts to the frame rate. So does the view distance for gardens, fences, parked cars and house details (`viewDist(up)`, objects in `world.near`), unless a level is picked in the menu (`S.vd`). It grows with the height of the camera.
- **Benchmark** (`bench.js`, menu: "Leistung messen"). Every quality level in both looks at three fixed places (village, forest, air), with fixed resolution, view distance and time of day; `adapt` is off. The state is in `sessionStorage` under `emsbachtal-bench`, and `todo[0]` overrides the look while loading, so the save stays untouched. If the page dies, the next start notes it and goes on. Nothing is sent, the player copies the report.

## Reading a benchmark report

- `Bilder/s` and `ms Mittel / 95% / max` are what the player sees. They cannot beat the refresh rate given as `Bildschirm … Hz`.
- `ms ungebremst` is one picture without that limit, processor and graphics chip one after the other. Use it to compare devices. The budget is 16.7 ms for 60 pictures per second.
- `ms Logik` (`step`, `hud`) and `ms Zeichnen (CPU)` (draw calls) are processor time. If they are small and `ms ungebremst` is large, the graphics chip is the limit.
- `ms Ruckler beim Umschalten` is the longest picture while warming up, mostly shaders being compiled.
- Compare the resolution too: levels and devices draw different numbers of pixels. Safari reports neither the exact graphics chip nor the model, hence the field for the device name.
