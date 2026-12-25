# Data

Sources and required notices: [CREDITS.md](../CREDITS.md).

## `game/data.json`

| Key | Content |
|---|---|
| `h`, `hf` | Heights in cm: 8 m grid as row deltas, and which tiles are refined |
| `B`, `R` | Surveyed houses (position, roof planes, walls) and their roof colours, panels, windows, chimneys |
| `b`, `bx` | Simple houses outside the survey as rectangles, and which of them are replaced by `B` |
| `A`, `X` | House numbers and cadastral building parts |
| `r` | Roads: name, kind (`b` federal, `l` main, `s` village street, `p` track), width, centre line |
| `main`, `bund` | Routes of the traffic |
| `f`, `fv` | Parcel lines and where a hedge grows on them |
| `t`, `S`, `P` | Trees, shrubs, pools |
| `w` | Open water, pieces from upstream to downstream: x, z, height of the water, half width |
| `wp` | Ends of pipes: x, z, height of the water, heading along the open stream |
| `hs` | Ground with a node every metre, in groups (streams, village, tracks): the 4 m cells as gaps between their numbers, and one character per node for the difference to the coarse ground (see `stream.py`) |
| `wood`, `sied`, `air`, `rocks` | Forest, settlement, airfield, rocks |

`game/osm.json` holds everything taken directly from OpenStreetMap: street sections with pavements and parking (`s`), `signs`, `stops`, `props`, `bays`, the 110 kV line and the gantries of the substation (`power`), signposts, benches, hunting stands, a table and a cross along the paths outside the village (`trails`: kind, x, z, then for benches the heading, for signposts the number and arms as heading and text).

`game/fields.json` is a list of the arable fields: crop `c` (`w` wheat, `b` barley, `r` rapeseed, `h` oats; invented), direction of the rows `a`, rings `p` (outline, then holes). The outlines are the arable land of the ALKIS land use, without roads, trees, airfield and substation.

## `game/far.bin`, `game/far.webp`

Made by `far.py` for the land up to 9.6 km around the map. `far.bin` has three height grids (32, 96 and 256 m) from the Terrain Tiles, for each node the share of forest and of conifers (basemap.de) and for each 12 m cell of the strip next to the map whether a tree stands there, then streets and tracks close to the map as lines. `far.webp` holds the colours: orthophotos of the HVBG, matched to the painted ground inside. Its axes are true to scale inside the map and squeezed outside. Clearings in the photo count as open land. The exact layout is described at the top of the script.

## Rebuilding

The committed files are the source of truth for the game. The scripts document how they were made. They grew step by step, some contain corrections found by eye, so this is **not** a one-command build. `osm.py`, `roads.py` and `tools/stars.py` have been checked to reproduce the committed files exactly. The earlier steps have not been rerun since they moved into this repo.

```bash
pip install -r tools/requirements.txt
tools/pipeline/setup.sh            # creates tools/pipeline/work and unpacks the saved stages
cd tools/pipeline/work
../download.sh                     # raw data; LoD2 and DGM1 are downloaded by hand, see the script
python3 ../build.py                # and so on
```

| Order | Script | Does |
|---|---|---|
| 1 | `build.py` | basemap.de tiles, aerial photo, terrain tiles -> first `data.json` |
| 2 | `parcels.py` | ALKIS parcels, street widths. Result saved as `stages/base.json` |
| 3 | `lod2.py` | LoD2 houses and DGM1 terrain |
| 4 | `roofs.py`, `enrich.py` | Panels, roof windows, chimneys from the photo; house numbers |
| 5 | `gardens.py`, `paint.py` | Trees, hedges, pools; painted ground maps. Saved as `stages/before_fix.json` |
| 5b | `yard.py` | Meadow of the substation, painted as paving before; works on the committed maps |
| 6 | `fix.py stages/before_fix.json` | Corrects house heights |
| 7 | `osm.py` | OpenStreetMap facts -> `osm.json` (needs `m.osm`) |
| 7b | `power.py` | Pylons and gantries -> `power` in `osm.json` (needs `power.osm`) |
| 7c | `trails.py` | Things along forest and field paths -> `trails` in `osm.json` (needs `paths.osm`) |
| 7d | `panorama.py` | Skyline and hills in view for the board on the Hühnerberg -> line `PANO` in `places.js` (loads terrain tiles itself) |
| 7e | `fields.py` | Arable land -> `fields.json` (needs `alkis/NutzungAll.xml` and the finished game data; repeat after changes to roads or trees) |
| 7f | `far.py` | Land around the map -> `far.bin`, `far.webp` (fetches its own sources into `far/`) |
| 8 | `roadpos.py`, `roads.py` | Moves road axes into the cadastral road parcels, starting from `stages/before_roads.json` |
| 9 | `survey.py`, `stream.py` | Streams, pipes and the 1 m ground -> `w`, `wp`, `hs`. Fetches the terrain model itself (`SURVEY` = folder to keep it). Reads only `h`, `hf`, `r`, `sied` and the houses, so it can be repeated at any time and has to be after changes to these |

**Streams.** The rough course comes from OpenStreetMap, basemap.de and the ALKIS water areas, the exact one is the cheapest way through the lowest ground of the 1 m terrain model. The height of the water is the measured ground in the bed (the laser does not see through water), smoothed so that it only falls. The width is measured, but at least 1.4 m, because a node every metre shows no less. Pipes: OpenStreetMap, and wherever a street or track crosses. The depth of the water (up to 25 cm), the stones, the shape of the pipe ends with their railings and whether the small ditches carry water are invented.

`stages/before_roads.json` still contains the OpenStreetMap part under `osm`. Helpers for checking: `look.py` and `over.py` (crops of the aerial photo), `roadstat.py` (offset of the road axes), `audit.py` (counts).

Textures: `tools/textures/dl.py` downloads the originals into `raw/`, `pack.py` builds the four `.webp` files. `npm run bundle` in `tools/three/` rebuilds Three.js.
